# -*- coding: utf-8 -*-
"""指标区分效度检验：正式日风险用到的指标之间是不是在测同一件事。

为什么值得做：risk-v2 的五维权重里 nightlight_change / refugee_change / event_severity
长期缺测，实际参与合成的只剩 conflict_frequency 与 sentiment_avg，
再归一后权重变成 0.545 / 0.455。如果这两项本身高度相关，
所谓"两个维度"其实是同一个信号被计了两遍，风险分的解释就要改写。

输出：可用指标对的 Pearson + Spearman，|r| >= 0.80 记为高重叠警示；
     并如实列出因无逐日落盘值而无法检验的指标，不含糊带过。

用法：
    python scripts/indicator_discriminant.py            # 读 daily_risk.jsonl
    python scripts/indicator_discriminant.py --min-n 60 # 提高最小样本量
"""
import argparse
import io
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding='utf-8')

INDICATOR_ZH = {
    'conflict_frequency': '冲突频次',
    'sentiment_avg': '情感均值',
    'nightlight_change': '夜光变化',
    'refugee_change': '流离失所变化',
    'event_severity': '事件严重度',
}
# 路线图 P1-1.3 的高重叠警示线
HIGH_OVERLAP = 0.80


def series_from_daily(path):
    """按业务日取每个指标的最新一条有值观测（同日多行是快照追加，取 recorded_at 最新）。"""
    latest = {}
    for line in io.open(path, encoding='utf-8'):
        if not line.strip():
            continue
        row = json.loads(line)
        day = row.get('date')
        if not day:
            continue
        key = (day, row.get('region', 'MMR'))
        stamp = row.get('recorded_at') or ''
        if key in latest and latest[key][0] >= stamp:
            continue
        latest[key] = (stamp, row)
    out = defaultdict(dict)
    for (day, _region), (_stamp, row) in latest.items():
        scores = (row.get('details') or {}).get('indicator_scores') or {}
        for name, val in scores.items():
            if isinstance(val, dict) and val.get('value') is not None:
                out[name][day] = float(val['value'])
    return out


def pearson(xs, ys):
    n = len(xs)
    if n < 3:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    sxx = sum((a - mx) ** 2 for a in xs)
    syy = sum((b - my) ** 2 for b in ys)
    if sxx <= 0 or syy <= 0:
        return None
    return sxy / (sxx * syy) ** 0.5


def ranks(values):
    order = sorted(range(len(values)), key=lambda i: values[i])
    out = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        avg = (i + j) / 2 + 1
        for k in range(i, j + 1):
            out[order[k]] = avg
        i = j + 1
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--daily', default='', help='daily_risk.jsonl 路径，默认从 DATA_ROOT 推导')
    ap.add_argument('--min-n', type=int, default=30, help='少于该样本量不出相关系数')
    ap.add_argument('--out', default='logs/indicator_discriminant.json')
    args = ap.parse_args()

    if args.daily:
        path = Path(args.daily)
    else:
        from utils.config import get_data_paths
        path = Path(get_data_paths()['processed']) / 'daily_risk.jsonl'
    if not path.exists():
        print('日指标文件不存在：%s' % path)
        return 1

    series = series_from_daily(path)
    present = {k: v for k, v in series.items() if len(v) >= args.min_n}
    missing = [k for k, v in sorted(series.items()) if len(v) < args.min_n]
    never = sorted(set(INDICATOR_ZH) - set(series))

    keys = sorted(present)
    pairs = []
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            days = sorted(set(present[a]) & set(present[b]))
            if len(days) < args.min_n:
                continue
            xs = [present[a][d] for d in days]
            ys = [present[b][d] for d in days]
            r = pearson(xs, ys)
            rho = pearson(ranks(xs), ranks(ys))
            pairs.append({
                'pair': [a, b], 'n_days': len(days),
                'pearson': None if r is None else round(r, 4),
                'spearman': None if rho is None else round(rho, 4),
                'high_overlap_warning': bool(r is not None and abs(r) >= HIGH_OVERLAP),
            })

    result = {
        'version': 'indicator-discriminant-v1',
        'source': str(path.name),
        'threshold_abs_r': HIGH_OVERLAP,
        'min_n': args.min_n,
        'coverage': {k: len(v) for k, v in sorted(series.items())},
        'evaluable': keys,
        'insufficient_series': missing,
        'no_daily_values_at_all': never,
        'pairs': pairs,
        'warnings': [p for p in pairs if p['high_overlap_warning']],
        'note': ('区分效度只看正式日风险里真正有值的指标。缺测项不是"效度好"，'
                 '而是根本没进模型——risk-v2 的五维在缺测时会再归一，'
                 '实际权重集中在有值的少数几项上。'),
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding='utf-8')

    print('可评估指标=%s；各指标有值业务日=%s' % (keys, result['coverage']))
    print('完全没有逐日值的指标=%s' % never)
    for p in pairs:
        print('  %s vs %s: n=%d Pearson=%s Spearman=%s%s'
              % (p['pair'][0], p['pair'][1], p['n_days'], p['pearson'], p['spearman'],
                 '  ← 高重叠警示' if p['high_overlap_warning'] else ''))
    print('输出：%s' % out_path)
    return 0


if __name__ == '__main__':
    sys.exit(main())
