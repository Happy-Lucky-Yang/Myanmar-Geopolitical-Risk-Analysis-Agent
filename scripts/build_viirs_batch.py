"""VIIRS 正式批次构建 CLI：把实验序列转为符合 parse_viirs 契约的 risk-v4 批次。

红线与定位：
- 默认**预演**（只打印摘要不写库）；--apply 才写入 RiskStore（risk_source_batches）。
- 只收"干净月"：异常月（202001 负值敏感 / 202502 观测偏低 / 202511 卫星切换未认证）
  隔离不进批次；缺月 202208 天然缺行。这是"标记隔离而非清洗"决策的执行。
- value 采用正值有效像元均值（parse_viirs 拒绝负值）；该方法学选择属 D1–D5 审定范围，
  --apply 前应由团队确认口径。批次 dataset_version 固定标识交付审计版本。

用法：
    python scripts/build_viirs_batch.py            # 预演
    python scripts/build_viirs_batch.py --apply    # 审定后写入（幂等，重复执行不重复写）

分工：本脚本从 VIIRS_ROOT 的 GeoTIFF 生成观测行；外部表格类 VIIRS 数据的导入
仍用 scripts/manage_risk_data.py import --source viirs（两者写入同一条目契约，幂等不冲突）。
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding='utf-8')

DATASET_VERSION = 'EOG-vcmslcfg-delivery-20261024'
PRODUCT = 'vcmslcfg'


def next_month(yyyymm: str) -> str:
    y, m = int(yyyymm[:4]), int(yyyymm[4:])
    return f'{y + 1}-01-01' if m == 12 else f'{y}-{m + 1:02d}-01'


def build_rows(data: dict):
    from analyzer.viirs_indicators import ANOMALY_FLAGS
    rows, excluded = [], []
    for month in data.get('months', []):
        ym = month['yyyymm']
        if ym in ANOMALY_FLAGS:
            excluded.append({'month': ym, 'reason': ANOMALY_FLAGS[ym]})
            continue
        start = f'{ym[:4]}-{ym[4:]}-01'
        end = next_month(ym)
        for region, zone in month['regions'].items():
            if zone.get('mean_pos') is None:
                continue
            rows.append({
                'source': 'viirs', 'indicator': 'nightlight', 'region': region,
                'period_start': start, 'period_end': end, 'frequency': 'monthly',
                'value': zone['mean_pos'], 'unit': 'nW/cm²/sr', 'quality': 'observed',
                'product': PRODUCT, 'dataset_version': DATASET_VERSION,
                'run_kind': 'existing',
            })
    return rows, excluded


def main():
    parser = argparse.ArgumentParser(description='构建 VIIRS risk-v4 批次（默认预演）')
    parser.add_argument('--apply', action='store_true', help='写入 RiskStore（须先经团队审定 D1–D5 口径）')
    args = parser.parse_args()

    from analyzer.viirs_indicators import compute_series
    data = compute_series()
    if data.get('status') != 'ok':
        print('实验序列不可用:', data.get('reason'))
        return 1

    rows, excluded = build_rows(data)
    regions = sorted({r['region'] for r in rows})
    months = sorted({r['period_start'] for r in rows})
    print(f'行数: {len(rows)}（{len(months)} 个月 × {len(regions)} 区域）')
    print(f'月份范围: {months[0]} .. {months[-1]}')
    print(f'隔离月（不进批次）: {excluded}')
    print(f'样例行: {rows[0] if rows else None}')

    # 契约预校验（不写库）：parse_viirs 会拒绝负值/缺产品/单位不符
    from data.risk_sources import parse_viirs
    manifest = {'start': months[0], 'end': next_month(max(m[:7].replace('-', '') for m in months)),
                'complete': False, 'region': 'MMR', 'dataset_version': DATASET_VERSION,
                'license': 'EOG VIIRS DNB（学术使用，交付审计版）',
                'url': 'https://eogdata.mines.edu'}
    batch_value = parse_viirs(rows, manifest)
    print(f'parse_viirs 契约校验通过: batch_id={batch_value["id"][:16]}… records={len(batch_value["records"])}')

    if not args.apply:
        print('\n[预演] 未写入。确认口径后加 --apply 提交。')
        return 0

    from storage.risk_store import RiskStore
    store = RiskStore()
    if not store.ready():
        print('RiskStore 迁移未完成，拒绝写入')
        return 1
    store.save_batch(batch_value)
    print(f'[已写入] risk_source_batches: {batch_value["id"][:16]}…（幂等：重复执行不重复写）')
    return 0


if __name__ == '__main__':
    sys.exit(main())
