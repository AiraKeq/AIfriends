"""离线中文聊天“AI 味”语言体检脚本（AIFriends 修订版，2026-12-15）。

检查目标按项目现行标准修订：
  - 缺陷：AI 套话/客服腔、假对比/排比/破折号、杠精反问、冷漠或指使性短词、固定起手词；
  - 仅作记录（不奖励也不惩罚）：回复长短、是否带问句、≥3 小句占比、开头重复。

项目原则：人说话是有情感的；生硬短词（歇着/睡吧/快躺/随便/就行）不是“像人”，而是冷漠。
"""
import argparse
import json
import re
import sqlite3
import statistics
from collections import Counter
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parent
BACKEND_DIR = EXP_DIR.parents[3]
DB_PATH = BACKEND_DIR / 'db.sqlite3'

# 真正的 AI 套话与客服腔（不收录“其实/啊/吧”等自然口语）
FILLER_AND_CLICHE_PATTERNS = [
    r'作为一个?AI',
    r'AI助手',
    r'希望这能帮到',
    r'如果您',
    r'首先[，,]',
    r'其次[，,]',
    r'总而言之',
    r'综上所述',
    r'值得一提的是',
    r'听起来确实',
    r'我理解你的感受',
    r'不过话说回来',
    r'可用信息.*有限',
    r'进行.{1,6}(?:沟通|调整|确认|分析|处理)',
]

# 冷漠/指使的短词：需人工复核，命中不等于一定错（例如“睡吧”在亲近角色里也可能是关心）
COLD_SHORT_PATTERNS = [
    r'歇着', r'睡吧', r'快躺', r'随便', r'就行', r'别纠结', r'别硬撑', r'别硬扛', r'别想太多',
]

# 陪伴模板/固定句式（用户 2026-12-16：正常人说话很少依赖句式）
TEMPLATE_PHRASE_PATTERNS = [
    r'这种.{0,12}感觉', r'不光是.{0,12}还有', r'不过你愿意.{0,12}说明',
    r'我在这儿(?:听着|陪着)', r'别急着跟自己', r'心里.{0,4}也?正常',
]

# 句尾问句（仅作中性记录；本项目允许正常关心式问句）
QUESTION_ENDING_RE = re.compile(
    r'(?:[？?]|(?:了吗|了没|好不好|行不行|成不|对不对|是不是|你觉得呢|怎么突然|啥样|出太阳没|松快了没|忙什么去了|怎么了|咋了)[。！!]?)$'
)
# 杠精反问（需人工复核）
RHETORICAL_RE = re.compile(r'(?:难道|是不是.{0,6}吗|怎么能.{0,6}呢|还不.{0,6}吗)')
# 对称 / 假对比 / 过度破折号
SYMMETRY_RE = re.compile(r'(?:不是.{1,12}(?:而是|，是)|不仅.{1,12}而且|既.{1,10}又|一方面.{1,15}另一方面|——)')
# 固定起手词（候选；“其实”“嗯”“行吧”等自然口语不在此列）
OPENER_TRANSITION_RE = re.compile(r'^(?:不过|说实话|坦白讲|哎哟|哎呀)')
# 口语温度线索（仅作参考，不参与评分）
WARM_CONNECTOR_RE = re.compile(r'(?:啊|吧|呢|其实|挺不错|需要我推荐|陪你|休息一下)')


