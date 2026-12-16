# -*- coding: utf-8 -*-
"""中文运行时构词规则的行为契约。

规则存在的原因是静态词典只盖高频写法、中文稿召回 0.39 远低于精确率 0.85。
因此既要证明它能补未见过的长尾，也要证明它不会把半句新闻套语当成实体。
"""


def test_org_rule_recovers_unseen_ministry_names():
    from analyzer.ner import extract_zh_org_rules

    text = '缅甸国家人权委员会发布年度报告，电力与能源部副部长吴温莫凯出席发布会。'
    found = extract_zh_org_rules(text, [])
    assert '缅甸国家人权委员会' in found
    assert '电力与能源部' in found, '连词在机构名内部应被允许'


def test_org_rule_rejects_sentence_fragments():
    """正则向左延伸吃到的半句、新闻套语，一律不得当成机构"""
    from analyzer.ner import extract_zh_org_rules

    for text in ('据媒体报道的委员会', '接近农业局规定的指标', '需的投资物件及收割后的技术与知识',
                 '目前相关委员会尚未', '各县农业局向农民们提供了'):
        found = extract_zh_org_rules(text, [])
        assert not found, (text, found)


def test_org_rule_skips_candidates_already_covered():
    from analyzer.ner import extract_zh_org_rules

    text = '缅甸国家人权委员会发布报告'
    assert extract_zh_org_rules(text, ['缅甸国家人权委员会']) == []


def test_person_rule_strips_honorific():
    from analyzer.ner import extract_zh_person_rules

    found = extract_zh_person_rules('电力与能源部部长吴哥哥伦表示，将推进电网改造。', [])
    assert '哥哥伦' in found


def test_person_rule_ignores_conjunction_runs():
    """「与其」「他说了」一类代词/虚词组合不是人名"""
    from analyzer.ner import extract_zh_person_rules

    assert extract_zh_person_rules('与其这样，不如观望。', []) == []


def test_generic_single_words_are_not_entities():
    """spaCy 会把 healthcare/Government 标成 ORG，它们不是专名"""
    from analyzer.ner import _is_generic_single

    assert _is_generic_single('healthcare')
    assert _is_generic_single('Government')
    assert not _is_generic_single('National Unity Government')   # 多词串不误伤
    assert not _is_generic_single('Arakan Army')


def test_en_tidy_switch_can_be_disabled(monkeypatch):
    monkeypatch.setenv('NER_EN_TIDY', 'false')
    from analyzer.ner import _is_generic_single

    assert not _is_generic_single('healthcare')


def test_alias_field_correction_moves_acronym_out_of_locations():
    """东盟是机构；小模型把它标成地名时应按别名表纠正"""
    from analyzer.entity_alias import alias_fields
    from analyzer.ner import NERExtractor

    if 'organizations' not in alias_fields('ASEAN'):
        return                      # 别名表未收录时不强行断言
    found = NERExtractor()._extract_en('ASEAN called for an immediate ceasefire today.')
    assert 'ASEAN' in found['organizations']
    assert 'ASEAN' not in found['locations']


def test_extract_zh_regex_merges_lexicon_and_rules():
    """词典与规则两条路都要出现在最终输出里，且不影响地名口径"""
    from analyzer.ner import NERExtractor

    found = NERExtractor()._extract_zh_regex(
        '敏昂莱在仰光会见缅甸国家人权委员会代表，并出席克钦独立军协调会。')
    assert '敏昂莱' in found['persons']
    assert '仰光' in found['locations']
    assert '克钦独立军' in found['organizations']
    assert '缅甸国家人权委员会' in found['organizations']


def test_no_duplicate_entities_after_merge():
    from analyzer.ner import NERExtractor

    text = '缅甸国家人权委员会称，缅甸国家人权委员会发布声明。'
    found = NERExtractor()._extract_zh_regex(text)
    assert len(found['organizations']) == len(set(found['organizations']))
