# -*- coding: utf-8 -*-
"""utils.annotation_guard 的契约：排除机制本身要能被验证。

这个模块是两个词典生成器共用的防泄漏地基，一旦它静默失效（目录推导错、
glob 没命中、字段名变了），两侧都会把待评分正文学进词典而毫无声响。
"""
import json

from utils.annotation_guard import (
    annotation_file_names, annotation_text_keys, learning_bodies, text_key)


def make_tree(tmp_path, monkeypatch):
    """造一个假标注目录并接管路径发现，避免测试依赖真实私密数据"""
    base = tmp_path / '标注数据'
    (base / '批次1').mkdir(parents=True)
    (base / '批次1' / 'ner标注_批次9.json').write_text(json.dumps([
        {'text': '缅甸国防军与若开军在掸邦北部交火。' * 8},
        {'content': '敏昂莱在内比都出席典礼并发表讲话。' * 8},
    ], ensure_ascii=False), encoding='utf-8')
    (base / '批次2候选语料_x.json').write_text(json.dumps([
        {'text': '皎漂港深水项目施工进度通报。' * 10},
    ], ensure_ascii=False), encoding='utf-8')
    # 不该被当成标注的文件
    (base / '无关.json').write_text(json.dumps([{'text': '不应进入排除集的内容' * 10}]),
                                    encoding='utf-8')
    monkeypatch.setattr('utils.annotation_guard.annotation_dirs', lambda: [base])
    return base


def test_text_key_collapses_whitespace_and_case():
    assert text_key('  Myanmar  Coup ') == text_key('myanmar coup')


def test_collects_bodies_from_both_text_and_content_fields(tmp_path, monkeypatch):
    make_tree(tmp_path, monkeypatch)
    keys = annotation_text_keys()
    assert len(keys) == 3, keys
    assert text_key('缅甸国防军与若开军在掸邦北部交火。' * 8) in keys
    assert text_key('敏昂莱在内比都出席典礼并发表讲话。' * 8) in keys


def test_file_names_have_no_path_separators(tmp_path, monkeypatch):
    """文件名单独存进公开产物，绝不能带绝对路径"""
    make_tree(tmp_path, monkeypatch)
    names = annotation_file_names()
    assert 'ner标注_批次9.json' in names
    for name in names:
        assert not any(sep in name for sep in ('/', '\\', ':'))


def test_learning_bodies_excludes_annotation_and_short_texts(tmp_path, monkeypatch):
    make_tree(tmp_path, monkeypatch)
    excluded = annotation_text_keys()
    rows = [
        {'content': '缅甸国防军与若开军在掸邦北部交火。' * 8},        # 标注正文，要剔
        {'content': '皎漂港深水项目施工进度通报。' * 10},              # 候选正文，要剔
        {'content': '这是一段完全没有出现在标注里的足够长度的新闻正文。' * 6},
        {'content': '太短。'},
    ]
    kept = learning_bodies(rows, excluded)
    assert len(kept) == 1, kept
    assert '皎漂港' not in kept[0] and '国防军' not in kept[0]


def test_learning_bodies_can_require_cjk(tmp_path, monkeypatch):
    make_tree(tmp_path, monkeypatch)
    rows = [{'content': 'Pure English body text long enough to pass the size gate. ' * 3},
            {'content': '这段中文正文足够长可以进入学习语料集合。' * 6}]
    assert len(learning_bodies(rows, set(), require_cjk=True)) == 1


def test_missing_dir_yields_empty_exclusion_without_crash(tmp_path, monkeypatch):
    monkeypatch.setattr('utils.annotation_guard.annotation_dirs',
                        lambda: [tmp_path / '不存在的目录'])
    assert annotation_text_keys() == set()
    assert annotation_file_names() == []
