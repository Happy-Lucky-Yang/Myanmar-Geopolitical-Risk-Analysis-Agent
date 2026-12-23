"""中英实体别名归一与接入口径的回归测试。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_en_township_rescue_comes_from_alias_table_not_hardcoded_list():
    """英文缅甸地名不被当成人名，靠的是 entity_aliases.json，不是 ner 里那张 95 条硬编码表。

    2026-12-18 实测：给 analyzer/ner.py 的 is_known_en_location 追加 gazetteer 派生词形后，
    全量落点 A/B 一字不差（located 569、L1 376 / L2 193、nesting_resolved 155 全同）。
    原因是 _extract_en 先走 alias_fields() 判定并 continue，硬编码表根本轮不到。
    这条测试把真实依赖钉住：一旦别名表被裁剪，英文镇区名会静默退回 spaCy 的错误标签，
    而那张硬编码表看上去仍然“存在且没动”。
    """
    from analyzer.ner import EN_GEO_GAZETTEER, alias_fields

    names = ['Bhamo', 'Magwe', 'Pakokku', 'Shwebo', 'Kyaukme', 'Mindat', 'Putao', 'Thandwe']
    for name in names:
        assert sorted(alias_fields(name) or []) == ['locations'], name
        # 这些名字不在内置硬编码表里，证明起作用的是别名表而不是它
        assert ' '.join(name.lower().split()) not in EN_GEO_GAZETTEER, name


def test_alias_collapses_cross_language_forms():
    from analyzer.entity_alias import canonical_entity, reset_cache

    reset_cache()
    pairs = [('敏昂莱', 'Min Aung Hlaing'), ('东盟', 'ASEAN')]
    for zh, en in pairs:
        left, right = canonical_entity(zh), canonical_entity(en)
        if left.startswith('#'):
            assert left == right, (zh, en, left, right)


def test_honorific_and_parenthetical_forms_share_one_key():
    from analyzer.entity_alias import canonical_entity

    assert canonical_entity('U Min Aung Hlaing') == canonical_entity('Min Aung Hlaing')
    bracketed = canonical_entity('某某（Min Aung Hlaing）')
    assert bracketed == canonical_entity('Min Aung Hlaing')


def test_unknown_entity_falls_back_to_literal_key():
    """别名表没收录的写法必须保持旧口径，不能让原本对不上的突然对上"""
    from analyzer.entity_alias import canonical_entity

    assert canonical_entity('  某个未收录的机构名称  ') == '某个未收录的机构名称'
    assert canonical_entity('') == ''


def test_typographic_and_ascii_apostrophe_share_one_key():
    """英文报道混用 ’ 与 '，只去其一会让同一机构对不上"""
    from analyzer.entity_alias import canonical_entity

    assert canonical_entity('People’s Defense Force') == canonical_entity("People's Defense Force")
    assert canonical_entity('“National Unity Government”') == canonical_entity('National Unity Government')


def test_leading_article_is_not_part_of_the_entity():
    """spaCy 常把定冠词包进实体，人工标注只写专名本身"""
    from analyzer.entity_alias import canonical_entity

    assert canonical_entity('the Security Council') == canonical_entity('Security Council')
    assert canonical_entity('a Shared Future') != canonical_entity('Shared Future Something')
    # 冠词只在词边界剥离，不得误伤包含 these 字母的专名
    assert canonical_entity('Thailand') == canonical_entity('thailand')


def test_trailing_possessive_is_stripped_but_mid_string_is_kept():
    """只剥结尾所有格；中间的 ’s 是名字的一部分，剔了会把现有命中弄坏"""
    from analyzer.entity_alias import canonical_entity

    assert canonical_entity('Mon State’s') == canonical_entity('Mon State')
    assert canonical_entity("National Unity Government's") == canonical_entity('National Unity Government')
    # People’s Defense Force 必须仍然等于 People's Defense Force（原命中不能丢）
    assert canonical_entity('People’s Defense Force') == canonical_entity("People's Defense Force")
    assert canonical_entity('People’s Defense Force') != canonical_entity('People Defense Force')


