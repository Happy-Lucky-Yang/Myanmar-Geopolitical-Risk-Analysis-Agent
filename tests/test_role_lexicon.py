"""无监督角色词典的接入契约与防泄漏守卫。

词典由 scripts/build_role_lexicon.py 生成，只从不带标注的正文里学构词模式；
本测试同时锁住两件事：接入后行为符合预期，以及生成脚本没有偷读标注标签。
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _fake_lexicon(monkeypatch, organizations=(), persons=()):
    from analyzer import ner

    monkeypatch.setattr(ner, '_role_lexicon_cache',
                        {'nt': tuple(organizations), 'nr': tuple(persons)})
    return ner


def test_role_lexicon_feeds_organizations_and_persons(monkeypatch):
    _fake_lexicon(monkeypatch, organizations=['缅甸国家人权委员会'],
                  persons=['吴哥哥伦'])
    from analyzer.ner import NERExtractor

    found = NERExtractor()._extract_zh_regex(
        '缅甸国家人权委员会发布声明，电力与能源部部长吴哥哥伦出席。')
    assert '缅甸国家人权委员会' in found['organizations']
    assert '吴哥哥伦' in found['persons']


def test_role_lexicon_absent_file_degrades_to_builtin_dict(monkeypatch):
    """词典文件缺失时不得报错，也不得改变内置词典原有输出"""
    from analyzer import ner

    monkeypatch.setattr(ner, '_role_lexicon_cache', {'nt': (), 'nr': ()})
    found = ner.NERExtractor()._extract_zh_regex('敏昂莱在仰光会见东盟代表。')
    assert '敏昂莱' in found['persons']
    assert '仰光' in found['locations']
    assert '东盟' in found['organizations']


def test_role_lexicon_loader_tolerates_broken_file(tmp_path, monkeypatch):
    from analyzer import ner

    broken = tmp_path / 'role_lexicon.json'
    broken.write_text('{not json', encoding='utf-8')
    monkeypatch.setattr(ner, 'ROLE_LEXICON_PATH', broken)
    monkeypatch.setattr(ner, '_role_lexicon_cache', None)
    assert ner._load_role_lexicon() == {'nt': (), 'nr': ()}


def test_role_lexicon_loader_tolerates_missing_file(tmp_path, monkeypatch):
    from analyzer import ner

    monkeypatch.setattr(ner, 'ROLE_LEXICON_PATH', tmp_path / 'nope.json')
    monkeypatch.setattr(ner, '_role_lexicon_cache', None)
    assert ner._load_role_lexicon() == {'nt': (), 'nr': ()}


def test_builder_never_reads_annotation_labels():
    """生成脚本可以读标注正文做排除，但绝不能把标注标签学进词典。

    用 AST 查字符串常量：文件名 glob 里出现 ner_gold 是正当的（它的正文要进排除集），
    真正要禁的是访问标注记录的 entities / labels 字段。
    """
    import ast

    src = (ROOT / 'scripts' / 'build_role_lexicon.py').read_text(encoding='utf-8')
    consts = set()
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            consts.add(node.value)
    assert not (consts & {'entities', 'labels', 'ner_tags', 'gold_entities'}), \
        '生成脚本不得按字段读取标注标签：%s' % sorted(consts & {'entities', 'labels'})
    assert 'reads_annotation_labels' in src
    # 排除机制必须委派给共用模块，而不是各写一套过滤（两处漂移就失去意义）
    assert 'annotation_guard' in src
    assert 'annotation_text_keys()' in src


def test_built_lexicon_declares_no_label_use():
    """已生成的词典若存在，必须带着无标注声明与语料规模元数据"""
    path = ROOT / 'data' / 'static' / 'role_lexicon.json'
    if not path.exists():
        return                                  # 词典是可选增强，缺失即退回内置表
    payload = json.loads(path.read_text(encoding='utf-8'))
    assert payload.get('reads_annotation_labels') is False
    assert payload.get('corpus_docs', 0) > 0
    assert payload.get('annotation_exclusion_fingerprints', 0) > 0
    # 产物随公开仓库分发，不得带着本机绝对路径
    for name in payload.get('exclusion_files') or []:
        assert '/' not in name and '\\' not in name and ':' not in name, name
    for key in ('organizations', 'persons', 'locations'):
        for name, row in (payload.get(key) or {}).items():
            assert isinstance(row, dict) and row.get('df', 0) >= 1
            assert 2 <= len(name) <= 20, name
            # 入库件只留词条与频次：上下文样例是新闻正文片段，不得随公开仓库分发
            assert 'examples' not in row, key
