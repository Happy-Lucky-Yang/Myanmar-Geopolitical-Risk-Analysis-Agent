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


def _correlation_block(xs, ys, extra_note=''):
    """对已配对的 (夜光, 事件侧) 求 Pearson r 与置换检验 p 值；样本不足时返回 None。"""
    r_val = pearson(xs, ys)
    p_val = permutation_p(xs, ys) if r_val is not None else None
    return {
        'pearson_r': None if r_val is None else round(r_val, 4),
        'permutation_p': None if p_val is None else round(p_val, 4),
        'n_pairs': len(xs),
        'note': ('描述性统计，不代表因果；p 值来自 2000 次双侧置换检验（固定随机种子），'
                 '样本为夜光与事件均有观测的月份。' + extra_note),
    }


# ---------------------------------------------------------------------------
# 第二条口径：人工标注历史事件档案（2020-2025，482 条）
# ---------------------------------------------------------------------------

ARCHIVE_VERSION = 'viirs-compare-archive-v1'

# 档案用的是中文事件类目、没有 CAMEO 码，哪些算“冲突类”必须写死在这里而不是靠文本猜。
# 右侧注释是与之最接近的 CAMEO 根码，便于与实时口径互相解释（不是等价映射）。
ARCHIVE_CONFLICT_TYPES = {
    '军事冲突': '18',
    '军事': '18',
    '武装': '18',
    '政变': '17',
    '暴力镇压': '17',
    '抗议': '14',
}
# 人道危机不计入：它是冲突的后果而非冲突行为本身，计入会把“报道角度”当成“事件强度”。
ARCHIVE_EXCLUDED_TYPES = ('外交', '政治', '经济', '经济制裁', '公共卫生', '选举',
                          '自然灾害', '人道危机')

# Suomi NPP J01 → NOAA-20 J02 的交付切换月。跨卫星可比性未经上游认证
# （analyzer.viirs_indicators.ANOMALY_FLAGS['202511']），所以跨这个点的配对检验
# 必须同时给出分段结果，不能拿一个 r 覆盖两个传感器。
SATELLITE_SWITCH_MONTH = '2025-11'


def archive_month_totals(events):
    """返回（冲突类月度计数, 档案月度收录总量）。

    总量是必需的：档案是精选汇编不是全量普查，某月只有 1 条外交新闻时，
    “0 起冲突”很可能只是“没收录”，不能当成真实低谷。
    """
    conflicts, totals = Counter(), Counter()
    for ev in events:
        if not isinstance(ev, dict):
            continue
        month = month_of(ev.get('date') or ev.get('event_date'))
        if not month:
            continue
        totals[month] += 1
        if str(ev.get('event_type') or '').strip() in ARCHIVE_CONFLICT_TYPES:
            conflicts[month] += 1
    return conflicts, totals


