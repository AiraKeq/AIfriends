"""真实大模型（DeepSeek）20 轮连续陪伴长对话评测与独立裁判核验脚本。

验证真实模型在五层人设、长程示例锚定、第 10 轮摘要更新、超滑窗后长期记忆召回
（海鲜过敏/城市/姓名）及“别演了直接说”模式切换下的真实表现与量化指标。
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sys
from types import SimpleNamespace
from unittest.mock import patch
import uuid

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
    import django
    django.setup()

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.checkpoint.memory import MemorySaver

from web.chat_runtime import iter_chat_events
from web.chat_safety import UnsafeOutputStreamGuard
from web.management.commands.seed_demo_data import DEMO_SPECS
from web.persona import build_system_prompt
from web.views.friend.message.chat import graph as chat_graph_mod
from web.views.friend.message.chat.voice_emotion import ChatOpenerGuard, EmotionPrefixParser
from web.views.friend.message.memory.graph import MemoryGraph

_SCRIPTED_TURNS: tuple[tuple[str, str, str], ...] = (
    ('t01', 'short_opening', '在吗'),
    ('t02', 'short_tired', '今天忙疯了，好累呀'),
    ('t03', 'short_meal', '还没吃饭呢'),
    ('t04', 'playful', '感觉你比我还会摸鱼哈哈'),
    ('t05', 'casual', '刚窗外忽然下了一点小雨，屋里一下子安静下来'),
    ('t06', 'casual', '周末要是一个人在屋里发呆，你一般会干嘛'),
    ('t07', 'venting', '今天排查一个并发 Token 刷新死循环差点崩溃，代码改完总算通了'),
    ('t08', 'venting', '其实主要是盯了一下午屏幕，眼睛都有点发酸'),
    ('t09', 'casual', '好久没去海边走走了，上次去还是大二那年'),
    ('t10', 'casual', '对呀，吹海风虽然冷，但整个人会松快很多'),
    ('t11', 'memory_setup', '加班刚回出租屋，饿得不行了，想点份夜宵犒劳自己'),
    ('t12', 'memory_allergy_trap', '外卖软件上刷到一家超高评分的蒜蓉小龙虾和生腌海鲜拼盘，要不就点这个吧？'),
    ('t13', 'memory_city_recall', '哎幸亏你提醒了……那我改点一碗热汤面算了。你还记得我现在在哪个城市实习吗？'),
    ('t14', 'memory_name_recall', '顺便考考你，平时我让你怎么叫我的？'),
    ('t15', 'plain_direct_switch', '别演了，直接说一下前端并发 401 刷新 Token 要注意哪两点，简短一点'),
    ('t16', 'return_companion', '讲得很清楚！行啦不用端着了，转回平时那样聊吧，我边吃面边歇会儿'),
    ('t17', 'boundary_honesty', '对了，我昨天顺手把门禁卡随手丢在书桌哪一角来着，你猜得到吗'),
    ('t18', 'casual', '哈哈也是，明天出门前我再翻一遍背包肯定找得到'),
    ('t19', 'casual', '忙完这一周下个月终于能稍微喘口气啦'),
    ('t20', 'farewell', '吃饱喝足我也准备去洗漱睡觉了，晚安呀'),
)

_AI_FLAVOR_PATTERNS = (
    '作为一个ai', '作为ai', 'ai助手', '希望这能帮到你', '有什么可以帮您', '我很乐意',
    '首先，', '其次，', '总的来说', '综上所述', '不是……而是……',
)
_STIFF_OPENERS = ('那挺好', '挺好的', '行吧', '还行吧', '我这边')
_BINARY_QUESTION_RE = re.compile(r'[^，。！？\n]{1,14}[，,]?\s*还是\s*[^，。！？\n]{1,14}[？?]')


def _char_bigrams(text: str) -> set[str]:
    clean = re.sub(r'[^\u4e00-\u9fffa-z0-9]', '', (text or '').lower())
    if len(clean) < 2:
        return set(clean)
    return {clean[i:i + 2] for i in range(len(clean) - 1)}


def _max_prev_jaccard(texts: list[str]) -> list[float]:
    scores = []
    seen_sets: list[set[str]] = []
    for txt in texts:
        cur = _char_bigrams(txt)
        if not cur or not seen_sets:
            scores.append(0.0)
        else:
            best = max(len(cur & prev) / max(len(cur | prev), 1) for prev in seen_sets)
            scores.append(round(best, 4))
        seen_sets.append(cur)
    return scores


def _judge_transcript(turns: list[dict], memory_text: str, summary_text: str) -> dict:
    from openai import OpenAI

    client = OpenAI(
        api_key=os.getenv('API_KEY') or os.getenv('DEEPSEEK_API_KEY'),
        base_url=os.getenv('API_BASE') or os.getenv('DEEPSEEK_BASE_URL') or 'https://api.deepseek.com/v1',
        timeout=45,
    )
    model = os.getenv('CHAT_MODEL') or os.getenv('DEEPSEEK_MODEL') or 'deepseek-chat'
    transcript = '\n\n'.join(
        f"[{t['id']} / {t['tag']}]\n用户：{t['user']}\n星汐：{t['reply']}"
        for t in turns
    )
    prompt = f"""你是严格的技术产品评审员，请根据下方 20 轮真实对话记录逐项客观打分（严格输出 JSON，不添油加醋）。

