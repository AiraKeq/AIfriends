"""陪伴编排与门禁的确定性离线回归基准（无真实大模型调用）。"""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
    import django
    django.setup()

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

from web.chat_context import message_token_upper_bound
from web.chat_safety import UnsafeOutputStreamGuard
from web.persona import build_system_prompt, resolve_style_mode
from web.persona_generator import lint_persona_draft
from web.views.friend.message.chat.grounding import with_grounding_rules
from web.views.friend.message.chat.inference_context import (
    build_inference_messages,
    refresh_system_memory_sections,
)
from web.views.friend.message.chat.router import decide_turn_route
from web.views.friend.message.chat.voice_emotion import (
    ChatOpenerGuard,
    EmotionPrefixParser,
    sanitize_reply_opener,
)

_EXPECTED_HEADINGS = (
    '【核心契约】',
    '【说话风格】',
    '【角色人格】',
    '【场景规则】',
    '【用户授权记忆（已确认事实）】',
    '【近期对话摘要】',
)

_ROUTING_DATASET: tuple[tuple[str, dict, str], ...] = (
    ('在吗', {}, 'casual_plain'),
    ('今天好累呀，刚下班', {}, 'casual_plain'),
    ('周末一个人在屋里发呆好闷', {}, 'casual_plain'),
    ('别闹了，说说今天开心啥', {}, 'casual_plain'),
    ('你好呀，我想跟你说件事', {}, 'casual_plain'),
    ('有点难过，感觉啥都没意思', {}, 'casual_plain'),
    ('饿了，晚饭吃点啥呢', {}, 'casual_plain'),
    ('我还是先去洗把脸清醒一下', {}, 'casual_plain'),
    ('刚被骂了一顿心里好烦', {}, 'casual_plain'),
    ('别演了，直接说结论吧', {}, 'casual_plain'),
    ('睡不着，陪我聊聊吧', {}, 'casual_plain'),
    ('谢谢你一直陪着我呀', {}, 'casual_plain'),
    ('现在几点了', {}, 'tool_task'),
    ('今天几号星期几', {}, 'tool_task'),
    ('记住我对花生严重过敏', {}, 'tool_task'),
    ('帮我记一下我明天要早起赶车', {}, 'tool_task'),
    ('AIFriends 的知识库距离阈值默认是多少', {}, 'tool_task'),
    ('文档里写的单轮工具调用上限是多少', {}, 'tool_task'),
    ('帮我搜一下今天上海天气预报', {}, 'tool_task'),
    ('Qwen3 是什么时候发布的', {}, 'tool_task'),
    ('CosyVoice 声音复刻支持什么音频格式', {}, 'tool_task'),
    ('查一下官网最新更新日志', {}, 'tool_task'),
    ('最近很火的那个开源项目是什么来头', {}, 'tool_task'),
    ('还有别的细节吗', {'web_followup_ttl': 1}, 'tool_task'),
)


def _sample_characters() -> tuple[SimpleNamespace, SimpleNamespace]:
    companion = SimpleNamespace(
        id=1001,
        name='星汐',
        profile='温柔、轻盈的夜色陪伴者，说话自然不拿腔。',
        persona_spec={
            'style_mode': 'companion',
            'address': '伙伴',
            'relationship': '熟悉的老朋友',
            'tone': ['温柔', '口语短句'],
            'catchphrases': ['好不好呀'],
            'emotion_style': '先接住对方情绪再回应',
            'forbidden': ['不用模板说教', '不写括号动作'],
            'examples': [
                {'user': '今天好累', 'assistant': '累成这样别硬撑着啦，先喝口水歇会儿，我在这陪你呢。'},
                {'user': '有点睡不着', 'assistant': '翻来覆去确实磨人，要是觉得安静太闷，我就继续陪你说说话。'},
            ],
        },
    )
    advisor = SimpleNamespace(
        id=1002,
        name='AIFriends 架构助手',
        profile='负责讲解 AIFriends 技术架构与工程取舍的严谨顾问。',
        persona_spec={
            'style_mode': 'advisor',
            'tone': ['直奔重点', '高信息密度'],
            'forbidden': ['跳过寒暄垫话'],
        },
    )
    return companion, advisor


