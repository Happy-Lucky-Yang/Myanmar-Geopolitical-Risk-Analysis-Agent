"""VIIRS 月度夜光实验指标序列（全国 + 15 省邦）。

定位与红线：
- 本模块产出**实验序列**，仅供遥感页展示与研究对照，**不进入 risk-v2 正式日风险**；
- 正式通道（data/risk_sources.parse_viirs → risk-v4 面板）须待团队审定 D1–D5 口径
  （区域平均方法 / 覆盖门槛 / 负值策略 / 跨卫星衔接 / 基准）后，经
  scripts/build_viirs_batch.py --apply 显式提交，本模块不自动写入。

实验口径（全部显式声明，供审定时对照）：
- 数据源：VIIRS_ROOT 私密目录 GeoTIFF，复用 viirs_renderer 的扫描（矢量裁剪版优先，
  国界外 nodata；79 期同网格 202001–202608，缺 202208）。
- 有效像元：波段2 cf_cvg>0（当月有无云观测）且波段1 非 nodata。cf_cvg=0 是"没拍到"，
  不是"没有灯光"，按缺测处理并报告 valid_ratio。
- 辐亮度：正值有效像元均值 mean_pos（负值视为噪声剔除）；同时报告 mean_all
  （全部有效像元均值，可为负）与 neg_ratio（负值占有效像元比例），不把任一口径
  冒充为唯一真值。单位 nW/cm²/sr。
- 异常月只标记不修正：202001 负值占比约 60.4%（交付审计实测）、202208 缺月、
  202502 观测次数偏低（交付声明）、202511 J02 卫星切换未上游认证（交付声明）。
- 缓存：DATA_ROOT/processed/viirs_monthly_series.json，按源文件清单指纹幂等；
  源文件变化自动重算，force=True 强制重算。
"""
import json
import logging
import threading
from pathlib import Path

logger = logging.getLogger(__name__)

ALGORITHM_VERSION = 'viirs-experimental-v1'

# 异常月标记（来源：2026-10-24 交付审计 + 团队交付声明；只标记，不修正数值）
ANOMALY_FLAGS = {
    '202001': '有效像元负值占比约60.4%（交付审计实测），均值口径敏感',
    '202502': '无云观测次数偏低（交付声明，未上游溯源）',
    '202511': 'J02 卫星切换，跨卫星可比性未认证（交付声明）',
}
MISSING_MONTHS = {'202208': '缺月，不插值；环比在此断链'}

_lock = threading.Lock()
_mem_cache = {}


def _cache_path() -> Path:
    from utils.config import get_data_paths
    return Path(get_data_paths()['processed']) / 'viirs_monthly_series.json'


def _source_fingerprint() -> str:
    """源文件清单指纹：{(相对路径, 大小, mtime)} → fingerprint，用于缓存幂等判断。"""
    from utils.data_contract import fingerprint
    from visualization.viirs_renderer import _scan_files
    items = []
    for ym, (path, kind) in sorted(_scan_files().items()):
        p = Path(path)
        try:
            st = p.stat()
            items.append([ym, kind, p.name, st.st_size, int(st.st_mtime)])
        except OSError:
            items.append([ym, kind, p.name, -1, -1])
    return fingerprint(items)


def _province_masks(shape, transform):
    """GADM L1 各省邦像元索引（同一网格只需栅格化一次，79 期复用）。"""
    import numpy as np
    from rasterio.features import geometry_mask
    from data.admin_boundaries import get_province_features
    masks = {}
    for feature in get_province_features():
        code = feature['properties']['GID_1']
        inside = ~geometry_mask([feature['geometry']], out_shape=shape,
                                transform=transform, all_touched=False)
        idx = np.flatnonzero(inside.ravel())
        if idx.size:
            masks[code] = idx
    return masks


