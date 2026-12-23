"""新闻地名 geocoding 测试：gazetteer 完整性、匹配规则、黑名单、落点保守性。"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analyzer.news_geocoder import match, geocode_news_list, normalize, strip_suffix  # noqa: E402
from analyzer.news_geocoder import GAZETTEER_PATH  # noqa: E402

pytestmark = pytest.mark.skipif(not GAZETTEER_PATH.exists(),
                                reason='gazetteer.json 未生成，先跑 scripts/build_gazetteer.py')


def test_gazetteer_coverage_and_bounds():
    doc = json.loads(GAZETTEER_PATH.read_text(encoding='utf-8'))
    entries = doc['entries']
    l1 = [e for e in entries if e['level'] == 1]
    l2 = [e for e in entries if e['level'] == 2]
    assert len(l1) == 15 and len(l2) == 63
    for e in entries:
        assert 8.0 < e['lat'] < 29.0 and 91.0 < e['lon'] < 102.0, e['name_en']
        assert e['id']


def test_match_zh_en_and_variants():
    # 中文全名/简称、英文、现代拼写、旧拼写都应命中同一地点
    for name, zh in [('仰光', '仰光省'), ('仰光省', '仰光省'), ('Yangon', '仰光省'),
                     ('腊戍', '腊戍'), ('Lashio', '腊戍'), ('皎漂', '皎漂'),
                     ('Kyaukpyu', '皎漂'), ('Naypyidaw', '内比都'), ('内比都', '内比都')]:
        m = match(name)
        assert m['status'] == 'located', name
        assert m['entry']['name_zh'] == zh, f'{name} -> {m["entry"]}'


def test_reviewed_translations_and_legacy_aliases():
    # 2026-12-02 人工核查：12 条译名更正，旧译名保留为别名，历史新闻仍命中同一地点
    corrected = [('马乌宾', 'Maubin'), ('渺弥亚', 'Myoungmya'), ('壁磅', 'Pharpon'), ('直通', 'Thaton'),
                 ('茂叻', 'Mawleik'), ('瑞保', 'Shwebo'), ('达武', 'Tamu'), ('滚弄', 'Kunlong'),
                 ('垒林', 'Loilen'), ('央米丁', 'Yamethin'), ('木各具', 'Pakokku'), ('德耶谬', 'Thayetmyo')]
    for zh, en in corrected:
        m = match(zh)
        assert m['status'] == 'located' and m['entry']['name_en'] == en, zh
    for legacy in ('茂宾', '苗米亚', '帕蓬', '萨通', '毛莱', '瑞波', '达木', '昆龙', '莱林', '耶梅丁', '帕科库', '代德'):
        assert match(legacy)['status'] == 'located', legacy
    assert match('德穆')['entry']['name_en'] == 'Tamu'
    assert match('吉灵庙')['entry']['name_en'] == 'Kalemyo'
    doc = json.loads(GAZETTEER_PATH.read_text(encoding='utf-8'))
    assert doc['version'] == 'gazetteer-v3'
    assert doc['review']['accepted'] == 51 and doc['review']['corrected'] == 12
    assert not [e for e in doc['entries'] if e['level'] == 2 and e['needs_review']]
    # L3 镇区只收英文写法，中文译名待人工核查，不得给机器初稿
    l3 = [e for e in doc['entries'] if e['level'] == 3]
    assert l3 and all(e['needs_review'] and not e['name_zh'] and e['parent'] for e in l3)


def test_match_prefers_province_over_district():
    # Bago 同时是 L1 省名与 L2 旧县名（Pegu 别名），应稳定命中省级
    m = match('Bago')
    assert m['status'] == 'located' and m['entry']['level'] == 1
    m2 = match('勃固')
    assert m2['status'] == 'located' and m2['entry']['level'] == 1


def test_country_blocklist_and_unknown():
    for name in ('缅甸', 'Myanmar', 'Burma', '中国', 'China', 'Thailand', 'ASEAN', '东盟'):
        assert match(name)['status'] == 'country_level', name
    assert match('某不存在地名XYZ')['status'] == 'no_match'
    assert match('')['status'] == 'empty'
    assert match(None)['status'] == 'empty'


def test_normalize_and_strip_suffix():
    assert normalize('  Shan  State ') == 'shan state'
    assert 'shan' in strip_suffix('shan state')
    assert '马圭' in strip_suffix('马圭省')
    assert '掸' in strip_suffix('掸邦')


def _news(title, locations, source='测试源', date='2026-11-10'):
    return {'title': title, 'source': source, 'url': 'https://example.com/' + title,
            'pub_time': date, 'run_kind': 'existing',
            'entities': {'locations': locations, 'organizations': [], 'persons': [], 'events': []}}


def test_geocode_single_hit_places_point():
    rows = [_news('单地名新闻', ['曼德勒'])]
    r = geocode_news_list(rows)
    assert r['stats']['located'] == 1
    p = r['points'][0]
    assert p['matched_name'] == '曼德勒省' and p['title'] == '单地名新闻'
    assert 8 < p['lat'] < 29 and 91 < p['lon'] < 102


def test_geocode_conservative_rules():
    rows = [
        _news('多地名', ['仰光', '曼德勒']),          # 歧义不落点
        _news('仅国家级', ['缅甸', '中国']),          # country_only
        _news('无地名', []),                          # 不进 with_locations
        _news('未知地名', ['某不存在地名XYZ']),        # no_match
        _news('同地重复', ['仰光', 'Yangon', '仰光省']),  # 同一 entry → 落点
    ]
    r = geocode_news_list(rows)
    s = r['stats']
    assert s['total'] == 5 and s['with_locations'] == 4
    assert s['ambiguous'] == 1 and s['country_only'] == 1 and s['no_match'] == 1
    assert s['located'] == 1
    assert r['points'][0]['matched_name'] == '仰光省'


def test_geocode_entities_as_json_string():
    row = _news('字符串实体', ['内比都'])
    row['entities'] = json.dumps(row['entities'], ensure_ascii=False)
    r = geocode_news_list([row])
    assert r['stats']['located'] == 1


def test_semantic_and_version_labels():
    r = geocode_news_list([_news('x', ['仰光'])])
    assert '不是事件发生地' in r['semantic']
    assert r['algorithm_version'] == 'news-geocoder-v1'
    assert r['gazetteer_version'] == 'gazetteer-v3'
