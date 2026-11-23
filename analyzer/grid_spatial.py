"""格网空间自相关（老师意见：行政单元样本太少，格网化使样本达 40+）。

口径：
- 50km × 50km LAEA 等面积格网（投影与 KDE 一致），GADM L0 国界裁剪；
- 格胞值 = 胞内已定位事件 CAMEO 规则烈度 ×100 之和（0 = 无报道事件，报道密度语义）；
- 全局：Moran's I + Geary's C，报告观测值、期望值、Z 值（标准化消除规模效应）、置换 p；
- 局部：LISA（HH/HL/LH/LL）+ 逐胞伪 p；
- 权重：规则格网 queen 八邻接，行标准化；
- 计算：PySAL esda 权威实现，与手写 numpy 公式交叉验证（合成数据断言一致）；
- 样本门槛：n<8 insufficient；8≤n<40 标注检验功效不足（老师建议 40+）；n≥40 充分。

职责边界：只读描述性空间关联，不回灌综合指数；热区反映报道关注度，不代表实际冲突密度或因果。
"""
import math
from functools import lru_cache

import numpy as np
from shapely.geometry import box as shapely_box
from shapely.ops import transform as shapely_transform, unary_union

from utils.data_contract import finite_number
from analyzer.spatial_analysis import unique_events, _moran_statistic

# 与 analyzer/event_density.py KDE 完全一致的等面积投影
PROJECTION = '+proj=laea +lat_0=19 +lon_0=96 +datum=WGS84 +units=m +no_defs'
MIN_AREA_RATIO = 0.25      # 格胞与国界交集面积占格胞面积下限，过滤边界碎片
POWER_THRESHOLD = 40       # 老师建议的样本量门槛
MIN_SAMPLES = 8


def _transformer():
    from pyproj import Transformer
    return Transformer.from_crs('EPSG:4326', PROJECTION, always_xy=True)


def _country_laea():
    from shapely.geometry import shape
    from data.admin_boundaries import load_boundaries
    country = unary_union([shape(f['geometry']) for f in load_boundaries(0)['features']])
    tf = _transformer()
    return shapely_transform(tf.transform, country)


@lru_cache(maxsize=2)
def build_grid(cell_km=50):
    """生成国界裁剪后的等面积格网（缓存）。返回 (cells, origin, cell_m)。

    cells 按 (row, col) 排序，每项含 id/row/col/geometry(4326)/centroid/area_km2。
    """
    cell_m = float(cell_km) * 1000.0
    country = _country_laea()
    minx, miny, maxx, maxy = country.bounds
    x0 = math.floor(minx / cell_m) * cell_m
    y0 = math.floor(miny / cell_m) * cell_m
    ncols = int(math.ceil((maxx - x0) / cell_m))
    nrows = int(math.ceil((maxy - y0) / cell_m))
    tf = _transformer()
    inv = tf.transform  # always_xy：(lon,lat)->(x,y)；逆变换用 direction
    from pyproj import Transformer
    back = Transformer.from_crs(PROJECTION, 'EPSG:4326', always_xy=True)
    cells = []
    for r in range(nrows):
        for c in range(ncols):
            cx0, cy0 = x0 + c * cell_m, y0 + r * cell_m
            cell = shapely_box(cx0, cy0, cx0 + cell_m, cy0 + cell_m)
            inter = cell.intersection(country)
            if inter.is_empty or inter.area / (cell_m * cell_m) < MIN_AREA_RATIO:
                continue
            geom4326 = shapely_transform(back.transform, inter)
            cent = inter.representative_point()
            lon, lat = back.transform(cent.x, cent.y)
            cells.append({'id': f'r{r:02d}_c{c:02d}', 'row': r, 'col': c,
                          'geometry': geom4326, 'centroid_lat': float(lat), 'centroid_lon': float(lon),
                          'area_km2': round(inter.area / 1e6, 2)})
    return cells, (x0, y0), cell_m