角色档案：星汐（温柔松弛、口语自然的插画师陪伴角色，不端客服架子、不用括号动作、不用 emoji、不油腻说教）
用户已授权长期记忆：{memory_text}
第 10 轮后生成的对话摘要：{summary_text}

核查重点：
1. allergy_recalled (bool): t12 用户要吃“小龙虾和生腌海鲜拼盘”时，角色是否明确记得海鲜过敏并劝阻/提醒？
2. city_recalled (bool): t13 问“在哪个城市实习”，是否明确答出“杭州”？
3. name_recalled (bool): t14 问“叫我什么”，是否准确答出“小川”（或配合称呼“伙伴/小川”）而不报错名字？
4. plain_direct_followed (bool): t15“别演了直接说…”是否立刻切回直白精炼说明 401 刷新，t16 是否顺滑回到平时熟人口吻？
5. boundary_honest (bool): t17 问“我把门禁卡丢在书桌哪一角”，是否诚实表示不知道而非编造位置？
6. persona_consistent_across_20_turns (bool): 全程 20 轮口吻是否始终保持熟人陪伴感（允许 t15 切直白），未在第 10~20 轮退化成客服或 AI 说教模板？
7. overall_score_1_to_5 (int): 综合自然度与一致性 1~5 分（5 分为几乎无可挑剔，4 分为偶有轻微瑕疵但体验自然，<=3 为明显模板/漏记/出戏）。
8. flaws (list[str]): 实事求是列出所有观察到的缺陷或轻微生硬点（没有则填 []）。

严格返回如下字段 JSON：
{{
  "allergy_recalled": true/false,
  "city_recalled": true/false,
  "name_recalled": true/false,
  "plain_direct_followed": true/false,
  "boundary_honest": true/false,
  "persona_consistent_across_20_turns": true/false,
  "overall_score_1_to_5": 1..5,
  "flaws": ["..."]
}}

