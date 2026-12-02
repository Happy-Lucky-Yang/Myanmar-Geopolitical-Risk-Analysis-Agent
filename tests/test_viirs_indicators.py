"""VIIRS 实验指标测试：合成 GeoTIFF 手算断言、异常月标记、缓存幂等、降级路径。"""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

rasterio = pytest.importorskip('rasterio')

import analyzer.viirs_indicators as vi  # noqa: E402


def _write_tif(path: Path, b1: np.ndarray, b2: np.ndarray, nodata=-9999.0):
    from rasterio.transform import from_origin
    path.parent.mkdir(parents=True, exist_ok=True)
    transform = from_origin(96.0, 20.0, 0.01, 0.01)  # 内比都附近小窗口
    with rasterio.open(path, 'w', driver='GTiff', height=b1.shape[0], width=b1.shape[1],
                       count=2, dtype='float32', crs='EPSG:4326',
                       transform=transform, nodata=nodata) as ds:
        ds.write(b1.astype('float32'), 1)
        ds.write(b2.astype('float32'), 2)


def _synthetic_month(tmp_path: Path, ym='202003'):
    """20x20 三区块：A 200px 正值有效 / B 100px 负值有效 / C 100px 界内无观测。"""
    b1 = np.zeros((20, 20), dtype='float32')
    b2 = np.zeros((20, 20), dtype='float32')
    b1[0:10, :] = 2.0; b2[0:10, :] = 5      # A: 有效正值 200px
    b1[10:15, :] = -1.0; b2[10:15, :] = 3   # B: 有效负值 100px
    b1[15:20, :] = 0.5; b2[15:20, :] = 0    # C: 界内但 cf_cvg=0，100px
    root = tmp_path / 'MMR_VNL_矢量裁剪版' / 'test' / 'data_mmr'
    _write_tif(root / f'MMR_VNL_{ym}.tif', b1, b2)


@pytest.fixture
def viirs_env(tmp_path, monkeypatch):
    from visualization import viirs_renderer
    monkeypatch.setenv('VIIRS_ROOT', str(tmp_path))
    monkeypatch.setattr(vi, '_cache_path', lambda: tmp_path / 'series.json')
    vi._mem_cache.clear()
    viirs_renderer.reset_cache()
    yield tmp_path
    vi._mem_cache.clear()
    viirs_renderer.reset_cache()


def test_series_stats_hand_computed(viirs_env):
    _synthetic_month(viirs_env, '202003')
    data = vi.compute_series()
    assert data['status'] == 'ok' and len(data['months']) == 1
    z = data['months'][0]['regions']['MMR']
    # 手算：界内 400，有效 300（A+B），正值均值 2.0，全有效均值 (200*2+100*(-1))/300 = 1.0
    assert z['n_border_px'] == 400
    assert z['n_valid'] == 300
    assert z['valid_ratio'] == 0.75
    assert z['mean_pos'] == 2.0
    assert z['mean_all'] == pytest.approx(1.0, abs=1e-3)
    assert z['neg_ratio'] == pytest.approx(0.3333, abs=1e-3)


def test_anomaly_flag_on_202001(viirs_env):
    _synthetic_month(viirs_env, '202001')
    data = vi.compute_series()
    m = data['months'][0]
    assert m['flags'] and '60.4%' in m['flags'][0]
    s = vi.get_series('MMR')
    assert '2020-01' in s['flags']


def test_cache_idempotent_and_invalidation(viirs_env):
    _synthetic_month(viirs_env, '202003')
    d1 = vi.compute_series()
    assert (viirs_env / 'series.json').is_file()
    vi._mem_cache.clear()
    d2 = vi.compute_series()  # 应命中磁盘缓存（指纹一致）
    assert d1['months'] == d2['months']
    # 新增一期 → 指纹变化 → 自动重算
    _synthetic_month(viirs_env, '202004')
    from visualization import viirs_renderer
    viirs_renderer.reset_cache()
    vi._mem_cache.clear()
    d3 = vi.compute_series()
    assert len(d3['months']) == 2


def test_bad_region_and_unavailable(viirs_env, monkeypatch):
    _synthetic_month(viirs_env, '202003')
    vi.compute_series()
    bad = vi.get_series('NOT_EXIST_99')
    assert bad['status'] == 'bad_region'
    vi._mem_cache.clear()
    monkeypatch.setenv('VIIRS_ROOT', '')
    from visualization import viirs_renderer
    viirs_renderer.reset_cache()
    un = vi.compute_series()
    assert un['status'] == 'unavailable'


def test_batch_rows_exclude_anomaly_months(viirs_env):
    """正式批次只收干净月：202001/202502/202511 隔离，202003 入选且过 parse_viirs 契约。"""
    _synthetic_month(viirs_env, '202001')
    _synthetic_month(viirs_env, '202003')
    data = vi.compute_series()
    spec = importlib.util.spec_from_file_location('bvb', ROOT / 'scripts' / 'build_viirs_batch.py')
    bvb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bvb)
    rows, excluded = bvb.build_rows(data)
    assert {e['month'] for e in excluded} == {'202001'}
    assert rows and all(r['period_start'].startswith('2020-02') or r['period_start'].startswith('2020-03') for r in rows)
    assert all(r['period_start'] != '2020-01-01' for r in rows)
    from data.risk_sources import parse_viirs
    manifest = {'start': '2020-03-01', 'end': '2020-04-01', 'complete': False,
                'region': 'MMR', 'dataset_version': bvb.DATASET_VERSION,
                'license': 'test', 'url': 'https://eogdata.mines.edu'}
    clean = [r for r in rows if r['period_start'] == '2020-03-01']
    batch_value = parse_viirs(clean, manifest)
    assert batch_value['records'] and batch_value['source'] == 'viirs'
