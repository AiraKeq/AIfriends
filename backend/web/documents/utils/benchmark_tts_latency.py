"""真实阿里云百炼 CosyVoice 语音首包延迟（TTFA）优化前后 A/B 对照压测脚本。

在同等模拟大模型出字节奏下，交替测试：
- baseline: 旧策略（缓冲满 48 字或遇句末标点 `。！？!?\\n` 才送入 TTS）
- optimized: 新策略（`should_flush_tts_chunk`：首段满 8 字遇逗号/顿号停顿即提早发包）
输出单路交替与 2 并发实测 `p50 / p95 / mean` 首音频延迟（TTFA）到 `tts_latency_report.json`。
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import sys
import threading
import time

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
    import django
    django.setup()

from dotenv import load_dotenv

from web.chat_cancellation import CancellableQueue, ChatRun
from web.models.character import DEFAULT_VOICE_ID
from web.views.friend.message.chat.tts_client import (
    model_for_voice,
    should_flush_tts_chunk,
    stream_dashscope_tts,
)

_BENCH_SAMPLES: tuple[str, ...] = (
    '我也刚好有点饿了，今晚记得吃点热饭热菜，别拿冷食凑合。',
    '累成这样别硬撑着啦，实在懒得动就靠着歇会儿，有我在呢。',
    '其实重点就在于边界复核，当向量距离落在模糊区时，必须由词法分数兜底。',
    '这事儿确实有点让人头大，先深呼吸把情绪顺下来，咱们一条一条慢慢拆解。',
    '前端并发请求同时失效时，只需共享同一个刷新承诺对象，就能彻底避免重复换票。',
    '忙完这一阵子总算能喘口气，周末别总憋在屋里发呆了，下楼逛一逛吹吹风吧。',
)


def _baseline_flush(buf: str, *, first_chunk: bool = False) -> bool:
    return bool(buf) and (len(buf) >= 48 or any(ch in buf for ch in '。！？!?\n'))


def _percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return round(ordered[0], 1)
    idx = (len(ordered) - 1) * p
    lo = math.floor(idx)
    hi = math.ceil(idx)
    if lo == hi:
        return round(ordered[lo], 1)
    val = ordered[lo] + (ordered[hi] - ordered[lo]) * (idx - lo)
    return round(val, 1)


def _stats(values: list[float]) -> dict:
    return {
        'count': len(values),
        'min_ms': round(min(values), 1) if values else 0.0,
        'p50_ms': _percentile(values, 0.50),
        'p95_ms': _percentile(values, 0.95),
        'mean_ms': round(sum(values) / len(values), 1) if values else 0.0,
        'max_ms': round(max(values), 1) if values else 0.0,
    }


async def _run_single_tts_trial(
    text: str,
    *,
    policy: str,
    voice: str = DEFAULT_VOICE_ID,
    chars_per_step: int = 2,
    step_interval_s: float = 0.04,
) -> dict:
    run = ChatRun(timeout=30)
    text_q = CancellableQueue(run, maxsize=64)
    out_q = CancellableQueue(run, maxsize=256)
    first_audio_at: float | None = None
    audio_frames = 0
    first_push_at: float | None = None
    flush_fn = should_flush_tts_chunk if policy == 'optimized' else _baseline_flush

    t0 = time.perf_counter()

    async def producer():
        nonlocal first_push_at
        buf = ''
        first_sent = False
        for i in range(0, len(text), chars_per_step):
            chunk = text[i:i + chars_per_step]
            buf += chunk
            if flush_fn(buf, first_chunk=not first_sent):
                if first_push_at is None:
                    first_push_at = time.perf_counter()
                text_q.put(buf)
                buf = ''
                first_sent = True
            await asyncio.sleep(step_interval_s)
        if buf:
            if first_push_at is None:
                first_push_at = time.perf_counter()
            text_q.put(buf)
        text_q.put(None)

    class _RecordingOutQueue:
        def put(self, item):
            nonlocal first_audio_at, audio_frames
            if isinstance(item, dict) and item.get('audio'):
                audio_frames += 1
                if first_audio_at is None:
                    first_audio_at = time.perf_counter()
            out_q.put(item)

    await asyncio.gather(
        producer(),
        stream_dashscope_tts(text_q, _RecordingOutQueue(), voice),
    )
    total_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    ttfa_ms = round(((first_audio_at or time.perf_counter()) - t0) * 1000.0, 1)
    first_push_ms = round(((first_push_at or time.perf_counter()) - t0) * 1000.0, 1)
    return {
        'policy': policy,
        'text_len': len(text),
        'first_push_ms': first_push_ms,
        'ttfa_ms': ttfa_ms,
        'total_ms': total_ms,
        'audio_frames': audio_frames,
    }


async def run_tts_benchmark() -> dict:
    load_dotenv(Path(__file__).resolve().parents[4] / '.env')
    voice = DEFAULT_VOICE_ID

    # 预热 1 次，避免首连 DNS / TLS 冷启动污染对照统计
    await _run_single_tts_trial(_BENCH_SAMPLES[0], policy='baseline', voice=voice)

    # 1. 单路交替对照（6 句 × 2 轮 = 每组 12 次，AB / BA 交替消除网络时间漂移）
    single_records: list[dict] = []
    for round_idx in range(2):
        for s_idx, text in enumerate(_BENCH_SAMPLES):
            order = ('baseline', 'optimized') if (round_idx + s_idx) % 2 == 0 else ('optimized', 'baseline')
            for policy in order:
                rec = await _run_single_tts_trial(text, policy=policy, voice=voice)
                rec['sample_idx'] = s_idx
                rec['round'] = round_idx + 1
                single_records.append(rec)
                print(
                    f'[Single r{round_idx + 1} s{s_idx + 1}] {policy:<9} '
                    f'push={rec["first_push_ms"]}ms ttfa={rec["ttfa_ms"]}ms frames={rec["audio_frames"]}',
                    flush=True,
                )

    # 2. 2 并发受控槽位实测（贴合线上 TTS_MAX_CONCURRENT=2，每组 3 批 × 2 并发 = 6 次）
    conc_records: list[dict] = []
    for b_idx in range(3):
        pair_texts = [_BENCH_SAMPLES[(b_idx * 2) % len(_BENCH_SAMPLES)], _BENCH_SAMPLES[(b_idx * 2 + 1) % len(_BENCH_SAMPLES)]]
        order = ('baseline', 'optimized') if b_idx % 2 == 0 else ('optimized', 'baseline')
        for policy in order:
            batch_res = await asyncio.gather(
                *(_run_single_tts_trial(t, policy=policy, voice=voice) for t in pair_texts)
            )
            for rec in batch_res:
                rec['batch'] = b_idx + 1
                conc_records.append(rec)
            print(
                f'[Conc-2 b{b_idx + 1}] {policy:<9} ttfas={[r["ttfa_ms"] for r in batch_res]}',
                flush=True,
            )

    def summarize(records: list[dict]) -> dict:
        base_ttfa = [r['ttfa_ms'] for r in records if r['policy'] == 'baseline']
        opt_ttfa = [r['ttfa_ms'] for r in records if r['policy'] == 'optimized']
        base_push = [r['first_push_ms'] for r in records if r['policy'] == 'baseline']
        opt_push = [r['first_push_ms'] for r in records if r['policy'] == 'optimized']
        b_s = _stats(base_ttfa)
        o_s = _stats(opt_ttfa)
        return {
            'baseline': b_s,
            'optimized': o_s,
            'first_push_mean_ms': {
                'baseline': _stats(base_push)['mean_ms'],
                'optimized': _stats(opt_push)['mean_ms'],
            },
            'p50_delta_ms': round(o_s['p50_ms'] - b_s['p50_ms'], 1),
            'p50_reduction_pct': round((b_s['p50_ms'] - o_s['p50_ms']) / max(b_s['p50_ms'], 1.0) * 100.0, 1),
            'p95_delta_ms': round(o_s['p95_ms'] - b_s['p95_ms'], 1),
            'p95_reduction_pct': round((b_s['p95_ms'] - o_s['p95_ms']) / max(b_s['p95_ms'], 1.0) * 100.0, 1),
            'mean_delta_ms': round(o_s['mean_ms'] - b_s['mean_ms'], 1),
            'mean_reduction_pct': round((b_s['mean_ms'] - o_s['mean_ms']) / max(b_s['mean_ms'], 1.0) * 100.0, 1),
        }

    return {
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'voice_id': voice,
        'model': model_for_voice(voice),
        'token_pacing': '2 chars / 40ms (≈50 chars/s 恒定出字节奏，隔离文本策略变量)',
        'single_stream_ab': summarize(single_records),
        'concurrent_2_ab': summarize(conc_records),
        'single_trials': single_records,
        'concurrent_2_trials': conc_records,
    }


def main():
    docs_dir = Path(__file__).resolve().parents[1]
    report = asyncio.run(run_tts_benchmark())
    out_path = docs_dir / 'tts_latency_report.json'
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print('\n=== 真实 CosyVoice TTFA 延迟 A/B 对比摘要 ===')
    print(json.dumps({
        'model': report['model'],
        'single_stream_ab': report['single_stream_ab'],
        'concurrent_2_ab': report['concurrent_2_ab'],
    }, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