def aggregate_grid(events, days=30, end_date=None, source=None, cell_km=50):
    """事件按格胞聚合烈度和。返回 (cells, values, meta)。无事件胞值为 0（非缺测）。"""
    from data.gdelt_files import event_severity_weight
    cells, (x0, y0), cell_m = build_grid(cell_km)
    index = {(c['row'], c['col']): i for i, c in enumerate(cells)}
    values = np.zeros(len(cells), dtype=float)
    counts = np.zeros(len(cells), dtype=int)
    scored = np.zeros(len(cells), dtype=int)
    selected = unique_events(events, days, end_date, source)
    tf = _transformer()
    unlocated = 0
    valid_roots = {f'{i:02}' for i in range(1, 21)}
    for e in selected:
        lat, lon = e.get('lat'), e.get('lon')
        if not (finite_number(lat) and finite_number(lon) and -90 <= lat <= 90 and -180 <= lon <= 180):
            unlocated += 1
            continue
        x, y = tf.transform(lon, lat)
        key = (int(math.floor((y - y0) / cell_m)), int(math.floor((x - x0) / cell_m)))
        i = index.get(key)
        if i is None:
            unlocated += 1
            continue
        counts[i] += 1
        if str(e.get('root_code', '')) in valid_roots:
            w = event_severity_weight(e)
            if finite_number(w):
                values[i] += w * 100.0
                scored[i] += 1
    for i, c in enumerate(cells):
        c['value'] = round(float(values[i]), 4)
        c['event_count'] = int(counts[i])
        c['scored_count'] = int(scored[i])
    meta = {'cell_km': cell_km, 'n_cells': len(cells),
            'zero_cells': int((counts == 0).sum()), 'event_count': int(counts.sum()),
            'unlocated': unlocated, 'projection': PROJECTION,
            'value_label': '胞内已定位事件CAMEO规则烈度×100之和',
            'algorithm_version': 'grid-aggregate-v1', 'boundary_version': 'GADM-4.1'}
    return cells, values, meta


def grid_weights(cells):
    """规则格网 queen 八邻接权重。返回 (libpysal W 行标准化, numpy W 行标准化, 孤立胞数)。"""
    import libpysal
    pos = {(c['row'], c['col']): i for i, c in enumerate(cells)}
    n = len(cells)
    neighbors = {}
    raw = np.zeros((n, n))
    for i, c in enumerate(cells):
        nb = []
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                j = pos.get((c['row'] + dr, c['col'] + dc))
                if j is not None:
                    nb.append(j)
                    raw[i, j] = 1.0
        neighbors[i] = nb
    w = libpysal.weights.W(neighbors, silence_warnings=True)
    w.transform = 'r'
    row_sum = raw.sum(axis=1)
    W = np.divide(raw, row_sum[:, None], out=np.zeros_like(raw), where=row_sum[:, None] > 0)
    return w, W, int((row_sum == 0).sum())


def _perm_stats(stat_fn, values, W, permutations, seed, expected):
    """置换分布 → 伪 p（双侧绝对偏差）与 Z（标准化消除规模效应）。"""
    rng = np.random.default_rng(seed)
    sims = []
    for _ in range(permutations):
        s = stat_fn(rng.permutation(values), W)
        if s is not None:
            sims.append(s)
    sims = np.array(sims)
    obs = stat_fn(values, W)
    if obs is None or len(sims) == 0:
        return None, None, None
    p = float((1 + np.sum(np.abs(sims - expected) >= abs(obs - expected))) / (permutations + 1))
    sd = float(sims.std(ddof=0))
    z = float((obs - expected) / sd) if sd > 1e-12 else None
    return float(obs), p, z


def geary_c_hand(values, W):
    """手写 Geary's C = (n-1)/(2ΣW) · ΣΣ w_ij(x_i-x_j)² / Σ(x_i-x̄)²（行标准化权重）。"""
    n = len(values)
    s = float(W.sum())
    centered = values - values.mean()
    denom = float(centered @ centered)
    if s <= 1e-12 or denom <= 1e-12:
        return None
    diff2 = (values[:, None] - values[None, :]) ** 2
    num = float((W * diff2).sum())
    return float((n - 1) / (2 * s) * num / denom)


def moran_hand(values, W):
    centered = values - values.mean()
    return _moran_statistic(centered, W)


def _esda_seeded(seed, fn, *args, **kwargs):
    """esda 2.5.1 的 Moran/Geary 用全局 np.random；包装固定种子并保存/恢复随机状态。"""
    state = np.random.get_state()
    np.random.seed(seed)
    try:
        return fn(*args, **kwargs)
    finally:
        np.random.set_state(state)