def build_archive_compare(viirs: Dict, events: Sequence[Dict], region: str = 'MMR',
                          max_months: int = 72, min_total: int = 2) -> Dict:
    """把夜光月度序列与「人工标注历史事件档案」的冲突计数按月份对齐。

    与 build_compare 的区别只在事件侧口径，输出字段保持兼容，前端可以直接切换。
    档案覆盖 2020-01~2025-12，能凑出几十对月度样本，补上实时事件库被 180 天
    保留策略剪断的历史窗口；代价是它受收录强度影响，因此同时给出“占比”版本。

    :param min_total: 该月档案收录不足此数时判为未覆盖（区分不出“真没冲突”与“没收录”）
    """
    conflicts, totals = archive_month_totals(events)
    covered = {m for m, n in totals.items() if n >= min_total}

    rows = []
    for month, value in zip(list(viirs.get('months') or []),
                            list(viirs.get('mean_positive') or [])):
        in_cover = month in covered
        total = totals.get(month, 0)
        rows.append({'month': month, 'radiance': value, 'total': total if in_cover else None,
                     'conflicts': conflicts.get(month, 0) if in_cover else None,
                     'share': (round(conflicts[month] / total, 4) if total else None) if in_cover else None,
                     'flags': list((viirs.get('flags') or {}).get(month) or [])})

    usable = rows[-max_months:]
    count_pairs = [(r['radiance'], r['conflicts']) for r in usable
                   if r['radiance'] is not None and r['conflicts'] is not None]
    share_pairs = [(r['radiance'], r['share']) for r in usable
                   if r['radiance'] is not None and r['share'] is not None]

    # 跨卫星分段：切换前后各算一次，避免用一个 r 同时覆盖 J01 与 J02 两段。
    segments = []
    for label, keep in (('切换前（J01）', lambda m: m < SATELLITE_SWITCH_MONTH),
                        ('切换后（J02）', lambda m: m >= SATELLITE_SWITCH_MONTH)):
        covered = [r for r in usable if keep(r['month'])]
        seg = [(r['radiance'], r['conflicts']) for r in covered
               if r['radiance'] is not None and r['conflicts'] is not None]
        block = _correlation_block([x[0] for x in seg], [x[1] for x in seg])
        block.update(label=label,
                     span=[covered[0]['month'], covered[-1]['month']] if covered else None,
                     # 不足 12 对就不算“可解读”，与多源印证的完整月门槛保持同一口径
                     sufficient=bool(len(seg) >= 12))
        segments.append(block)

    return {
        'region': region,
        'basis': 'archive',
        'months': [r['month'] for r in usable],
        'radiance': [r['radiance'] for r in usable],
        'events': [r['conflicts'] for r in usable],
        'archive_totals': [r['total'] for r in usable],
        'archive_share': [r['share'] for r in usable],
        'event_gaps': [r['month'] for r in usable if r['conflicts'] is None],
        'radiance_gaps': [r['month'] for r in usable if r['radiance'] is None],
        'flagged_months': {r['month']: r['flags'] for r in usable if r['flags']},
        'correlation': _correlation_block(
            [p[0] for p in count_pairs], [p[1] for p in count_pairs],
            extra_note='事件侧为人工标注档案的冲突类条数，受收录强度影响。'),
        'correlation_share': _correlation_block(
            [p[0] for p in share_pairs], [p[1] for p in share_pairs],
            extra_note='占比版本用“冲突条数/该月档案收录总量”，在一定程度上剥离收录强度的影响。'),
        'segments': segments,
        'value_label': viirs.get('value_label') or '正值有效像元平均辐亮度（nW/cm²/sr）',
        'note': viirs.get('note') or '实验口径，未进入正式评分',
        'algorithm_version': ARCHIVE_VERSION,
        'source_versions': {'viirs': viirs.get('algorithm_version'),
                            'conflict_filter': '档案中文类目 ' + '/'.join(sorted(ARCHIVE_CONFLICT_TYPES))},
        'caveats': [
            '档案为精选汇编而非全量普查，月度计数同时反映现实与收录强度，只能做方向性对照',
            f'该月档案收录不足 {min_total} 条时判为未覆盖，不写 0',
            '档案只到国家级口径：实测 482 条里仅 64 条 location 能直接对上省邦名，'
            '268 条写“全国”，其余多为境外地点（2026-12-17 核对），故不按省过滤',
            '人道危机不计入冲突类（它是后果不是行为）',
            '序列跨过 %s 的 J01→J02 卫星切换，切换后可比性未经上游认证，'
            '已按 `segments` 分段给出，不拿一个 r 覆盖两段' % SATELLITE_SWITCH_MONTH,
        ],
    }


def build_compare(viirs: Dict, events: Sequence[Dict], region: str = 'MMR',
                  max_months: int = 48) -> Dict:
    """把夜光序列与冲突事件计数按月份对齐（实时事件库口径，CAMEO 14-18）。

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

    return {
        'region': region,
        'months': [x['month'] for x in usable],
        'radiance': [x['radiance'] for x in usable],
        'events': [x['events'] for x in usable],
        'event_gaps': [x['month'] for x in usable if x['events'] is None],
        'radiance_gaps': [x['month'] for x in usable if x['radiance'] is None],
        'flagged_months': {x['month']: x['flags'] for x in usable if x['flags']},
        'correlation': _correlation_block(xs, ys),
        'value_label': viirs.get('value_label') or '正值有效像元平均辐亮度（nW/cm²/sr）',
        'note': viirs.get('note') or '实验口径，未进入正式评分',
        'algorithm_version': ALGORITHM_VERSION,
        'basis': 'gdelt',
        'source_versions': {'viirs': viirs.get('algorithm_version'),
                            'conflict_filter': 'CAMEO 14-18'},
    }
