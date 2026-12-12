# -*- coding: utf-8 -*-
"""留出集封存脚本的行为契约：封得住、验得出、改动会被发现。"""
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import seal_holdout  # noqa: E402


def make_records(count=25, groups=10):
    rows = []
    for i in range(count):
        rows.append({
            'doc_id': 'T-%03d' % (i + 1),
            'text': '这是第%d篇测试正文，缅甸国防军与若开军在掸邦北部交火，局势紧张升级。' % (i + 1) + '补' * (i % 7),
            'event_group_id': 'G%02d' % (i % groups + 1),
            'entities': {'locations': ['掸邦'], 'organizations': ['国防军'],
                         'persons': ['敏昂莱'], 'events': ['交火']},
        })
    return rows


def unmark(path):
    for item in Path(path).rglob('*'):
        if item.is_file():
            os.chmod(item, 0o666)


@pytest.fixture
def sealed(tmp_path):
    gold = tmp_path / 'ner标注_测试.json'
    gold.write_text(json.dumps(make_records(), ensure_ascii=False), encoding='utf-8')
    target = tmp_path / 'seal'
    manifest = seal_holdout.cmd_seal(type('A', (), {
        'gold': [str(gold)], 'seed': '42', 'note': 'unit', 'exclude_group': [],
        'dir': str(target)}))
    yield target, manifest, gold
    unmark(target)


def test_seal_writes_manifest_and_readonly_copy(sealed):
    target, manifest, _ = sealed
    partition = manifest['partition']
    assert (target / 'manifest.json').exists()
    assert partition['groups'] == 10
    assert partition['holdout_groups'], '留出组不应为空'
    assert partition['calibration_records'] + partition['holdout_records'] == partition['total_records']
    copies = list((target / 'sealed').glob('ner标注_测试.json'))
    assert copies and not os.access(copies[0], os.W_OK), '封存副本应为只读'


def test_resealing_same_day_overwrites_readonly_copy(sealed):
    """同一天重跑 seal 不得被自己设的只读位拦住

    真实场景：补采后一天内重封多次。副本故意只读，但重封是受控动作，
    应自动解除只读位再写，写完恢复只读。上一版在这里报 PermissionError。
    """
    target, _, gold = sealed
    gold.write_text(json.dumps(make_records(count=30, groups=12), ensure_ascii=False),
                    encoding='utf-8')
    again = seal_holdout.cmd_seal(type('A', (), {
        'gold': [str(gold)], 'seed': '42', 'note': 're-seal', 'exclude_group': [],
        'dir': str(target)}))
    assert again['partition']['groups'] == 12
    copies = list((target / 'sealed').glob('holdout_pool_*.json'))
    assert copies and not os.access(copies[0], os.W_OK), '重封后副本仍应为只读'
    verify = seal_holdout.cmd_verify(type('A', (), {'dir': str(target), 'seal': None}))
    assert verify['status'] == 'ok', verify


def test_manifest_does_not_leak_absolute_paths(tmp_path):
    """仓库是公开的：封存清单不得写进本机绝对路径或私密目录结构"""
    gold = tmp_path / 'ner标注_外部.json'
    gold.write_text(json.dumps(make_records(), ensure_ascii=False), encoding='utf-8')
    target = tmp_path / 'seal'
    seal_holdout.cmd_seal(type('A', (), {
        'gold': [str(gold)], 'seed': '42', 'note': '', 'exclude_group': [], 'dir': str(target)}))
    text = (target / 'manifest.json').read_text(encoding='utf-8')
    assert str(tmp_path) not in text, '清单不得包含仓库外绝对路径'
    assert 'C:\\' not in text and 'c:\\' not in text, text[:200]
    # 但真实路径得留在 sidecar 里，否则下次 verify 找不到原件（按 JSON 取值比，不要子串匹配转义后文本）
    side = json.loads((target / 'paths.local.json').read_text(encoding='utf-8'))
    assert Path(side['ner标注_外部.json']).samefile(gold)
    unmark(target)


def test_verify_ok_for_unannotated_pending_pool(tmp_path):
    """未返标的候选包：verify 不得报 drift

    真实场景：封了候选包但队友还没交标注，此时划分从未被冻结（assignment_sha256 为空），
    「算不出切分」是预期状态而不是篡改。上一版把两者混为一谈，给出假警报。
    """
    rows = make_records()
    for row in rows:
        row['entities'] = {'locations': [], 'organizations': [], 'persons': [], 'events': []}
    gold = tmp_path / '批次3候选语料.json'
    gold.write_text(json.dumps(rows, ensure_ascii=False), encoding='utf-8')
    target = tmp_path / 'seal'
    manifest = seal_holdout.cmd_seal(type('A', (), {
        'gold': [str(gold)], 'seed': '42', 'note': '', 'exclude_group': [],
        'dir': str(target), 'allow_pending': True}))
    assert manifest['partition']['status'] == 'pending_pool'
    assert manifest['partition']['assignment_sha256'] is None
    res = seal_holdout.cmd_verify(type('A', (), {'dir': str(target), 'seal': None}))
    assert res['status'] == 'ok', res
    unmark(target)


