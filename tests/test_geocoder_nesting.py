# -*- coding: utf-8 -*-
"""地名落点的父子链解析与 gazetteer 地名注入的契约测试。

背景（2026-12-16 实测）：把 gazetteer 已核县名注入 NER 后，落点总数几乎不变但
L2（县级）从 48 涨到 191——因为新闻写"实皆省瑞保县"时省名县名同时命中，
旧策略「多命中就整篇丢弃」会把这类稿子全部扔掉。本测试锁住新行为。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_nested_hits_land_on_the_most_specific_level():
    """省+县同现且同属一条链时，落县而不是落省，也不整篇丢弃"""
    from analyzer.news_geocoder import resolve_hits

    hits = {
        'MMR.5_1': ('实皆省', {'id': 'MMR.5_1', 'level': 1, 'name_zh': '实皆省'}),
        'MMR.5.10_1': ('瑞保', {'id': 'MMR.5.10_1', 'level': 2,
                                'name_zh': '瑞保', 'parent': 'MMR.5_1'}),
    }
    resolved = resolve_hits(hits)
    assert resolved is not None
    assert resolved[0] == 'MMR.5.10_1', '应取最具体的一级（level 更大）'


def test_sibling_regions_stay_ambiguous():
    """分属不同邦县的同级命中是真歧义，不猜"""
    from analyzer.news_geocoder import resolve_hits

    hits = {
        'MMR.1.2_1': ('渺弥亚', {'id': 'MMR.1.2_1', 'level': 2, 'parent': 'MMR.1_1'}),
        'MMR.2.3_1': ('勃生', {'id': 'MMR.2.3_1', 'level': 2, 'parent': 'MMR.2_1'}),
    }
    assert resolve_hits(hits) is None


def test_single_hit_still_resolves():
    from analyzer.news_geocoder import resolve_hits

    hits = {'MMR.1_1': ('伊洛瓦底省', {'id': 'MMR.1_1', 'level': 1})}
    assert resolve_hits(hits)[0] == 'MMR.1_1'


def test_empty_hits():
    from analyzer.news_geocoder import resolve_hits

    assert resolve_hits({}) is None


def test_gazetteer_places_are_loaded_for_ner():
    """NER 的地名要覆盖已核查的 gazetteer 译名，不再依赖手抄小表"""
    from analyzer.ner import _load_gazetteer_places, gazetteer_lexicon_size

    sizes = gazetteer_lexicon_size()
    assert sizes['long'] > 0 and sizes['short'] > 0
    gaz = _load_gazetteer_places()
    # 实兑(Sittwe) 是本次补录的典型县级名，旧硬编码表里没有；它是 2 字名→short
    assert '实兑' in gaz['short']
    # 3 字以上音译名进 long，无需上下文证据
    assert '密铁拉' in gaz['long'] or '彬乌伦' in gaz['long']


def test_short_place_needs_context_marker():
    """2 字名（葡萄/老街/直通）必须附近有行政词才收，避免把普通词当地名"""
    from analyzer.ner import NERExtractor

    found = NERExtractor()._extract_zh_regex('市场上新鲜葡萄的零售价每公斤八十元。')
    assert '葡萄' not in found['locations']

    found2 = NERExtractor()._extract_zh_regex('缅军在葡萄镇区北部发动空袭。')
    assert '葡萄' in found2['locations']


def test_admin_suffix_duplicate_is_dropped():
    """「实皆」与「实皆省」同时命中时只留更完整的写法，避免自相矛盾的重复实体"""
    from analyzer.ner import _drop_admin_suffix_duplicates

    kept = _drop_admin_suffix_duplicates(['实皆', '实皆省', '掸邦'])
    assert '实皆' not in kept
    assert '实皆省' in kept and '掸邦' in kept


def test_gaz_switch_can_disable_injection(monkeypatch):
    monkeypatch.setenv('NER_GAZ_PLACE', 'false')
    from analyzer.ner import NERExtractor

    found = NERExtractor()._extract_zh_regex('缅军在葡萄镇区北部发动空袭。')
    assert '葡萄' not in found['locations']