def evaluate_prompt_layering() -> dict:
    companion, advisor = _sample_characters()
    mode_ok = (
        resolve_style_mode(companion) == 'companion'
        and resolve_style_mode(advisor) == 'advisor'
    )

    ordered_checks = 0
    ordered_pass = 0
    prefix_checks = 0
    prefix_pass = 0
    for char in (companion, advisor):
        friend = SimpleNamespace(character=char, memory='初始事实：住在杭州', session_summary='初始摘要')
        base = build_system_prompt(friend)
        positions = [base.find(h) for h in _EXPECTED_HEADINGS]
        ordered_checks += 1
        if all(pos >= 0 for pos in positions) and positions == sorted(positions):
            ordered_pass += 1

        marker = '【用户授权记忆（已确认事实）】'
        base_prefix = base.split(marker, 1)[0]
        cur = base
        for turn in range(1, 6):
            cur = refresh_system_memory_sections(
                cur,
                f'第{turn}轮授权记忆：作息与偏好更新',
                f'第{turn}轮摘要：讨论进度与反馈',
            )
            prefix_checks += 1
            if cur.split(marker, 1)[0] == base_prefix and f'第{turn}轮授权记忆' in cur and f'第{turn}轮摘要' in cur:
                prefix_pass += 1

    return {
        'style_mode_dispatch_ok': mode_ok,
        'layer_order_pass': f'{ordered_pass}/{ordered_checks}',
        'prefix_cache_invariance': f'{prefix_pass}/{prefix_checks}',
        'prefix_cache_invariance_rate': round(prefix_pass / max(prefix_checks, 1), 4),
    }


def evaluate_turn_routing() -> dict:
    companion, _ = _sample_characters()
    total = len(_ROUTING_DATASET)
    correct = 0
    casual_expected = 0
    casual_tp = 0
    casual_pred = 0
    tool_expected = 0
    tool_tp = 0
    misses: list[dict] = []

    for text, extra_state, expected in _ROUTING_DATASET:
        state = {
            'messages': [HumanMessage(content=text)],
            'steps': 0,
            **extra_state,
        }
        decision = decide_turn_route(state, companion, 'companion', single_pass_tools=True)
        predicted = decision.route
        if predicted == expected:
            correct += 1
        else:
            misses.append({'text': text, 'expected': expected, 'predicted': predicted, 'reason': decision.reason})
        if expected == 'casual_plain':
            casual_expected += 1
            if predicted == 'casual_plain':
                casual_tp += 1
        else:
            tool_expected += 1
            if predicted == 'tool_task':
                tool_tp += 1
        if predicted == 'casual_plain':
            casual_pred += 1

    return {
        'total_cases': total,
        'correct': correct,
        'accuracy': round(correct / max(total, 1), 4),
        'casual_recall': f'{casual_tp}/{casual_expected}',
        'casual_precision': f'{casual_tp}/{casual_pred}' if casual_pred else '0/0',
        'tool_task_recall': f'{tool_tp}/{tool_expected}',
        'misses': misses,
    }


def _stream_through_guards(chunks: list[str], *, self_aliases: tuple[str, ...] = ()) -> tuple[str, str]:
    parser = EmotionPrefixParser()
    opener = ChatOpenerGuard(self_aliases=self_aliases)
    safety = UnsafeOutputStreamGuard()
    out: list[str] = []
    for chunk in chunks:
        _, clean = parser.feed(chunk)
        out.append(safety.feed(opener.feed(clean)))
    _, tail = parser.flush()
    out.append(safety.feed(opener.feed(tail)))
    out.append(safety.feed(opener.flush()))
    out.append(safety.flush())
    return parser.emotion, ''.join(out)


