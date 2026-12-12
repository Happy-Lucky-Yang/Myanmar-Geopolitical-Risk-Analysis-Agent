# -*- coding: utf-8 -*-
"""留出集封存：把"哪些事件组属于留出集"钉死成清单，防止边调词典边看成绩。

背景：验收脚本按 event_group_id + 固定 seed 做校准/留出切分，同一份标注随时能重算，
所以"封存"不是藏文件，而是把当时的分组结果与文件哈希记下来——之后再改动这些正文或
用它调参，verify 就会报漂移。

用法：
    python scripts/seal_holdout.py seal --gold ner标注_批次1.json [更多标注.json]
    python scripts/seal_holdout.py verify
    python scripts/seal_holdout.py status
产物（storage/annotation_seal/）：
    manifest.json           最近一次封存清单（分组、哈希、门槛状态）
    manifest_YYYYMMDD.json  历史留存
    sealed/<原文件名>       封存副本（置只读）
"""
import argparse
import hashlib
import json
import os
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.evaluate_acceptance import grouped_partition  # noqa: E402
from utils.data_contract import utc_now  # noqa: E402

DEFAULT_DIR = ROOT / 'storage' / 'annotation_seal'
MIN_HOLDOUT_TEXTS = 50      # 与 evaluate_acceptance 的 eligible 门槛保持一致


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _public_path(path: Path) -> str:
    """仓库外的绝对路径不写进清单：本仓是公开的，绝对路径会泄露本机用户名与私密目录结构。

    真实路径另存 paths.local.json（已 gitignore），verify 优先读它；
    换机器没有该文件时退回按文件名在封存目录里比对，不影响哈希校验。
    """
    try:
        return str(path.resolve().relative_to(ROOT)).replace('\\', '/')
    except ValueError:
        return '<外部目录>/' + path.name


def _sidecar(target: Path) -> Path:
    return target / 'paths.local.json'


def _record_paths(target: Path, mapping: dict) -> None:
    path = _sidecar(target)
    merged = {}
    if path.exists():
        try:
            merged = json.loads(path.read_text(encoding='utf-8'))
        except ValueError:
            merged = {}
    merged.update(mapping)
    path.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding='utf-8')


def _lookup_paths(target: Path) -> dict:
    path = _sidecar(target)
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except ValueError:
        return {}


def _write_readonly(path: Path, data: bytes) -> None:
    """写一份只读副本；目标已存在时先解除只读位。

    封存副本故意置为 0o444 以拦误改，但同一天重跑 seal 会撞上自己设的只读位；
    重封是人工发起的受控动作，manifest 里的 sealed_at 与当日快照构成审计链。
    """
    if path.exists():
        os.chmod(path, 0o644)
    path.write_bytes(data)
    os.chmod(path, 0o444)


def load_records(path: Path):
    rows = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(rows, list) or not rows:
        raise ValueError('%s 不是非空数组' % path.name)
    out = []
    for index, row in enumerate(rows):
        item = dict(row)
        item.setdefault('event_group_id', None)
        item['_source_file'] = path.name
        item['_source_index'] = index
        out.append(item)
    return out


def build_partition(records, seed):
    """复用验收脚本的切分规则，保证封存清单与实际评测口径完全一致。"""
    hold_idx, info_h = grouped_partition(records, 'holdout', seed)
    cal_idx, _ = grouped_partition(records, 'calibration', seed)
    hold_groups = sorted({str(r['event_group_id']).strip() for r in [records[i] for i in hold_idx]})
    texts = lambda idx: len({' '.join(records[i]['text'].split()).casefold() for i in idx})  # noqa: E731
    return {
        'seed': seed,
        'assignment_sha256': info_h['assignment_sha256'],
        'total_records': len(records),
        'groups': info_h['groups'],
        'holdout_groups': hold_groups,
        'holdout_records': len(hold_idx),
        'holdout_unique_texts': texts(hold_idx),
        'calibration_records': len(cal_idx),
        'threshold_met': texts(hold_idx) >= MIN_HOLDOUT_TEXTS,
    }


def _resolve(name):
    path = Path(name)
    return path if path.is_absolute() else ROOT / path


def _tkey(text):
    return ' '.join(str(text or '').split()).casefold()


def _calibration_block(paths):
    """读校准集：返回文件清单 + 不得进入留出池的组号与正文指纹 + 真实路径表。

    清单里的 live_path 是脱敏的，真实路径单独走 sidecar，不进公开仓库。
    """
    files, groups, texts, real = [], set(), set(), {}
    for path in paths:
        if not path.exists():
            raise SystemExit('校准集文件不存在：%s' % path)
        rows = json.loads(path.read_text(encoding='utf-8'))
        files.append({'name': path.name, 'live_path': _public_path(path), 'role': 'calibration',
                      'sha256': sha256_file(path), 'records': len(rows)})
        real[path.name] = str(path)
        for row in rows:
            group = str(row.get('event_group_id') or '').strip()
            if group:
                groups.add(group)
            texts.add(_tkey(row.get('text')))
    return files, groups, texts, real