def percentile(sorted_vals: list[int | float], p: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    k = (len(sorted_vals) - 1) * p
    f = int(k)
    c = min(f + 1, len(sorted_vals) - 1)
    return float(sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * (k - f))


def strip_source_line(text: str) -> str:
    """剔除 RAG 末尾（来源：《...》）统计纯口语正文节奏。"""
    lines = [ln for ln in (text or '').splitlines() if not ln.strip().startswith('（来源：')]
    return '\n'.join(lines).strip()


def audit_texts(texts: list[str], label: str = '样本') -> dict:
    cleaned = [strip_source_line(t) for t in texts if (t or '').strip()]
    if not cleaned:
        return {'label': label, 'count': 0}

    lengths = sorted(len(t) for t in cleaned)
    short_ratio = sum(1 for n in lengths if n <= 8) / len(lengths)
    mid_ratio = sum(1 for n in lengths if 18 <= n <= 45) / len(lengths)

    question_hits = sum(1 for t in cleaned if QUESTION_ENDING_RE.search(t))
    rhetorical_hits = sum(1 for t in cleaned if RHETORICAL_RE.search(t))
    cliche_hits = sum(1 for t in cleaned if any(re.search(p, t) for p in FILLER_AND_CLICHE_PATTERNS))
    symmetry_hits = sum(1 for t in cleaned if SYMMETRY_RE.search(t))
    opener_hits = sum(1 for t in cleaned if OPENER_TRANSITION_RE.match(t))
    cold_tokens = Counter()
    cold_texts = 0
    for t in cleaned:
        hits = [p for p in COLD_SHORT_PATTERNS if re.search(p, t)]
        if hits:
            cold_texts += 1
            for h in hits:
                cold_tokens[h] += 1
    template_tokens = Counter()
    template_texts = 0
    for t in cleaned:
        hits = [p for p in TEMPLATE_PHRASE_PATTERNS if re.search(p, t)]
        if hits:
            template_texts += 1
            for h in hits:
                template_tokens[h] += 1
    warm_hits = sum(1 for t in cleaned if WARM_CONNECTOR_RE.search(t))

    # 多句分段统计（以句号/问号/叹号切分，仅作参考）
    clause_counts = []
    for t in cleaned:
        parts = [p for p in re.split(r'[。！？!?]+', t) if p.strip()]
        clause_counts.append(len(parts))
    three_beat_ratio = sum(1 for c in clause_counts if c >= 3) / len(clause_counts)

    # 开头前两字重复度（衡量是否总是同一个起手式）
    prefixes = Counter(t[:2] for t in cleaned if len(t) >= 2)
    top_prefixes = prefixes.most_common(3)
    repeated_prefix_ratio = sum(cnt for _p, cnt in prefixes.items() if cnt >= 2) / len(cleaned)

    return {
        'label': label,
        'count': len(cleaned),
        'len_min': lengths[0],
        'len_p25': round(percentile(lengths, 0.25), 1),
        'len_p50': round(percentile(lengths, 0.50), 1),
        'len_p90': round(percentile(lengths, 0.90), 1),
        'len_max': lengths[-1],
        'len_stdev': round(statistics.pstdev(lengths), 1),
        'short_le8_pct': round(short_ratio * 100, 1),
        'len_18_45_pct': round(mid_ratio * 100, 1),
        'question_ending_pct': round(question_hits / len(cleaned) * 100, 1),
        'rhetorical_pct': round(rhetorical_hits / len(cleaned) * 100, 1),
        'cliche_filler_pct': round(cliche_hits / len(cleaned) * 100, 1),
        'symmetry_dash_pct': round(symmetry_hits / len(cleaned) * 100, 1),
        'opener_transition_pct': round(opener_hits / len(cleaned) * 100, 1),
        'multi_clause_ge3_pct': round(three_beat_ratio * 100, 1),
        'repeated_2char_prefix_pct': round(repeated_prefix_ratio * 100, 1),
        'top_prefixes': top_prefixes,
        'cold_short_phrase_pct': round(cold_texts / len(cleaned) * 100, 1),
        'cold_short_top': cold_tokens.most_common(5),
        'template_phrase_pct': round(template_texts / len(cleaned) * 100, 1),
        'template_phrase_top': template_tokens.most_common(5),
        'warm_connector_pct': round(warm_hits / len(cleaned) * 100, 1),
    }


def load_db_messages(limit: int = 82) -> list[str]:
    if not DB_PATH.exists():
        return []
    con = sqlite3.connect(str(DB_PATH))
    try:
        rows = con.execute(
            'SELECT output FROM web_friend_message ORDER BY id DESC LIMIT ?',
            (limit,),
        ).fetchall()
        return [r[0] for r in rows if r and r[0]]
    finally:
        con.close()


def print_report(report: dict):
    if not report.get('count'):
        print(f"[{report['label']}] 无有效样本")
        return
    print(
        f"\n=== {report['label']}（共 {report['count']} 条）===\n"
        f"  字数（参考）：最小 {report['len_min']} | P25={report['len_p25']} | 中位={report['len_p50']} | "
        f"P90={report['len_p90']} | 最大 {report['len_max']} | 标准差={report['len_stdev']}\n"
        f"  节奏（参考，不奖励短句）：≤8字 {report['short_le8_pct']}% | 18–45字 {report['len_18_45_pct']}% | "
        f"≥3句 {report['multi_clause_ge3_pct']}% | 句尾带问句 {report['question_ending_pct']}%\n"
        f"  需修缺陷：AI套话/客服过渡 {report['cliche_filler_pct']}% | 假对比/破折号 {report['symmetry_dash_pct']}% | "
        f"杠精反问 {report['rhetorical_pct']}% | 冷漠/指使短词 {report['cold_short_phrase_pct']}%（命中：{report['cold_short_top']}）\n"
        f"  模板/固定句式：{report['template_phrase_pct']}%（命中：{report['template_phrase_top']}）\n"
        f"  起手式（候选）：固定起手词 {report['opener_transition_pct']}% | 前2字重复 {report['repeated_2char_prefix_pct']}% | "
        f"高频开头 {report['top_prefixes']}\n"
        f"  口语温度线索（参考）：自然语气/关心词 {report['warm_connector_pct']}%\n"
        f"  说明：长短与是否带问句本身不是缺陷；本项目要求人说话有情感，冷漠短词才是缺陷，请结合人工复核。"
    )


def main():
    parser = argparse.ArgumentParser(description='中文角色聊天 AI 味语言体检（AIFriends 修订版）')
    parser.add_argument('--db', action='store_true', help='扫描本地 db.sqlite3 历史消息')
    parser.add_argument('--json', type=str, help='扫描指定实验结果 JSON 文件')
    args = parser.parse_args()

    if args.db or not args.json:
        db_texts = load_db_messages()
        print_report(audit_texts(db_texts, '本地数据库历史对话 (web_friend_message)'))

        prev_exp = BACKEND_DIR / 'web' / 'documents' / 'experiments' / 'persona_humanlikeness_20261214' / 'latency_ablation_results.json'
        if prev_exp.exists():
            data = json.loads(prev_exp.read_text(encoding='utf-8'))
            for arm_name, arm_val in (data.get('arms') or {}).items():
                outs = [
                    t['output']
                    for sc in (arm_val.get('scenarios') or [])
                    for t in (sc.get('turns') or [])
                ]
                print_report(audit_texts(outs, f'上轮实验 [{arm_name}]'))

    if args.json:
        p = Path(args.json)
        data = json.loads(p.read_text(encoding='utf-8'))
        for arm_name, arm_val in (data.get('arms') or {}).items():
            outs = [
                t['output']
                for sc in (arm_val.get('scenarios') or [])
                for t in (sc.get('turns') or [])
            ]
            print_report(audit_texts(outs, f'本次实验 [{arm_name}]'))


if __name__ == '__main__':
    main()