def _compute() -> dict:
    """全量重算 79 期 × (全国 + 15 省邦) 月度辐亮度统计。"""
    import numpy as np
    import rasterio
    from visualization.viirs_renderer import _scan_files

    files = _scan_files()
    if not files:
        return {'status': 'unavailable', 'reason': 'VIIRS_ROOT 未配置或无可用月度文件',
                'months': [], 'algorithm_version': ALGORITHM_VERSION}

    province_idx = None
    months = []
    for ym in sorted(files):
        path, kind = files[ym]
        with rasterio.open(path) as ds:
            band1 = ds.read(1).astype('float64').ravel()
            band2 = ds.read(2).astype('float64').ravel()
            nodata = ds.nodatavals[0] if ds.nodatavals and ds.nodatavals[0] is not None else -9999.0
            shape = (ds.height, ds.width)
            transform = ds.transform
            if province_idx is None:
                province_idx = _province_masks(shape, transform)

        in_border = band1 != nodata
        valid = in_border & (band2 > 0)
        pos = valid & (band1 > 0)
        neg = valid & (band1 < 0)

        def zone_stats(idx=None):
            v = valid if idx is None else valid[idx]
            p = pos if idx is None else pos[idx]
            n = neg if idx is None else neg[idx]
            b = band1 if idx is None else band1[idx]
            ib = in_border if idx is None else in_border[idx]
            n_valid = int(v.sum())
            return {
                'n_border_px': int(ib.sum()),
                'valid_ratio': round(n_valid / int(ib.sum()), 4) if ib.sum() else None,
                'mean_pos': round(float(b[p].mean()), 4) if p.sum() else None,
                'mean_all': round(float(b[v].mean()), 4) if n_valid else None,
                'neg_ratio': round(int(n.sum()) / n_valid, 4) if n_valid else None,
                'n_valid': n_valid,
            }

        regions = {'MMR': zone_stats()}
        for code, idx in province_idx.items():
            regions[code] = zone_stats(idx)
        months.append({'month': f'{ym[:4]}-{ym[4:]}', 'yyyymm': ym, 'source_kind': kind,
                       'flags': [ANOMALY_FLAGS[ym]] if ym in ANOMALY_FLAGS else [],
                       'regions': regions})
        logger.info(f'[VIIRS-ind] {ym} 完成: MMR mean_pos={regions["MMR"]["mean_pos"]} '
                    f'valid_ratio={regions["MMR"]["valid_ratio"]}')

    return {'status': 'ok', 'months': months, 'algorithm_version': ALGORITHM_VERSION,
            'source_fingerprint': _source_fingerprint(),
            'value_label': '正值有效像元平均辐亮度（nW/cm²/sr），cf_cvg>0 为有效观测',
            'note': '实验口径，未进入正式评分；正式接入待 D1–D5 口径审定',
            'missing_months': MISSING_MONTHS}


def compute_series(force: bool = False) -> dict:
    """读取（优先缓存）全国+省级月度夜光序列。缓存按源文件指纹幂等。"""
    with _lock:
        if not force and 'data' in _mem_cache:
            return _mem_cache['data']
        path = _cache_path()
        fp = _source_fingerprint()
        if not force and path.is_file():
            try:
                cached = json.loads(path.read_text(encoding='utf-8'))
                if cached.get('source_fingerprint') == fp and cached.get('months'):
                    _mem_cache['data'] = cached
                    return cached
            except (ValueError, OSError) as exc:
                logger.warning(f'[VIIRS-ind] 缓存不可读，重算: {exc}')
        data = _compute()
        if data.get('status') == 'ok':
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix('.tmp')
            tmp.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
            tmp.replace(path)
        _mem_cache['data'] = data
        return data


def get_series(region: str = 'MMR') -> dict:
    """指定区域（MMR 或 GADM GID_1 省码）的月度序列 + 环比 + 标记。"""
    data = compute_series()
    if data.get('status') != 'ok':
        return {**data, 'region': region}
    months, values, ratios, negs, flags = [], [], [], [], {}
    prev = None
    for m in data['months']:
        z = m['regions'].get(region)
        if z is None:
            return {'status': 'bad_region', 'reason': f'未知区域代码: {region}',
                    'algorithm_version': data['algorithm_version']}
        months.append(m['month'])
        values.append(z['mean_pos'])
        ratios.append(z['valid_ratio'])
        negs.append(z['neg_ratio'])
        if m['flags']:
            flags[m['month']] = m['flags']
        mom = None
        if prev is not None and z['mean_pos'] is not None and prev not in (None, 0):
            mom = round((z['mean_pos'] - prev) / abs(prev), 4)
        prev = z['mean_pos'] if z['mean_pos'] is not None else None
        if mom is None and len(months) > 1:
            flags.setdefault(months[-1], []).append('上月缺测或为0，环比断链（不插值）')
    return {'status': 'ok', 'region': region, 'months': months, 'mean_positive': values,
            'valid_ratio': ratios, 'negative_ratio': negs, 'mom_change': [None] + [
                round((values[i] - values[i - 1]) / abs(values[i - 1]), 4)
                if i > 0 and values[i] is not None and values[i - 1] not in (None, 0) else None
                for i in range(1, len(values))],
            'flags': flags, 'missing_months': data.get('missing_months', {}),
            'value_label': data.get('value_label'), 'note': data.get('note'),
            'algorithm_version': data['algorithm_version']}
