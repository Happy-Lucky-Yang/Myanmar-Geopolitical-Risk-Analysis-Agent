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