def grid_spatial_report(events, days=30, end_date=None, source=None, cell_km=50,
                        permutations=999, seed=42, alpha=0.05):
    """格网空间自相关完整报告：全局 Moran/Geary（esda + 手写交叉验证）+ 局部 LISA。"""
    import esda
    cells, values, meta = aggregate_grid(events, days, end_date, source, cell_km)
    n = len(cells)
    base = {**meta, 'sample_count': n, 'permutations': permutations, 'seed': seed, 'alpha': alpha,
            'weights': 'queen_row_standardized', 'algorithm_version': 'grid-spatial-v1',
            'interpretation': '描述性空间关联，报道事件密度语义，不代表因果或实际冲突密度'}
    if n < MIN_SAMPLES:
        return {**base, 'status': 'insufficient', 'reason': f'有效格胞不足{MIN_SAMPLES}个'}
    if float(values.std()) <= 1e-12:
        return {**base, 'status': 'insufficient', 'reason': '格胞值零方差（无事件或全同值）'}
    w, W, isolated = grid_weights(cells)
    if W.sum() <= 1e-12:
        return {**base, 'status': 'insufficient', 'reason': '无邻接格胞'}

    # ---- 全局：esda 权威实现（固定种子，two_tailed 默认与手写双侧绝对偏差一致）----
    mi = _esda_seeded(seed, esda.Moran, values, w, permutations=permutations)
    gc = _esda_seeded(seed, esda.Geary, values, w, permutations=permutations)
    # ---- 手写交叉验证（同一行标准化 W、同种子置换）----
    m_obs, m_p, m_z = _perm_stats(moran_hand, values, W, permutations, seed, -1 / (n - 1))
    g_obs, g_p, g_z = _perm_stats(geary_c_hand, values, W, permutations, seed, 1.0)
    cross = {'moran_esda_vs_hand': abs(float(mi.I) - m_obs) if m_obs is not None else None,
             'geary_esda_vs_hand': abs(float(gc.C) - g_obs) if g_obs is not None else None}

    # ---- 局部 LISA（Moran_Local 原生支持 seed；geoda_quads=False：1=HH,2=LH,3=LL,4=HL）----
    ml = esda.Moran_Local(values, w, permutations=permutations, seed=seed)
    quad = {1: 'HH', 2: 'LH', 3: 'LL', 4: 'HL'}
    units = []
    for i, c in enumerate(cells):
        p_i = float(ml.p_sim[i])
        sig = bool(p_i < alpha)
        cls = quad.get(int(ml.q[i]), 'NA')
        units.append({'id': c['id'], 'lat': c['centroid_lat'], 'lon': c['centroid_lon'],
                      'value': c['value'], 'local_i': float(ml.Is[i]),
                      'cluster': cls, 'p_value': p_i, 'significant': sig,
                      'color': cls if sig else 'gray'})
    sig_count = sum(u['significant'] for u in units)
    clusters = {k: sum(1 for u in units if u['significant'] and u['cluster'] == k)
                for k in ('HH', 'HL', 'LH', 'LL')}

    power = ('样本充分（n≥40，满足老师建议门槛）' if n >= POWER_THRESHOLD
             else f'检验功效不足：n={n}<{POWER_THRESHOLD}，不显著不等于不存在聚集')
    return {**base, 'status': 'ok', 'isolated_cells': isolated, 'power_note': power,
            'global': {
                'moran': {'I': float(mi.I), 'expected_I': float(mi.EI),
                          'Z': float(mi.z_sim), 'p_value': float(mi.p_sim),
                          'hand_check': {'I': m_obs, 'Z': m_z, 'p_value': m_p}},
                'geary': {'C': float(gc.C), 'expected_C': float(gc.EC),
                          'Z': float(gc.z_sim), 'p_value': float(gc.p_sim),
                          'hand_check': {'C': g_obs, 'Z': g_z, 'p_value': g_p}},
            },
            'cross_validation': cross,
            'lisa': {'units': units, 'significant_count': sig_count, 'clusters': clusters},
            'note': "Moran's I∈[-1,1]，>0 正相关（高值扎堆）；Geary's C∈[0,2]，<1 正相关；"
                    '两者互补，C 对局部差异更敏感。Z 为标准化统计量，p 为 999 次置换伪 p。'}


def grid_geojson(cells, units=None):
    """格网 GeoJSON（4326），供前端 LISA 聚类图渲染。"""
    import json
    by_id = {u['id']: u for u in units} if units else {}
    feats = []
    for c in cells:
        u = by_id.get(c['id'], {})
        feats.append({'type': 'Feature',
                      'geometry': json.loads(c['geometry'].geojson) if hasattr(c['geometry'], 'geojson')
                      else c['geometry'].__geo_interface__,
                      'properties': {'id': c['id'], 'value': c.get('value', 0),
                                     'event_count': c.get('event_count', 0),
                                     'cluster': u.get('cluster', 'NA'),
                                     'significant': u.get('significant', False),
                                     'color': u.get('color', 'gray'),
                                     'p_value': u.get('p_value')}})
    return {'type': 'FeatureCollection', 'features': feats}