def test_verify_passes_when_untouched(sealed):
    target, _, _ = sealed
    result = seal_holdout.cmd_verify(type('A', (), {'dir': str(target), 'seal': None}))
    assert result['status'] == 'ok', result


def test_verify_detects_group_tampering(sealed):
    target, _, _ = sealed
    copy = target / 'sealed' / 'ner标注_测试.json'
    os.chmod(copy, 0o666)
    rows = json.loads(copy.read_text(encoding='utf-8'))
    for row in rows:
        row['event_group_id'] = 'G01'      # 把分组改成一组，留出划分规则即被破坏
    copy.write_text(json.dumps(rows, ensure_ascii=False), encoding='utf-8')
    result = seal_holdout.cmd_verify(type('A', (), {'dir': str(target), 'seal': None}))
    assert result['status'] == 'drift'
    assert not result['assignment_match']


def test_seal_can_exclude_contaminated_group(sealed):
    target, _, gold = sealed
    result = seal_holdout.cmd_seal(type('A', (), {
        'gold': [str(gold)], 'seed': '42', 'note': 'drop one group',
        'exclude_group': ['G01'], 'dir': str(target / 'again')}))
    assert result['partition']['groups'] == 9
    assert 'G01' not in result['partition']['holdout_groups']
    assert result['partition']['total_records'] == 25 - 3      # G01 占 3 条
    unmark(target / 'again')


def test_calibration_groups_never_enter_holdout_pool(tmp_path):
    """批次1 定位为校准集后，它的组与正文不得再出现在留出池里。"""
    cal = tmp_path / 'ner标注_批次1.json'
    cal.write_text(json.dumps(make_records(10, 5), ensure_ascii=False), encoding='utf-8')
    fresh = tmp_path / 'ner标注_批次2.json'
    rows = make_records(20, 8)
    for row in rows:
        row['event_group_id'] = 'H' + row['event_group_id']      # 新批用不同组号
        row['text'] = row['text'].replace('这是第', '新批第')          # 正文与校准集不重叠
    rows[0]['text'] = make_records(1, 5)[0]['text']              # 但首条正文与校准集重复
    fresh.write_text(json.dumps(rows, ensure_ascii=False), encoding='utf-8')
    target = tmp_path / 'seal2'
    manifest = seal_holdout.cmd_seal(type('A', (), {
        'gold': [str(fresh)], 'calibration_gold': [str(cal)], 'seed': '42',
        'note': 'batch1 as calibration', 'exclude_group': [], 'dir': str(target)}))
    assert manifest['calibration']['dropped_from_pool'] == 1     # 靠正文指纹剔除
    assert manifest['calibration']['groups'] == ['G01', 'G02', 'G03', 'G04', 'G05']
    assert not (set(manifest['partition']['holdout_groups']) & set(manifest['calibration']['groups']))
    assert (target / 'sealed' / cal.name).exists()
    result = seal_holdout.cmd_verify(type('A', (), {'dir': str(target), 'seal': None}))
    assert result['status'] == 'ok', result
    unmark(target)


def test_pending_seal_locks_calibration_only(tmp_path):
    """留出池还不够大时，先把校准集锁定；verify 不应误报漂移。"""
    cal = tmp_path / 'ner标注_批次1.json'
    cal.write_text(json.dumps(make_records(76, 42), ensure_ascii=False), encoding='utf-8')
    target = tmp_path / 'seal3'
    manifest = seal_holdout.cmd_seal(type('A', (), {
        'gold': [], 'calibration_gold': [str(cal)], 'seed': '42', 'note': '待新批',
        'exclude_group': [], 'dir': str(target), 'allow_pending': True}))
    assert manifest['partition']['status'] == 'pending_pool'
    assert manifest['calibration']['texts'] == 76        # 正文指纹全部入备案
    assert len(manifest['calibration']['groups']) == 42
    result = seal_holdout.cmd_verify(type('A', (), {'dir': str(target), 'seal': None}))
    assert result['status'] == 'ok', result
    unmark(target)


def test_pending_seal_without_flag_raises(tmp_path):
    cal = tmp_path / 'ner标注_批次1.json'
    cal.write_text(json.dumps(make_records(8, 6), ensure_ascii=False), encoding='utf-8')
    with pytest.raises(ValueError):
        seal_holdout.cmd_seal(type('A', (), {
            'gold': [], 'calibration_gold': [str(cal)], 'seed': '42', 'note': '',
            'exclude_group': [], 'dir': str(tmp_path / 'seal4'), 'allow_pending': False}))