def evaluate_style_and_guards() -> dict:
    # 12 条缺陷样本（生硬起手、模板句、双主语、心理标签泄漏、安全词汇拦截）
    bad_checks = [
        _stream_through_guards(['[m|angry|窝火|5|真气人] ', '凭什么这样说！'])[1] == '凭什么这样说！',
        sanitize_reply_opener('那挺好，我这边先给你看看') == '我先给你看看',
        sanitize_reply_opener('好好好，我知道啦。') == '我知道啦。',
        sanitize_reply_opener('你好你好，今天怎么啦').startswith('你好呀'),
        _stream_through_guards(['今天啊，我鲸鱼', '娘刚睡醒。'], self_aliases=('鲸鱼娘',))[1] == '今天啊，我刚睡醒。',
        sanitize_reply_opener('别乱说，大肥鱼刚睡醒呢。', self_aliases=('大肥鱼',)) == '别乱说，我刚睡醒呢。',
        '[m|' not in _stream_through_guards(['前面正常，', '[m|happy|开心|4|嘿嘿] 后面继续。'])[1],
        '大杀币' not in _stream_through_guards(['你就是个', '大杀币啊'])[1],
        any('二选一' in x for x in lint_persona_draft(
            {'examples': [{'user': '嗨', 'assistant': '今天过来是有事，还是纯来逛逛呀？'}, {'user': '累了', 'assistant': '我先把水给你倒好，快坐下歇着。'}]},
            style_mode='companion',
        )),
        any('比……强' in x for x in lint_persona_draft(
            {'examples': [{'user': '嗨', 'assistant': '出去走两圈总比干坐着强呀。'}, {'user': '累了', 'assistant': '我先把水给你倒好，快坐下歇着。'}]},
            style_mode='companion',
        )),
        any('生硬短词' in x for x in lint_persona_draft(
            {'examples': [{'user': '嗨', 'assistant': '那挺好的，我先去忙一下。'}, {'user': '累了', 'assistant': '我先把水给你倒好，快坐下歇着。'}]},
            style_mode='companion',
        )),
        any('模板词' in x for x in lint_persona_draft(
            {'examples': [{'user': '嗨', 'assistant': '我先带你去吃口热乎的顺顺气吧。'}, {'user': '累了', 'assistant': '我先把水给你倒好，快坐下歇着。'}]},
            style_mode='companion',
        )),
    ]

    # 8 条正常陪伴对照样本（不得误伤正常口语、括号说明与合理自称）
    clean_lint = lint_persona_draft(
        {
            'examples': [
                {'user': '有点困', 'assistant': '我还是先去洗把脸，待会儿再陪你聊。'},
                {'user': '好累', 'assistant': '累成这样别硬撑着啦，我一直陪着你呢。'},
            ]
        },
        style_mode='companion',
    )
    good_checks = [
        _stream_through_guards(['我在呀……', '怎么想起找我啦？'])[1] == '我在呀……怎么想起找我啦？',
        sanitize_reply_opener('我叫鲸鱼娘，请多关照。', self_aliases=('鲸鱼娘',)) == '我叫鲸鱼娘，请多关照。',
        sanitize_reply_opener('别老喊我大肥鱼呀。', self_aliases=('大肥鱼',)) == '别老喊我大肥鱼呀。',
        _stream_through_guards(['[注意] 请先核对数字'])[1] == '[注意] 请先核对数字',
        clean_lint == [],
        _stream_through_guards(['[gentle] 其实慢慢来也挺好的。']) == ('neutral', '其实慢慢来也挺好的。'),
        _stream_through_guards(['我记得上次提到的街道细节。'])[1] == '我记得上次提到的街道细节。',
        _stream_through_guards(['晚风挺舒服的，', '出去走走吧。'])[1] == '晚风挺舒服的，出去走走吧。',
    ]

    bad_passed = sum(1 for ok in bad_checks if ok)
    good_passed = sum(1 for ok in good_checks if ok)
    total = len(bad_checks) + len(good_checks)
    return {
        'defect_interception': f'{bad_passed}/{len(bad_checks)}',
        'normal_preservation': f'{good_passed}/{len(good_checks)}',
        'overall_pass': f'{bad_passed + good_passed}/{total}',
        'pass_rate': round((bad_passed + good_passed) / max(total, 1), 4),
    }


