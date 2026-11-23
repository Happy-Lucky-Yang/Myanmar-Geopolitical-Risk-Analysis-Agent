"""格网空间自相关测试：合成结构验证 + esda/手写交叉 + 格网裁剪 + 聚合 + 降级。"""
import numpy as np
import pytest

from analyzer.grid_spatial import (
    grid_weights, geary_c_hand, moran_hand, _perm_stats, _esda_seeded,
    build_grid, aggregate_grid, grid_spatial_report, grid_geojson,
)

esda = pytest.importorskip('esda')


def _synth_cells(rows=10, cols=10):
    return [{'id': f'r{r}_c{c}', 'row': r, 'col': c} for r in range(rows) for c in range(cols)]


def _hh_ll_values(cells):
    return np.array([10.0 if c['col'] < 5 else 0.0 for c in cells])


def test_grid_weights_queen_neighbors():
    cells = _synth_cells(3, 3)
    w, W, isolated = grid_weights(cells)
    assert isolated == 0
    # 中心胞 8 邻居，角胞 3 邻居
    assert len(w.neighbors[4]) == 8
    assert len(w.neighbors[0]) == 3
    # 行标准化：每行和为 1
    assert np.allclose(W.sum(axis=1), 1.0)


def test_moran_geary_esda_vs_hand_cross_validation():
    cells = _synth_cells()
    values = _hh_ll_values(cells)
    w, W, _ = grid_weights(cells)
    mi = _esda_seeded(42, esda.Moran, values, w, permutations=999)
    gc = _esda_seeded(42, esda.Geary, values, w, permutations=999)
    m_obs, _, _ = _perm_stats(moran_hand, values, W, 999, 42, -1 / 99)
    g_obs, _, _ = _perm_stats(geary_c_hand, values, W, 999, 42, 1.0)
    assert abs(mi.I - m_obs) < 1e-9
    assert abs(gc.C - g_obs) < 1e-9
    # HH/LL 结构 → 强正相关：Moran 接近 1，Geary 接近 0
    assert mi.I > 0.5
    assert gc.C < 0.5


def test_geary_random_near_one():
    cells = _synth_cells(12, 12)
    rng = np.random.default_rng(7)
    values = rng.normal(size=len(cells))
    _, W, _ = grid_weights(cells)
    c = geary_c_hand(values, W)
    assert 0.7 < c < 1.3  # 随机分布 C≈1


def test_z_and_p_significant_on_structure():
    cells = _synth_cells()
    values = _hh_ll_values(cells)
    w, W, _ = grid_weights(cells)
    mi = _esda_seeded(42, esda.Moran, values, w, permutations=999)
    gc = _esda_seeded(42, esda.Geary, values, w, permutations=999)
    assert abs(mi.z_sim) > 1.96 and mi.p_sim < 0.05
    assert abs(gc.z_sim) > 1.96 and gc.p_sim < 0.05
    # LISA 象限：左半 HH(1)、右半 LL(3)
    ml = esda.Moran_Local(values, w, permutations=999, seed=42)
    assert set(np.unique(ml.q)) == {1, 3}


def test_build_grid_count_and_geometry():
    cells, origin, cell_m = build_grid(50)
    assert len(cells) > 40  # 老师门槛
    assert cell_m == 50000.0
    ids = [c['id'] for c in cells]
    assert len(ids) == len(set(ids))
    for c in cells:
        assert c['area_km2'] > 0
        assert 9.0 < c['centroid_lat'] < 29.0
        assert 91.0 < c['centroid_lon'] < 102.0


def _ev(eid, lat, lon, root='19', date='2026-11-01'):
    return {'event_id': eid, 'source': 'gdelt', 'run_kind': 'existing',
            'date': date, 'lat': lat, 'lon': lon, 'root_code': root}


def test_aggregate_grid_synthetic_events():
    # 仰光（16.82, 96.15）两条冲突事件；境外一条不计入
    events = [_ev('A', 16.82, 96.15), _ev('B', 16.83, 96.16), _ev('C', 13.0, 105.0)]
    cells, values, meta = aggregate_grid(events, days=30, end_date='2026-11-15')
    assert meta['event_count'] == 2
    assert meta['unlocated'] >= 1
    hit = [i for i, c in enumerate(cells) if c['event_count'] == 2]
    assert len(hit) == 1
    assert values[hit[0]] > 0
    assert meta['zero_cells'] == len(cells) - 1


def test_report_insufficient_on_empty():
    rep = grid_spatial_report([], days=30, end_date='2026-11-15')
    assert rep['status'] == 'insufficient'
    assert '零方差' in rep['reason']


def test_grid_geojson_features():
    cells, _, _ = build_grid(50)
    units = [{'id': cells[0]['id'], 'cluster': 'HH', 'significant': True,
              'color': 'HH', 'p_value': 0.01}]
    gj = grid_geojson(cells[:3], units)
    assert gj['type'] == 'FeatureCollection'
    assert len(gj['features']) == 3
    assert gj['features'][0]['properties']['cluster'] == 'HH'
    assert gj['features'][1]['properties']['color'] == 'gray'