def _manifest_body(args, files, cal_files, cal_groups, cal_texts, dropped, partition):
    """封存清单正文：谁被锁定、怎么划分、不得做什么"""
    return {
        'sealed_at': utc_now().isoformat(),
        'note': args.note or '',
        'files': files + cal_files,
        'partition': partition,
        'calibration': {'groups': sorted(cal_groups), 'texts': len(cal_texts),
                        'dropped_from_pool': dropped,
                        'excluded_groups': list(getattr(args, 'exclude_group', None) or [])},
        'rule': ('留出池 = --gold 里的标注，剔除 --calibration-gold 已用过的组与正文后，'
                 '按 event_group_id + seed 取 1/5 组作为留出集；切分规则与 '
                 'scripts/evaluate_acceptance.py::grouped_partition 同源，封存后这些组不得用于调词典、改词表或调参数。'),
        'forbidden_actions': ['向 analyzer/ner.py 词典补这些组的实体', '修改 sealed/ 下的正文或实体',
                              '把 calibration 文件的组再放回留出池'],
    }


def cmd_seal(args):
    target = Path(args.dir)
    sealed_dir = target / 'sealed'
    sealed_dir.mkdir(parents=True, exist_ok=True)
    records, files, sources = [], [], {}
    for name in args.gold or []:
        path = _resolve(name)
        if not path.exists():
            raise SystemExit('标注文件不存在：%s' % path)
        rows = json.loads(path.read_text(encoding='utf-8'))
        files.append({'name': path.name, 'live_path': _public_path(path), 'role': 'holdout_pool',
                      'sha256': sha256_file(path), 'records': len(rows)})
        sources[path.name] = path
        records.extend(load_records(path))

    # 校准集：这些组/正文已经用来定词典与词表，永久不得再充当留出样本
    cal_files, cal_groups, cal_texts, cal_real = _calibration_block(
        [_resolve(n) for n in getattr(args, 'calibration_gold', None) or []])
    for name, real in cal_real.items():
        sources[name] = Path(real)
    before = len(records)
    records = [r for r in records
               if str(r.get('event_group_id') or '').strip() not in cal_groups
               and _tkey(r.get('text')) not in cal_texts]
    dropped = before - len(records)
    for name in args.exclude_group or []:
        records = [r for r in records if str(r.get('event_group_id') or '').strip() != name]

    # 未返标的候选包（entities 全空）本来就不能划分留出集，
    # 提前给出可读原因，而不是抛评测内部的格式校验错
    annotated = sum(1 for r in records
                    if isinstance(r.get('entities'), dict) and any(r['entities'].values()))
    if records and not annotated and getattr(args, 'allow_pending', False):
        partition = {'status': 'pending_pool', 'reason': '留出池文件尚无人工标注（entities 全空），'
                     '返标后重跑 seal 即可划分', 'seed': args.seed, 'assignment_sha256': None,
                     'total_records': len(records), 'groups': 0, 'holdout_groups': [],
                     'holdout_records': 0, 'holdout_unique_texts': 0, 'calibration_records': 0,
                     'threshold_met': False}
    else:
        try:
            partition = build_partition(records, args.seed)
        except ValueError as exc:
            if not getattr(args, 'allow_pending', False):
                raise
            # 留出池还不够大（新批还没返标），先把校准集锁定下来备案
            partition = {'status': 'pending_pool', 'reason': str(exc), 'seed': args.seed,
                         'assignment_sha256': None, 'total_records': len(records), 'groups': 0,
                         'holdout_groups': [], 'holdout_records': 0, 'holdout_unique_texts': 0,
                         'calibration_records': 0, 'threshold_met': False}
    manifest = _manifest_body(args, files, cal_files, cal_groups, cal_texts,
                              dropped, partition)
    for row in records:
        row.pop('_source_file', None)
        row.pop('_source_index', None)
    payload = json.dumps(records, ensure_ascii=False, indent=2)
    frozen = sealed_dir / ('holdout_pool_%s.json' % datetime.now().strftime('%Y%m%d'))
    _write_readonly(frozen, payload.encode('utf-8'))
    for item in manifest['files']:
        _write_readonly(sealed_dir / item['name'], sources[item['name']].read_bytes())

    stamp = target / ('manifest_%s.json' % datetime.now().strftime('%Y%m%d'))
    # 真实绝对路径只写本地 sidecar（已 gitignore），不随公开清单分发
    _record_paths(target, {name: str(p) for name, p in sources.items()})
    (target / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    stamp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    return manifest


def cmd_verify(args):
    target = Path(args.dir)
    manifest_path = Path(args.seal) if args.seal else target / 'manifest.json'
    if not manifest_path.exists():
        raise SystemExit('没有找到封存清单：%s（先跑 seal）' % manifest_path)
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    known = _lookup_paths(target)
    problems = []
    for item in manifest['files']:
        sealed = target / 'sealed' / item['name']
        if not sealed.exists():
            problems.append('封存副本缺失：%s' % sealed)
            continue
        # 清单里的 live_path 是脱敏过的，真实路径从 sidecar 取；没有 sidecar 时用封存副本自身比对
        live = Path(known[item['name']]) if item['name'] in known \
            else Path(item.get('live_path') or (ROOT / item['name']))
        if not live.exists():
            live = sealed
        if sha256_file(live) != item['sha256']:
            problems.append('原文件在封存后被改动：%s（哈希不一致）' % item['name'])
    if problems:
        return {'status': 'drift', 'problems': problems, 'partition': manifest['partition']}
    cal_texts = {_tkey(row.get('text')) for item in manifest['files'] if item.get('role') == 'calibration'
                 for row in json.loads((target / 'sealed' / item['name']).read_text(encoding='utf-8'))}
    cal_groups = {str(row.get('event_group_id') or '').strip()
                  for item in manifest['files'] if item.get('role') == 'calibration'
                  for row in json.loads((target / 'sealed' / item['name']).read_text(encoding='utf-8'))}
    cal_groups.discard('')
    records = []
    for item in manifest['files']:
        if item.get('role') != 'holdout_pool':
            continue
        for row in json.loads((target / 'sealed' / item['name']).read_text(encoding='utf-8')):
            if str(row.get('event_group_id') or '').strip() in cal_groups or _tkey(row.get('text')) in cal_texts:
                continue
            if str(row.get('event_group_id') or '').strip() in set(
                    manifest.get('calibration', {}).get('excluded_groups') or []):
                continue
            records.append(row)
    if not records:
        if manifest['partition'].get('status') == 'pending_pool':
            return {'status': 'ok', 'assignment_match': True,
                    'sealed_partition': manifest['partition'], 'current_partition': None,
                    'problems': [], 'note': '当前只锁定了校准集，留出池待新批返标后重跑 seal'}
        return {'status': 'drift', 'assignment_match': False,
                'sealed_partition': manifest['partition'], 'current_partition': None,
                'problems': ['剔除校准集后留出池为空，无法复现切分']}
    if not manifest['partition'].get('assignment_sha256'):
        # 封存时就没冻结划分（池未返标）：没有基准可比对，无论重算结果如何都不算漂移
        try:
            preview = build_partition(records, manifest['partition']['seed'])
        except ValueError:
            preview = None
        return {'status': 'ok', 'assignment_match': True,
                'sealed_partition': manifest['partition'], 'current_partition': preview,
                'problems': [],
                'note': '划分尚未冻结（留出池未返标）；返标后重跑 seal 才会真正锁定留出集'}
    try:
        partition = build_partition(records, manifest['partition']['seed'])
    except ValueError as exc:
        # 已冻结过划分却算不回来：副本被改到切分规则跑不通（组数不足、跳组等）
        return {'status': 'drift', 'assignment_match': False,
                'sealed_partition': manifest['partition'], 'current_partition': None,
                'problems': ['封存副本已无法按原规则切分：%s' % exc]}
    same = partition['assignment_sha256'] == manifest['partition']['assignment_sha256']
    return {'status': 'ok' if same else 'drift',
            'assignment_match': same,
            'sealed_partition': manifest['partition'], 'current_partition': partition,
            'problems': [] if same else ['分组结果与封存清单不一致（组数或组号有变化）']}


def cmd_status(args):
    manifest_path = Path(args.dir) / 'manifest.json'
    if not manifest_path.exists():
        return {'status': 'not_sealed', 'hint': '还没有封存过，跑 seal'}
    return json.loads(manifest_path.read_text(encoding='utf-8'))


def build_parser():
    p = argparse.ArgumentParser(description='NER 留出集封存与漂移校验')
    p.add_argument('mode', choices=['seal', 'verify', 'status'])
    p.add_argument('--gold', nargs='*', help='留出池标注 json（需含 event_group_id）')
    p.add_argument('--calibration-gold', nargs='*', dest='calibration_gold', default=[],
                   help='已用作调参/调词典的标注，其组与正文会从留出池剔除并进清单备案')
    p.add_argument('--seed', default='42')
    p.add_argument('--note', default='')
    p.add_argument('--exclude-group', nargs='*', default=[], help='把指定事件组剔出封存池')
    p.add_argument('--dir', default=str(DEFAULT_DIR))
    p.add_argument('--allow-pending', action='store_true', dest='allow_pending',
                   help='留出池不够切分时，仅先锁定校准集文件与组号')
    p.add_argument('--seal', help='指定 manifest.json 路径（verify 用）')
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.mode == 'seal':
        if not args.gold and not args.calibration_gold:
            raise SystemExit('seal 需要 --gold 或 --calibration-gold 至少指定一份标注文件')
        result = cmd_seal(args)
    elif args.mode == 'verify':
        result = cmd_verify(args)
    else:
        result = cmd_status(args)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get('status') != 'drift' else 2


if __name__ == '__main__':
    raise SystemExit(main())