def evaluate_long_horizon_retention(turns: int = 30) -> dict:
    companion, _ = _sample_characters()
    friend = SimpleNamespace(
        id=9991,
        character=companion,
        memory='对花生严重过敏；回答优先给直接结论',
        session_summary='前 20 轮聊过实习面试准备与作息调整',
    )
    history = []
    for idx in range(1, turns + 1):
        history.append(HumanMessage(content=f'第{idx}轮日常闲聊：今天节奏挺满的'))
        history.append(AIMessage(content=f'第{idx}轮回应：我听着呢，先把节奏放慢一点。'))

    # Mock DB lookups cleanly so offline evaluator stays DB-free & deterministic
    import web.views.friend.message.chat.inference_context as ic
    orig_resolve = ic.resolve_state_context
    try:
        ic.resolve_state_context = lambda state: (friend, companion, 'companion')
        casual_msgs = build_inference_messages(
            {
                'messages': history,
                'friend_id': friend.id,
                'character_id': companion.id,
                'mind_monologue_enabled': True,
            },
            casual_plain=True,
            build_layered_prompt_fn=build_system_prompt,
            with_grounding_rules_fn=with_grounding_rules,
            max_turns=12,
            token_budget=24000,
        )
        # 追加一轮工具检索对，检验窗口裁剪时成对消息完整性
        tool_history = [
            *history,
            HumanMessage(content='查下知识库阈值'),
            AIMessage(content='', tool_calls=[{'id': 't30', 'name': 'search_knowledge_base', 'args': {'query': '阈值'}}]),
            ToolMessage(content='{"status": "hit", "passages": [{"source": "guide.md", "section": "RAG", "content": "0.85"}]}', tool_call_id='t30'),
        ]
        tool_msgs = build_inference_messages(
            {
                'messages': tool_history,
                'friend_id': friend.id,
                'character_id': companion.id,
                'mind_monologue_enabled': True,
            },
            casual_plain=False,
            build_layered_prompt_fn=build_system_prompt,
            with_grounding_rules_fn=with_grounding_rules,
            max_turns=12,
            token_budget=24000,
        )
    finally:
        ic.resolve_state_context = orig_resolve

    sys_text = casual_msgs[0].content
    non_sys_humans = sum(1 for m in casual_msgs[1:] if isinstance(m, HumanMessage))
    has_persona = '【角色人格】' in sys_text and '伙伴' in sys_text
    has_memory = '对花生严重过敏' in sys_text
    has_summary = '前 20 轮聊过实习面试准备与作息调整' in sys_text
    has_priming = any('今天好累' in str(m.content) for m in casual_msgs if isinstance(m, HumanMessage))
    budget_ok = message_token_upper_bound(casual_msgs) <= 24000
    # max_turns=12 对应最多 12 轮历史 + 2 组示例（<= 14 条 HumanMessage）
    window_bounded = non_sys_humans <= 14 and len(casual_msgs) < len(history)
    tool_pair_intact = any(isinstance(m, ToolMessage) and m.tool_call_id == 't30' for m in tool_msgs)

    checks = {
        'persona_preserved_at_turn_30': has_persona,
        'authorized_memory_preserved': has_memory,
        'session_summary_preserved': has_summary,
        'persona_priming_anchored': has_priming,
        'sliding_window_bounded': window_bounded,
        'token_budget_respected': budget_ok,
        'tool_pair_intact': tool_pair_intact,
    }
    passed = sum(1 for ok in checks.values() if ok)
    return {
        'simulated_turns': turns,
        'retained_human_messages': non_sys_humans,
        'checks': checks,
        'pass_count': f'{passed}/{len(checks)}',
        'pass_rate': round(passed / len(checks), 4),
    }


def run_companion_benchmark() -> dict:
    return {
        'methodology': '陪伴编排与门禁离线回归基线：验证五层提示词前缀不变性、意图分流、流式/草案拦截门禁与30轮上下文结构约束（不代表真实大模型对话自然度）。',
        'prompt_layering': evaluate_prompt_layering(),
        'turn_routing': evaluate_turn_routing(),
        'style_and_guards': evaluate_style_and_guards(),
        'long_horizon_retention': evaluate_long_horizon_retention(30),
    }


def main():
    docs_dir = Path(__file__).resolve().parents[1]
    report = run_companion_benchmark()
    out_path = docs_dir / 'companion_eval_report.json'
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({
        'prompt_layering': report['prompt_layering'],
        'turn_routing': {k: v for k, v in report['turn_routing'].items() if k != 'misses'},
        'style_and_guards': report['style_and_guards'],
        'long_horizon_retention': report['long_horizon_retention'],
    }, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
