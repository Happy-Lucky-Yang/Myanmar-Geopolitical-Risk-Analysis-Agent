# -*- coding: utf-8 -*-
"""指标区分效度工具的契约测试。

用合成日序列断言判定逻辑（该报警示时要报、不该报时不报），
不把真实数据的结论写死成断言——真实值会变，变了我希望脚本重新告诉我。
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _write_daily(path, rows):
    with path.open('w', encoding='utf-8') as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + '\n')


def _row(day, conflict, sentiment, recorded_at='2026-12-01T00:00:00'):
    return {'date': day, 'region': 'MMR', 'recorded_at': recorded_at,
            'details': {'indicator_scores': {
                'conflict_frequency': {'value': conflict},
                'sentiment_avg': {'value': sentiment},
                'nightlight_change': {'value': None}}}}


def test_same_day_snapshots_take_the_latest_recorded_at():
    """daily_risk 是 append-only，同一天多行必须取最新，否则相关系数混入旧观测。"""
    from scripts.indicator_discriminant import series_from_daily

    p = Path(str(ROOT / 'logs')) / '_disc_fixture.jsonl'
    _write_daily(p, [_row('2026-01-01', 0.1, 0.5, '2026-12-01T00:00:00'),
                     _row('2026-01-01', 0.9, 0.2, '2026-12-02T00:00:00')])
    try:
        series = series_from_daily(p)
        assert series['conflict_frequency']['2026-01-01'] == 0.9
        assert len(series['conflict_frequency']) == 1
        # 缺测项不进序列，不能被当成 0
        assert 'nightlight_change' not in series
    finally:
        p.unlink(missing_ok=True)


def test_high_overlap_warning_fires_only_above_threshold(tmp_path):
    from scripts.indicator_discriminant import main

    dup = tmp_path / 'dup.jsonl'
    _write_daily(dup, [_row('2026-%02d-%02d' % (d // 28 + 1, d % 28 + 1), d / 100.0, d / 100.0)
                       for d in range(60)])
    out = tmp_path / 'r.json'
    argv = sys.argv
    sys.argv = ['x', '--daily', str(dup), '--min-n', '30', '--out', str(out)]
    try:
        assert main() == 0
    finally:
        sys.argv = argv
    doc = json.loads(out.read_text(encoding='utf-8'))
    pair = doc['pairs'][0]
    assert pair['pearson'] > 0.99 and pair['high_overlap_warning'] is True
    assert doc['warnings'] and doc['no_daily_values_at_all'] == [
        'event_severity', 'nightlight_change', 'refugee_change']


def test_independent_series_produce_no_warning(tmp_path):
    from scripts.indicator_discriminant import main

    ind = tmp_path / 'ind.jsonl'
    _write_daily(ind, [_row('2026-%02d-%02d' % (d // 28 + 1, d % 28 + 1),
                            (d % 7) / 10.0, ((d * 5) % 11) / 20.0) for d in range(70)])
    out = tmp_path / 'r.json'
    argv = sys.argv
    sys.argv = ['x', '--daily', str(ind), '--min-n', '30', '--out', str(out)]
    try:
        assert main() == 0
    finally:
        sys.argv = argv
    doc = json.loads(out.read_text(encoding='utf-8'))
    assert doc['warnings'] == []
    assert abs(doc['pairs'][0]['pearson']) < 0.80


def test_pearson_and_ranks_match_hand_computed():
    from scripts.indicator_discriminant import pearson, ranks

    assert abs(pearson([1, 2, 3], [2, 4, 6]) - 1.0) < 1e-9
    assert abs(pearson([1, 2, 3], [6, 4, 2]) + 1.0) < 1e-9
    assert pearson([1, 1, 1], [1, 2, 3]) is None          # 零方差不可比
    assert pearson([1, 2], [1, 2]) is None                # 样本太少
    assert ranks([10, 20, 20, 40]) == [1.0, 2.5, 2.5, 4.0]  # 并列取平均秩