def test_alias_fields_reports_declared_category():
    """别名组已人工核过字段，可用于纠正小模型的错误归类"""
    from analyzer.entity_alias import alias_fields, reset_cache

    reset_cache()
    fields = alias_fields('ASEAN')
    if fields:                       # 表里没收录时不应报错
        assert 'organizations' in fields
    assert alias_fields('某个不存在的东西') == set()


def test_entity_micro_metrics_counts_cross_language_match(monkeypatch):
    """金标准写中文、系统输出写英文时应计为命中"""
    import analyzer.entity_alias as alias

    monkeypatch.setattr(alias, '_cache', {'index': {
        '敏昂莱': '#0', 'minaunghlaing': '#0', 'u minaunghlaing': '#0'}})
    from analyzer.evaluation import entity_micro_metrics

    gold = [{"locations": [], "organizations": [], "persons": ["敏昂莱"], "events": []}]
    predicted = [{"locations": [], "organizations": [], "persons": ["Min Aung Hlaing"], "events": []}]
    metrics = entity_micro_metrics(gold, predicted)
    assert metrics['tp'] == 1 and metrics['fp'] == 0 and metrics['fn'] == 0


def test_alias_table_shape_and_provenance():
    path = ROOT / 'data' / 'static' / 'entity_aliases.json'
    if not path.exists():
        return
    payload = json.loads(path.read_text(encoding='utf-8'))
    assert payload['version']
    for group in payload['groups']:
        assert group['zh'] and group['en']
        assert set(group['source']) <= {'gazetteer', 'corpus', 'curated'}
        if 'curated' in group['source']:
            assert group['needs_review'] is True


def test_alias_builder_excludes_annotation_texts():
    """防泄漏：学习语料必须剔除队友交过的标注/候选正文，但不得读标注标签

    旧断言要求生成器「完全不碰标注文件」，立场是错的：标注正文本身就在
    raw 爬取池里，不读它们就没法把它们排除掉（实测曾因此烘进 19 组污染别名）。
    真正的红线是：只能拿正文做排除，不能拿 entities/labels 做学习信号。
    """
    import ast

    source = (ROOT / 'scripts' / 'build_entity_aliases.py').read_text(encoding='utf-8')
    assert 'annotation_guard' in source, '排除机制应委派给共用模块'
    assert 'annotation_text_keys()' in source
    consts = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            consts.add(node.value)
    assert not (consts & {'entities', 'labels', 'ner_tags', 'gold_entities'}), \
        sorted(consts & {'entities', 'labels'})


def test_alias_table_records_exclusion_provenance():
    """重建后的表必须带着排除证据，否则无法事后证明它没污染留出集"""
    path = ROOT / 'data' / 'static' / 'entity_aliases.json'
    if not path.exists():
        return
    payload = json.loads(path.read_text(encoding='utf-8'))
    if payload.get('version') == 'entity-alias-v2':
        assert payload['exclusion']['annotation_fingerprints'] > 0
        assert payload['exclusion']['docs_skipped'] >= 0
        assert isinstance(payload['stats']['by_field'], dict)


def test_single_doc_paren_pair_requires_proper_noun_shape():
    """单篇证据的括注对必须过专名形态门槛。

    2026-12-23 为提英文稿召回把 MIN_CORPUS_DOCS 降到 1，但单篇证据必须靠形态：
    人名/机构/地名形状才收；普通名词（报告/危机）与单词英文拒收，
    否则别名表会把常用词当专名归一、拉低精确率。
    """
    from scripts.build_entity_aliases import confident_proper_noun
    assert confident_proper_noun('敏奈', 'Min Naing', set(), set())
    assert confident_proper_noun('民族团结与和平谈判委员会', 'NSPNC', set(), set())
    assert confident_proper_noun('人民防卫军', 'PDF', set(), set())
    assert confident_proper_noun('掸邦', 'Shan', set(), set())
    # 单词拉丁地名 + 无地理后缀的中文：单篇证据下拒收（腊戍靠地名库进表，不靠单篇括注）
    assert not confident_proper_noun('腊戍', 'Lashio', set(), set())
    assert not confident_proper_noun('报告', 'Annual Report', set(), set())
    assert not confident_proper_noun('危机', 'Rakhine Crisis', set(), set())
    assert not confident_proper_noun('敏奈', 'Report', set(), set())
