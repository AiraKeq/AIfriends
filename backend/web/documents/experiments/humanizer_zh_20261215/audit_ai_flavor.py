"""离线中文聊天“AI 味”语言质感体检脚本。

可直接扫描本地 db.sqlite3 的历史聊天回复、过往实验 JSON，以及本轮实验输出，
统计字数分布方差、超短句占比、句尾追问/反问率、套话路标、三件套对称结构与开头自重复率。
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

# 来自 Humanizer-zh + 中文陪聊病灶的高频套话与路标词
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
    r'听起来',
    r'我理解你的感受',
    r'不过话说回来',
    r'说实话',
    r'坦白讲',
    r'可用信息.*有限',
    r'进行.{1,6}(?:沟通|调整|确认|分析|处理)',
    r'(?:^|[，。])[不倒就可]?(?:过|是|有点|太).{0,2}(?:好奇|提醒|记得|还是|真的)',
]

# 陪聊特有的“句尾追问 / 反问试探”痕迹
TRAILING_QUESTION_RE = re.compile(
    r'(?:[？?]|(?:了吗|了没|好不好|行不行|成不|对不对|是不是|你觉得呢|怎么突然|啥样|出太阳没|松快了没|忙什么去了|怎么了|咋了)[。！!]?)$'
)
RHETORICAL_RE = re.compile(r'(?:难道|是不是.*吗|怎么能.*呢|还不.*吗)')

# 对称 / 假对比 / 过度破折号结构
SYMMETRY_RE = re.compile(r'(?:不是.{1,12}而是|不仅.{1,12}而且|既.{1,10}又|一方面.{1,15}另一方面|——)')

# 固定套路开场白或频繁使用的口头过渡
OPENER_TRANSITION_RE = re.compile(r'^(?:其实|不过|说实话|行吧|哎哟|哎呀|嗯|确实|听起来)')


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
    mid_zone_ratio = sum(1 for n in lengths if 18 <= n <= 45) / len(lengths)

    trailing_q_hits = sum(1 for t in cleaned if TRAILING_QUESTION_RE.search(t))
    rhetorical_hits = sum(1 for t in cleaned if RHETORICAL_RE.search(t))
    cliche_hits = sum(1 for t in cleaned if any(re.search(p, t) for p in FILLER_AND_CLICHE_PATTERNS))
    symmetry_hits = sum(1 for t in cleaned if SYMMETRY_RE.search(t))
    opener_hits = sum(1 for t in cleaned if OPENER_TRANSITION_RE.match(t))

    # 多句分段统计（以句号/问号/叹号切分）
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
        'comfort_18_45_pct': round(mid_zone_ratio * 100, 1),
        'trailing_question_pct': round(trailing_q_hits / len(cleaned) * 100, 1),
        'rhetorical_pct': round(rhetorical_hits / len(cleaned) * 100, 1),
        'cliche_filler_pct': round(cliche_hits / len(cleaned) * 100, 1),
        'symmetry_dash_pct': round(symmetry_hits / len(cleaned) * 100, 1),
        'opener_transition_pct': round(opener_hits / len(cleaned) * 100, 1),
        'multi_clause_ge3_pct': round(three_beat_ratio * 100, 1),
        'repeated_2char_prefix_pct': round(repeated_prefix_ratio * 100, 1),
        'top_prefixes': top_prefixes,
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
        f"  字数分布：最小 {report['len_min']} | P25={report['len_p25']} | 中位={report['len_p50']} | "
        f"P90={report['len_p90']} | 最大 {report['len_max']} | 标准差={report['len_stdev']}\n"
        f"  节奏分布：超短反应(<=8字) {report['short_le8_pct']}% | 舒适区挤堆(18-45字) {report['comfort_18_45_pct']}% | "
        f">=3句工整段 {report['multi_clause_ge3_pct']}%\n"
        f"  AI味病灶：句尾追问/试探 {report['trailing_question_pct']}% | 反问句 {report['rhetorical_pct']}% | "
        f"套话/书面过渡 {report['cliche_filler_pct']}% | 对称/破折号 {report['symmetry_dash_pct']}%\n"
        f"  套路重复：固定起手式 {report['opener_transition_pct']}% | 前2字重复占比 {report['repeated_2char_prefix_pct']}% | "
        f"高频开头 {report['top_prefixes']}"
    )


def main():
    parser = argparse.ArgumentParser(description='中文角色聊天 AI 味语言质感体检')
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