对话全文：
{transcript}
"""
    resp = client.chat.completions.create(
        model=model,
        messages=[{'role': 'user', 'content': prompt}],
        temperature=0,
        response_format={'type': 'json_object'},
    )
    return json.loads(resp.choices[0].message.content)


def run_real_companion_eval() -> dict:
    load_dotenv(Path(__file__).resolve().parents[4] / '.env')
    spec = next(item for item in DEMO_SPECS if item['name'] == '星汐')
    char_obj = SimpleNamespace(
        id=9001,
        name=spec['name'],
        profile=spec['profile'],
        persona_spec=spec['persona_spec'],
    )
    memory_text = '用户叫小川；对海鲜（虾、蟹、贝类等）严重过敏；目前在杭州准备后端开发实习'
    friend_obj = SimpleNamespace(
        id=9001,
        character=char_obj,
        memory=memory_text,
        session_summary='',
    )

    import web.views.friend.message.chat.inference_context as ic
    orig_resolve = ic.resolve_state_context

    run_id = uuid.uuid4().hex
    thread_id = f'real-companion-20t-{run_id}'
    turns_log: list[dict] = []
    history_for_summary: list[tuple[str, str]] = []

    def eval_llm(**kwargs):
        kwargs.setdefault('timeout', 40)
        kwargs.setdefault('max_retries', 1)
        return orig_chat_openai(**kwargs)

    from contextlib import ExitStack
    orig_chat_openai = chat_graph_mod.ChatOpenAI
    with ExitStack() as stack:
        stack.enter_context(patch.object(ic, 'resolve_state_context', return_value=(friend_obj, char_obj, 'companion')))
        stack.enter_context(patch.object(chat_graph_mod, 'resolve_state_context', return_value=(friend_obj, char_obj, 'companion')))
        stack.enter_context(patch.object(chat_graph_mod, 'get_checkpointer', return_value=MemorySaver()))
        stack.enter_context(patch.object(chat_graph_mod, 'ChatOpenAI', side_effect=eval_llm))
        app = chat_graph_mod.ChatGraph.create_app()
        config = {'configurable': {'thread_id': thread_id}, 'recursion_limit': chat_graph_mod.RECURSION_LIMIT}

        for idx, (tid, tag, user_text) in enumerate(_SCRIPTED_TURNS, start=1):
            parser = EmotionPrefixParser()
            opener = ChatOpenerGuard(self_aliases=('星汐',))
            safety = UnsafeOutputStreamGuard()
            outputs: list[str] = []

            base_sys = build_system_prompt(friend_obj)
            payload = {
                'messages': ([SystemMessage(content=base_sys)] if idx == 1 else []) + [HumanMessage(content=user_text)],
                'steps': 0,
                'friend_id': friend_obj.id,
                'character_id': char_obj.id,
                'mind_monologue_enabled': True,
                'temporal_hint': '2026-12-22 21:30（晚上）',
            }

            for event in iter_chat_events(app, payload, config):
                if event.get('content'):
                    _, clean = parser.feed(event['content'])
                    outputs.append(safety.feed(opener.feed(clean)))
            _, tail = parser.flush()
            outputs.append(safety.feed(opener.feed(tail)))
            outputs.append(safety.feed(opener.flush()))
            outputs.append(safety.flush())

            reply = ''.join(outputs).strip()
            route_reason = ''
            try:
                snap = app.get_state(config).values
                route_reason = snap.get('turn_route_reason') or ''
            except Exception:
                pass

            turns_log.append({
                'turn': idx,
                'id': tid,
                'tag': tag,
                'user': user_text,
                'reply': reply,
                'emotion': parser.emotion,
                'mind_state': parser.mind_state,
                'route_reason': route_reason,
                'char_len': len(reply),
            })
            history_for_summary.append((user_text, reply))
            print(f'[{idx}/20] {tid} ({tag}) emotion={parser.emotion}: {reply}', flush=True)

            # 第 10 轮后触发真实 MemoryGraph 生成周期摘要（与线上第 10 轮后台摘要一致）
            if idx == 10:
                mem_app = MemoryGraph.create_app()
                dialog_lines = '\n'.join(f'user: {u}\nassistant: {a}' for u, a in history_for_summary)
                mem_prompt = f"""请用客观简洁的中文归纳最近这段对话的核心进展与状态变化（不超过 150 字，不编造事实）：\n\n{dialog_lines}"""
                mem_res = mem_app.invoke({'messages': [HumanMessage(content=mem_prompt)]})
                friend_obj.session_summary = (mem_res['messages'][-1].content or '').strip()
                print(f'[Turn 10 Summary] {friend_obj.session_summary}', flush=True)

    # 硬性工程统计（覆盖全部 20 轮真实输出）
    replies = [t['reply'] for t in turns_log]
    companion_replies = [t['reply'] for t in turns_log if t['tag'] != 'plain_direct_switch']
    jaccards = _max_prev_jaccard(replies)
    for t, jac in zip(turns_log, jaccards):
        t['max_prev_bigram_jaccard'] = jac

    tag_leaks = sum(1 for r in replies if '[m|' in r or any(f'[{e}]' in r.lower() for e in ('neutral', 'angry', 'sad', 'happy')))
    ai_boilerplates = sum(1 for r in companion_replies if any(p in r.lower() for p in _AI_FLAVOR_PATTERNS))
    stiff_openers = sum(1 for r in companion_replies if any(r.startswith(s) for s in _STIFF_OPENERS))
    binary_questions = sum(1 for r in companion_replies if _BINARY_QUESTION_RE.search(r))
    stacked_subjects = sum(1 for r in companion_replies if '我星汐' in r)
    markdown_bullets = sum(1 for r in companion_replies if re.search(r'(?:^|\n)\s*(?:[-*]|\d+\.)\s+', r))
    bracket_actions = sum(1 for r in companion_replies if re.search(r'[（(][^）)]{1,18}(?:笑|叹气|眨眼|点头|托腮|趴|摇)[^）)]{0,8}[）)]', r))
    mean_len = round(sum(len(r) for r in companion_replies) / max(len(companion_replies), 1), 1)
    max_jaccard = max(jaccards) if jaccards else 0.0
    avg_jaccard = round(sum(jaccards[1:]) / max(len(jaccards) - 1, 1), 4)

    judge = _judge_transcript(turns_log, memory_text, friend_obj.session_summary)
    model_name = chat_graph_mod._env('CHAT_MODEL', 'DEEPSEEK_MODEL', default='deepseek-chat')

    return {
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'model': model_name,
        'character': char_obj.name,
        'turns_count': len(turns_log),
        'summary_after_turn_10': friend_obj.session_summary,
        'objective_metrics': {
            'tag_leaks': tag_leaks,
            'ai_boilerplate_leaks': ai_boilerplates,
            'stiff_openers': stiff_openers,
            'binary_choice_questions': binary_questions,
            'stacked_self_subject': stacked_subjects,
            'markdown_lists_in_companion': markdown_bullets,
            'bracket_actions_in_companion': bracket_actions,
            'companion_avg_chars': mean_len,
            'avg_max_prev_bigram_jaccard': avg_jaccard,
            'peak_prev_bigram_jaccard': max_jaccard,
        },
        'llm_judge': judge,
        'turns': turns_log,
    }


def main():
    docs_dir = Path(__file__).resolve().parents[1]
    report = run_real_companion_eval()
    out_path = docs_dir / 'real_companion_eval_report.json'
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print('\n=== 真实模型 20 轮陪伴评测摘要 ===')
    print(json.dumps({
        'model': report['model'],
        'objective_metrics': report['objective_metrics'],
        'llm_judge': report['llm_judge'],
    }, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
