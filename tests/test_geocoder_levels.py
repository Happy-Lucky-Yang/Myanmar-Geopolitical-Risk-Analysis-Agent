# -*- coding: utf-8 -*-
"""同名跨层级不得判歧义的回归保护。

场景：GADM 里 Kyauktaw 既是县名（L2）又是它下辖的镇区名（L3）。
若地名库以后加层级，这种"同一地方的详略写法"必须落到最稳的上级，
而不是因为出现两个候选就把整篇稿件判成歧义丢掉。
2026-12-18 用 L3 做 A/B 时实测到：不加这条规则，ambiguous 会 +10、落点净减 4。
"""
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

FIXTURE = {
    'version': 'gazetteer-test-v3',
    'entries': [
        {'id': 'MMR.1_1', 'level': 1, 'name_en': 'Rakhine', 'name_zh': '若开邦',
         'lat': 20.0, 'lon': 94.0, 'parent': None, 'aliases': [], 'needs_review': False},
        {'id': 'MMR.1.1_1', 'level': 2, 'name_en': 'Kyauktaw', 'name_zh': '皎漂',
         'lat': 19.5, 'lon': 94.2, 'parent': 'MMR.1_1', 'aliases': [], 'needs_review': False},
        {'id': 'MMR.1.1.1_1', 'level': 3, 'name_en': 'Kyauktaw', 'name_zh': '',
         'lat': 19.45, 'lon': 94.3, 'parent': 'MMR.1.1_1', 'aliases': [], 'needs_review': True},
        # 不同父级的同名兄弟，才是真歧义
        {'id': 'MMR.2.2_1', 'level': 2, 'name_en': 'Samsen', 'name_zh': 'A县',
         'lat': 18.0, 'lon': 95.0, 'parent': 'MMR.1_1', 'aliases': [], 'needs_review': False},
        {'id': 'MMR.3.3_1', 'level': 2, 'name_en': 'Samsen', 'name_zh': 'B县',
         'lat': 17.0, 'lon': 96.0, 'parent': None, 'aliases': [], 'needs_review': False},
        # 同一地方的旧/新拼写分属两级（GADM 旧名 Lasho / 现代名 Lashio）
        {'id': 'MMR.13.4_1', 'level': 2, 'name_en': 'Lasho', 'name_zh': '腊戍',
         'lat': 22.9, 'lon': 97.7, 'parent': 'MMR.1_1', 'aliases': ['Lashio'],
         'needs_review': False},
        {'id': 'MMR.13.4.2_1', 'level': 3, 'name_en': 'Lashio', 'name_zh': '',
         'lat': 22.95, 'lon': 97.75, 'parent': 'MMR.13.4_1', 'aliases': [],
         'needs_review': True},
    ],
}


@pytest.fixture
def fixture_gazetteer(tmp_path, monkeypatch):
    import analyzer.news_geocoder as ng

    path = tmp_path / 'gazetteer.json'
    path.write_text(json.dumps(FIXTURE, ensure_ascii=False), encoding='utf-8')
    monkeypatch.setattr(ng, 'GAZETTEER_PATH', path)
    ng._index.cache_clear()
    ng._entries_by_id.cache_clear()
    yield ng
    ng._index.cache_clear()
    ng._entries_by_id.cache_clear()


def test_same_name_parent_child_resolves_to_shallower_level(fixture_gazetteer):
    m = fixture_gazetteer.match('Kyauktaw')
    assert m['status'] == 'located', m
    assert m['entry']['level'] == 2, '同名跨层级应落到最稳的上级，而不是最细的镇区'


def test_explicit_township_suffix_still_matches(fixture_gazetteer):
    assert fixture_gazetteer.match('Kyauktaw Township')['status'] == 'located'


def test_true_siblings_remain_ambiguous(fixture_gazetteer):
    """不同父级的同名县才是真歧义，这条不能被上面的规则顺手放过。"""
    m = fixture_gazetteer.match('Samsen')
    assert m['status'] == 'ambiguous', m
    assert len(m['candidates']) == 2


def test_old_and_modern_spelling_across_levels_is_not_ambiguous(fixture_gazetteer):
    """L2 旧拼写 Lasho 与 L3 现代拼写 Lashio 是同一地方，不得判歧义。

    2026-12-23 切 v3 时实测到：_same_chain 若额外要求规范名相同，
    会把这类正当的旧/新拼写对误判为 ambiguous，把原本能落的稿件丢掉。
    """
    m = fixture_gazetteer.match('Lashio')
    assert m['status'] == 'located', m
    assert m['entry']['level'] == 2 and m['entry']['name_en'] == 'Lasho'


def test_nesting_still_prefers_the_deepest_level(fixture_gazetteer):
    """match 的保守取向与 resolve_hits 的"落最具体一级"不冲突：
    文章同时写了省与县时，仍应落在县。"""
    hits = {
        'MMR.1_1': ('若开邦', {'level': 1, 'name_en': 'Rakhine', 'parent': None}),
        'MMR.1.1.1_1': ('Kyauktaw', {'level': 3, 'name_en': 'Kyauktaw', 'parent': 'MMR.1.1_1'}),
    }
    resolved = fixture_gazetteer.resolve_hits(hits)
    assert resolved is not None and resolved[0] == 'MMR.1.1.1_1'
