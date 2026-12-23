"""本轮升级（VIIRS 实验序列 / 新闻 geocoding 图层 / 双边关系面板）端点与文件契约测试。"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def test_bilateral_endpoint_three_layers():
    from app import app
    r = app.test_client().get('/api/bilateral?days=30')
    assert r.status_code == 200
    body = r.get_json()
    assert body['success'] is True
    d = body['data']
    ind = d['dynamic']['indicators']
    assert set(ind) == {'china_myanmar_relation', 'neighbor_relation', 'western_relation',
                        'china_us_rivalry', 'intl_sanction'}
    for k, v in ind.items():
        assert 'value' in v and 'quality' in v and v['name_zh']
    assert d['structure']['version'] == 'bilateral-trade-v2'
    assert 'count' in d['policy'] and isinstance(d['policy']['items'], list)
    assert '不进评分' in d['note']


def test_trade_json_contract():
    doc = json.loads((ROOT / 'data' / 'static' / 'bilateral_trade.json').read_text(encoding='utf-8'))
    assert doc['currency'] and doc['records']
    for rec in doc['records']:
        assert rec['period'] and rec['source'] and rec['confidence'] in ('high', 'medium', 'low')
        assert rec['total'] is None or rec['total'] > 0
        # 拆项与总额必须自洽：转抄错一个数就会被这条拦住
        if rec.get('china_export') is not None and rec.get('china_import') is not None:
            assert abs(rec['china_export'] + rec['china_import'] - rec['total']) <= 0.15, rec['period']
        # 标 high 的必须能点到原始页面，不能只写“据某来源”
        if rec['confidence'] == 'high':
            assert rec.get('url', '').startswith('http'), rec['period']
    assert doc['needs_review']  # 待核对项显式声明


def test_trade_json_provenance_covers_every_record():
    """2026-12-17 核对（P0-0.4）：三条记录都要回得到官方原始页，且并列口径写清。"""
    doc = json.loads((ROOT / 'data' / 'static' / 'bilateral_trade.json').read_text(encoding='utf-8'))
    ver = doc['verification']
    assert ver['checked_at'] and len(ver['sources']) == 3
    assert all(s['url'].startswith('http') for s in ver['sources'].values())
    by_period = {r['period']: r for r in doc['records']}
    for period in ('2024', '2025'):
        rec = by_period[period]
        assert rec['confidence'] == 'high', period          # 已回到原始页，不再停留在报道转引
        assert rec.get('source_detail'), period             # 页面上那句原话要留档
        assert rec['url'] in {s['url'] for s in ver['sources'].values()}, period
    # 2024 同比为负、2025 为正，方向写反会被下游面板误读
    assert by_period['2024']['yoy'] < 0 < by_period['2025']['yoy']


def test_news_points_endpoint_stats():
    from app import app
    r = app.test_client().get('/api/map/news_points?days=30')
    assert r.status_code == 200
    d = r.get_json()['data']
    for key in ('total', 'located', 'ambiguous', 'country_only', 'no_match', 'with_locations'):
        assert key in d['stats']
    assert '不是事件发生地' in d['semantic']
    assert d['window']['end_exclusive'] is True


def test_viirs_series_endpoint_or_degraded():
    from app import app
    r = app.test_client().get('/api/viirs/series')
    assert r.status_code in (200, 503)  # 503 = VIIRS_ROOT 未配置（队友环境）
    if r.status_code == 200:
        d = r.get_json()['data']
        assert d['status'] == 'ok' and len(d['months']) >= 1
        assert '实验' in d['note'] and len(d['mean_positive']) == len(d['months'])


def test_viirs_series_rejects_bad_region():
    from app import app
    assert app.test_client().get('/api/viirs/series?region=%21%21').status_code == 400


def test_gazetteer_file_contract():
    doc = json.loads((ROOT / 'data' / 'static' / 'gazetteer.json').read_text(encoding='utf-8'))
    entries = doc['entries']
    assert doc['version'] == 'gazetteer-v3'
    assert len(entries) == 364
    for e in entries:
        assert e['id'] and e['name_en'] and e['level'] in (1, 2, 3)
        assert isinstance(e['lat'], float) and isinstance(e['lon'], float)
    l1 = [e for e in entries if e['level'] == 1]
    assert all(e['name_zh'] for e in l1)  # 省级中文映射全覆盖
    # 镇区层只收英文名：中文译名未经人工核查前不得填，且必须挂到县级父级
    l3 = [e for e in entries if e['level'] == 3]
    assert len(l3) == 286
    assert all(not e['name_zh'] and e['needs_review'] for e in l3)
    l2_ids = {e['id'] for e in entries if e['level'] == 2}
    assert all(e['parent'] in l2_ids for e in l3)


def test_map_page_has_news_layer_control():
    from app import app
    html = app.test_client().get('/map').get_data(as_text=True)
    assert 'lyr-news' in html and '新闻提及地点（实验）' in html


def test_remote_sensing_page_has_series_card():
    from app import app
    html = app.test_client().get('/remote-sensing').get_data(as_text=True)
    assert 'rs-series-card' in html and '月度辐亮度序列' in html


def test_research_indicators_page_has_bilateral_card():
    from app import app
    html = app.test_client().get('/dashboard/indicators').get_data(as_text=True)
    assert 'bilateral-body' in html and '双边关系' in html
