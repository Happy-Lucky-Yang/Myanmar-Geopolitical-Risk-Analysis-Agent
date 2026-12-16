# -*- coding: utf-8 -*-
"""analyzer.viirs_compare - 夜光月度序列与冲突事件数的同屏对照

用途：遥感页需要把「某区域的月度平均辐亮度」和「同区域月度冲突事件数」画在一起，
直观支撑论文里"灯光变暗与冲突升级是否同步"的讨论。

三条硬约束（与项目既有红线一致）：
1. 缺测不补零、不插值：夜光缺月照实留 None；事件月落在事件库覆盖区间之外也留 None，
   因为「没采到」与「真的是 0 起」是两件不同的事，混成 0 会造出假低谷。
2. 只描述不因果：给出 Pearson r 与置换检验 p 值，并显式标注非因果、口径为实验序列。
3. 异常月只标记不修正：把夜光侧的 flags 原样带出去，交给前端展示。
"""
import math
import random
from collections import Counter
from typing import Dict, Optional, Sequence

ALGORITHM_VERSION = 'viirs-compare-v1'

# 冲突事件筛选口径：与空间分析层一致的 CAMEO 冲突码前缀
CONFLICT_ROOTS = ('14', '15', '16', '17', '18')


def month_of(value) -> Optional[str]:
    """把事件日期归一成 'YYYY-MM'；拿不到就返回 None（不猜）。

    事件库里是紧凑格式 20250924（GDELT 原样），不是 ISO 串，两种都得接。
    """
    text = str(value or '').strip()
    if len(text) >= 7 and text[:4].isdigit() and text[4] == '-':
        return text[:7]
    if len(text) >= 6 and text[:6].isdigit():
        return text[:4] + '-' + text[4:6]
    return None


def _event_date(ev: Dict) -> Optional[str]:
    for key in ('date', 'event_date', 'lastseen_date'):
        month = month_of(ev.get(key))
        if month:
            return month
    return None


def is_conflict(event: Dict) -> bool:
    """按 CAMEO 事件码判断是否冲突类事件；缺码的事件不计入（不靠文本猜）。"""
    code = str(event.get('root_code') or event.get('event_root_code')
               or event.get('eventCode') or '').strip()
    return code[:2] in CONFLICT_ROOTS


def event_month_counts(events: Sequence[Dict]) -> Counter:
    counts = Counter()
    for ev in events:
        if not isinstance(ev, dict) or not is_conflict(ev):
            continue
        month = _event_date(ev)
        if month:
            counts[month] += 1
    return counts


def covered_months(events: Sequence[Dict]) -> set:
    """事件库真正有入库记录的月份集合。

    不能用「最早~最晚」区间：实测事件库在 2025-11 与 2026-07 之间断了 7 个月（旧数据被
    180 天保留策略修剪），按区间判定会把这段写成“0 起冲突”，凭空造出假低谷。
    只有该月确实有任意入库记录时，冲突数为 0 才是真结论；否则一律当作未覆盖。
    """
    return {m for m in (_event_date(ev) for ev in events if isinstance(ev, dict)) if m}


def pearson(xs: Sequence[float], ys: Sequence[float]) -> Optional[float]:
    if len(xs) != len(ys) or len(xs) < 3:
        return None
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    sxy = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    sxx = sum((a - mx) ** 2 for a in xs)
    syy = sum((b - my) ** 2 for b in ys)
    if sxx <= 0 or syy <= 0:
        return None
    return sxy / math.sqrt(sxx * syy)


def permutation_p(xs: Sequence[float], ys: Sequence[float], n_iter: int = 2000,
                  seed: str = 'viirs-compare') -> Optional[float]:
    """双侧置换检验：打乱 y 的顺序重算 r，看 |r| 至少达到观测值的比例。

    样本量小（月度对齐常常只有十几对），不假设正态、不给解析 p 值。
    固定 seed 保证同一份数据每次给出同一个数，便于写进材料复现。
    """
    if len(xs) < 3:
        return None
    observed = abs(pearson(xs, ys))
    if observed is None:
        return None
    rng = random.Random(seed)
    y = list(ys)
    hits = 0
    for _ in range(n_iter):
        rng.shuffle(y)
        r = pearson(xs, y)
        if r is not None and abs(r) >= observed - 1e-12:
            hits += 1
    return (hits + 1) / (n_iter + 1)


def build_compare(viirs: Dict, events: Sequence[Dict], region: str = 'MMR',
                  max_months: int = 48) -> Dict:
    """把夜光序列与冲突事件计数按月份对齐。

    :param viirs: analyzer.viirs_indicators.get_series(region) 的返回
    :param events: 已按区域过滤好的事件列表（全国传全量）
    :param max_months: 最多展示最近多少个有夜光的月份（太长会让柱子挤成一团）
    """
    months_all = list(viirs.get('months') or [])
    radiance_all = list(viirs.get('mean_positive') or [])
    flags = viirs.get('flags') or {}

    counts = event_month_counts(events)
    covered = covered_months(events)

    rows = []
    for month, value in zip(months_all, radiance_all):
        in_cover = month in covered
        rows.append({
            'month': month,
            'radiance': value,                      # 夜光缺月保持 None，不插值
            'events': counts.get(month, 0) if in_cover else None,
            'event_covered': in_cover,
            'flags': list(flags.get(month) or []),
        })
    # 保留全部月份（夜光缺月照实留 None），否则横轴直接跳过缺口，
    # 看的人根本不知道那里少一个月——违反“缺测如实呈现”的约定。
    usable = rows[-max_months:]
    pairs = [(r['radiance'], r['events']) for r in usable
             if r['radiance'] is not None and r['events'] is not None]
    xs = [p[0] for p in pairs]
    ys = [p[1] for p in pairs]
    r_val = pearson(xs, ys)
    p_val = permutation_p(xs, ys) if r_val is not None else None

    return {
        'region': region,
        'months': [x['month'] for x in usable],
        'radiance': [x['radiance'] for x in usable],
        'events': [x['events'] for x in usable],
        'event_gaps': [x['month'] for x in usable if x['events'] is None],
        'radiance_gaps': [x['month'] for x in usable if x['radiance'] is None],
        'flagged_months': {x['month']: x['flags'] for x in usable if x['flags']},
        'correlation': {
            'pearson_r': None if r_val is None else round(r_val, 4),
            'permutation_p': None if p_val is None else round(p_val, 4),
            'n_pairs': len(pairs),
            'note': ('描述性统计，不代表因果；p 值来自 2000 次双侧置换检验（固定随机种子），'
                     '样本为夜光与事件均有观测的月份。'),
        },
        'value_label': viirs.get('value_label') or '正值有效像元平均辐亮度（nW/cm²/sr）',
        'note': viirs.get('note') or '实验口径，未进入正式评分',
        'algorithm_version': ALGORITHM_VERSION,
        'source_versions': {'viirs': viirs.get('algorithm_version'),
                            'conflict_filter': 'CAMEO 14-18'},
    }
