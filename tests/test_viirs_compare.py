# -*- coding: utf-8 -*-
"""夜光×冲突对照模块的契约测试。

最有价值的一条是「未覆盖月份不得写成 0」：事件库有断档，若按日期区间判定覆盖，
断档月会被算成"零冲突"，在图上凭空造出一个与夜光低谷对应的假象。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def viirs(months, values, flags=None):
    return {'status': 'ok', 'months': months, 'mean_positive': values,
            'flags': flags if flags is not None else {'2020-01': ['负值占比高']},
            'missing_months': {'2020-06': '缺月'},
            'value_label': 'nW/cm²/sr', 'note': '实验口径',
            'algorithm_version': 'viirs-experimental-v1'}


def test_month_of_accepts_compact_and_iso_dates():
    from analyzer.viirs_compare import month_of

    assert month_of('20250924') == '2025-09'      # GDELT 原样紧凑格式
    assert month_of('2025-09-24') == '2025-09'
    assert month_of('2025-09') == '2025-09'
    assert month_of('') is None
    assert month_of('not-a-date') is None


def test_conflict_filter_uses_root_code_field():
    """事件库里的字段名是 root_code，写错会让冲突计数恒为 0 而毫无声响"""
    from analyzer.viirs_compare import is_conflict

    assert is_conflict({'root_code': '14'})
    assert is_conflict({'root_code': '18'})
    assert not is_conflict({'root_code': '04'})   # 口头声明类
    assert not is_conflict({})


def test_covered_months_follows_actual_records_not_range():
    from analyzer.viirs_compare import covered_months

    events = [{'date': '20250901'}, {'date': '20251105'}, {'date': '20260701'}]
    covered = covered_months(events)
    assert covered == {'2025-09', '2025-11', '2026-07'}
    assert '2026-01' not in covered, '断档月不得被当成有覆盖'


def test_build_compare_never_zero_fills_uncovered_months():
    from analyzer.viirs_compare import build_compare

    months = ['2025-09', '2025-10', '2026-01', '2026-07']
    v = viirs(months, [0.4, 0.35, 0.5, 0.45])
    events = [{'date': '20250915', 'root_code': '14'},
              {'date': '20250928', 'root_code': '18'},
              {'date': '20251001', 'root_code': '18'},
              {'date': '20260720', 'root_code': '14'}]
    out = build_compare(v, events)
    assert out['events'] == [2, 1, None, 1], out['events']
    assert out['event_gaps'] == ['2026-01']
    assert out['correlation']['n_pairs'] == 3


def test_radiance_gap_stays_visible_on_axis():
    """夜光缺月必须保留在轴上并计入 gaps，不能直接从序列里删掉

    删掉的话横轴会跳过缺口，看图的人无法得知那里少一个月观测。
    """
    from analyzer.viirs_compare import build_compare

    v = viirs(['2025-09', '2025-10', '2025-11'], [0.4, None, 0.36],
              flags={'2025-09': ['有效像元负值占比高']})
    out = build_compare(v, [{'date': '20250910', 'root_code': '14'}])
    assert out['months'] == ['2025-09', '2025-10', '2025-11']
    assert out['radiance'] == [0.4, None, 0.36]
    assert out['radiance_gaps'] == ['2025-10']
    assert out['flagged_months'] == {'2025-09': ['有效像元负值占比高']}
    # 相关性只用两边都有值的月份
    assert out['correlation']['n_pairs'] == 1


def test_build_compare_counts_only_conflict_events():
    from analyzer.viirs_compare import build_compare

    v = viirs(['2025-09'], [0.4])
    events = [{'date': '20250910', 'root_code': '14'},
              {'date': '20250911', 'root_code': '04'},
              {'date': '20250912', 'root_code': '18'}]
    assert build_compare(v, events)['events'] == [2]


def test_pearson_matches_known_relationship():
    from analyzer.viirs_compare import pearson

    assert abs(pearson([1, 2, 3], [2, 4, 6]) - 1.0) < 1e-9
    assert abs(pearson([1, 2, 3], [6, 4, 2]) + 1.0) < 1e-9
    assert pearson([1, 2], [1, 2]) is None          # 样本太少不给数
    assert pearson([1, 1, 1], [1, 2, 3]) is None    # 零方差不可比


def test_permutation_p_is_deterministic_and_bounded():
    from analyzer.viirs_compare import permutation_p

    xs = [1, 2, 3, 4, 5, 6]
    ys = [6, 5, 4, 3, 2, 1]
    first = permutation_p(xs, ys)
    assert first == permutation_p(xs, ys), '固定种子必须可复现'
    assert 0 < first <= 1


def test_permutation_p_flags_uninformative_noise():
    """5 个点的相关性不该给出显著结论——这正是当前真实数据的处境"""
    from analyzer.viirs_compare import permutation_p

    p = permutation_p([0.4, 0.5, 0.45, 0.52, 0.48], [3, 1, 2, 0, 4])
    assert p is not None and p > 0.05


def test_archive_conflict_set_excludes_consequences_and_nonviolence():
    """人道危机是后果不是行为，外交/经济不算冲突——判错会把相关系数带偏"""
    from analyzer.viirs_compare import ARCHIVE_CONFLICT_TYPES, ARCHIVE_EXCLUDED_TYPES

    assert set(ARCHIVE_CONFLICT_TYPES) == {'军事冲突', '军事', '武装', '政变', '暴力镇压', '抗议'}
    assert '人道危机' in ARCHIVE_EXCLUDED_TYPES and '人道危机' not in ARCHIVE_CONFLICT_TYPES
    assert not (set(ARCHIVE_CONFLICT_TYPES) & set(ARCHIVE_EXCLUDED_TYPES))


def test_archive_month_totals_returns_both_conflicts_and_volume():
    from analyzer.viirs_compare import archive_month_totals

    conflicts, totals = archive_month_totals([
        {'date': '2024-01-05', 'event_type': '军事冲突'},
        {'date': '2024-01-20', 'event_type': '军事冲突'},
        {'date': '2024-01-25', 'event_type': '外交'},
        {'date': '2024-03-01', 'event_type': '抗议'},
        {'date': '2024-03-09', 'event_type': '人道危机'},
        {'date': 'bad-date', 'event_type': '军事冲突'},
        'not-a-dict',
    ])
    assert conflicts['2024-01'] == 2 and totals['2024-01'] == 3
    assert conflicts['2024-03'] == 1 and totals['2024-03'] == 2
    assert '2024-02' not in totals, '没收录的月份不得凭空出现'
    assert '2024-12' not in totals


def test_archive_compare_treats_thin_months_as_gaps_not_zero():
    """本月档案只有 1 条时，“0 起冲突”分不清是真没打还是没收录，必须画成断点"""
    from analyzer.viirs_compare import build_archive_compare

    v = viirs(['2024-01', '2024-02', '2024-03', '2024-04'], [0.5, 0.45, 0.4, 0.55], flags={})
    events = [{'date': '2024-01-05', 'event_type': '军事冲突'},
              {'date': '2024-01-20', 'event_type': '军事冲突'},
              {'date': '2024-01-25', 'event_type': '外交'},
              {'date': '2024-02-10', 'event_type': '外交'},
              {'date': '2024-03-01', 'event_type': '抗议'},
              {'date': '2024-03-09', 'event_type': '人道危机'},
              {'date': '2024-03-20', 'event_type': '经济'}]
    out = build_archive_compare(v, events, max_months=12, min_total=2)
    assert out['basis'] == 'archive'
    assert out['events'] == [2, None, 1, None], out['events']
    assert out['archive_totals'] == [3, None, 3, None]
    assert out['archive_share'] == [round(2 / 3, 4), None, 0.3333, None]
    assert out['event_gaps'] == ['2024-02', '2024-04']
    assert len(out['caveats']) >= 3, '档案口径必须自带限制声明'
    # 只有两对样本时不给相关系数，不拿 2 点算 r 写进材料
    assert out['correlation']['n_pairs'] == 2 and out['correlation']['pearson_r'] is None


def test_archive_compare_share_version_is_reported_side_by_side():
    """计数与占比两个版本必须同时给出：占比才能部分剥离档案收录强度的影响"""
    from analyzer.viirs_compare import build_archive_compare

    months = ['2024-%02d' % m for m in range(1, 8)]
    events = []
    for i, m in enumerate(months):
        events.append({'date': m + '-03', 'event_type': '军事冲突'})
        events.append({'date': m + '-04', 'event_type': '外交'})
        events.append({'date': m + '-05', 'event_type': '外交'})
    out = build_archive_compare(viirs(months, [0.5, 0.48, 0.5, 0.52, 0.47, 0.49, 0.5], flags={}),
                                events, max_months=12, min_total=2)
    assert out['correlation']['n_pairs'] == 7
    assert out['correlation_share']['n_pairs'] == 7
    assert out['correlation']['note'] != out['correlation_share']['note']
    assert '收录' in out['correlation']['note']


def test_archive_compare_splits_at_satellite_switch():
    """序列跨过 J01→J02 切换月时必须分段给结果，不能拿一个 r 盖两个传感器。"""
    from analyzer.viirs_compare import build_archive_compare

    months = (['2024-09', '2024-10', '2024-11'] + ['2025-%02d' % m for m in range(1, 11)]
              + ['2025-11', '2025-12', '2026-01', '2026-02', '2026-03'])
    events = []
    for m in months:
        events.append({'date': m + '-03', 'event_type': '军事冲突'})
        events.append({'date': m + '-04', 'event_type': '外交'})
    out = build_archive_compare(viirs(months, [0.5] * len(months), flags={}), events, min_total=2)

    segs = {s['label']: s for s in out['segments']}
    assert len(out['segments']) == 2
    pre, post = segs['切换前（J01）'], segs['切换后（J02）']
    assert pre['span'] == ['2024-09', '2025-10'] and pre['n_pairs'] == 13
    assert post['span'] == ['2025-11', '2026-03'] and post['n_pairs'] == 5
    assert pre['n_pairs'] + post['n_pairs'] == out['correlation']['n_pairs']
    # 分段后样本不够的那一段必须标成不可解读，而不是照样报个 r 给人看
    assert pre['sufficient'] is True and post['sufficient'] is False
    assert any('J01→J02' in c for c in out['caveats'])


def test_compare_endpoint_supports_archive_basis_and_flags_region():
    import app

    client = app.app.test_client()
    body = client.get('/api/viirs/compare?region=MMR&months=72&basis=archive').get_json()
    if not body.get('success'):
        return                                   # 夜光数据未就绪的环境不强行断言
    d = body['data']
    assert d['basis'] == 'archive'
    assert 'correlation_share' in d and 'archive_totals' in d and 'caveats' in d
    assert len(d['months']) == len(d['events']) == len(d['radiance'])
    assert 'region_note' not in d
    # 档案没有省级口径，选了省也要说清楚而不是默默算全国
    other = client.get('/api/viirs/compare?region=MMR.1_1&months=72&basis=archive').get_json()
    if other.get('success'):
        assert 'region_note' in other['data'], '省级请求必须显式告知只按全国统计'
        # 事件侧是全国计数，夜光侧也必须退回全国序列，否则配出来的是两个不同空间尺度
        assert other['data']['radiance'] == d['radiance'], '档案口径不得拿省级夜光配全国事件'
    # 默认口径不变，老前端不传 basis 仍走事件库
    default = client.get('/api/viirs/compare?region=MMR').get_json()
    assert default['data']['basis'] == 'gdelt'


def test_remote_sensing_exposes_basis_selector():
    """口径切换得在页面上可选，否则长窗口配对白做"""
    html = (ROOT / 'templates' / 'remote_sensing.html').read_text(encoding='utf-8')
    assert 'id="rs-compare-basis"' in html
    assert "value=\"archive\"" in html
    assert "basisSel.addEventListener('change'" in html
    assert 'archive' in html


def test_compare_endpoint_contract():
    import app

    resp = app.app.test_client().get('/api/viirs/compare?region=MMR&months=24')
    body = resp.get_json()
    if not body.get('success'):
        return                                   # 夜光数据未就绪的环境不强行断言
    d = body['data']
    for key in ('months', 'radiance', 'events', 'event_gaps', 'flagged_months',
                'correlation', 'algorithm_version', 'note'):
        assert key in d, key
    assert len(d['months']) == len(d['radiance']) == len(d['events'])
    assert '不代表因果' in d['correlation']['note']


def test_compare_endpoint_rejects_bad_region():
    import app

    resp = app.app.test_client().get('/api/viirs/compare?region=../etc')
    assert resp.status_code == 400


def test_remote_sensing_charts_are_responsive():
    """红线：ECharts 必须挂 resize 监听，否则窄视口撑出横向滚动"""
    html = (ROOT / 'templates' / 'remote_sensing.html').read_text(encoding='utf-8')
    assert "id=\"rs-compare-chart\"" in html
    assert 'loadCompareChart' in html
    assert "addEventListener('resize'" in html
    assert 'rsSeriesChart.resize()' in html
    assert 'rsCompareChart.resize()' in html
    # 断点而非补零：图上必须用 null 连接断开
    assert 'connectNulls: false' in html
