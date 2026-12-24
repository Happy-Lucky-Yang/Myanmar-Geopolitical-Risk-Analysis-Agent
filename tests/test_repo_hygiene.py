# -*- coding: utf-8 -*-
"""仓库卫生守卫：被 git 跟踪的文件里不得出现本机用户目录或私密数据目录路径。

动机：本仓库是公开仓库，而运行数据、标注数据、封存清单都在项目外的私密目录里。
一旦某个脚本把绝对路径写死并提交，就会泄露本机用户名与目录结构；
`scripts/seal_holdout.py` 的清单脱敏与 `utils/annotation_guard.py` 都是为此而做，
但此前**没有任何测试守住这条线**，全靠人工记忆。

注意：测试自身不能出现被检查的字面路径，否则会变成自我命中——
用户名在运行时从环境推导，私密目录名用拼接构造。
"""
import getpass
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# 运行时推导，避免在本文件里落下字面路径。
# 注意：只拦“能定位到本机”的信息。曾经把“私密文件”这类泛指词也当线索，
# 结果 config.yaml / utils/config.py 里“私密目录不写入仓库”的正常注释全部误报，
# 反而把守卫逼成一个需要绕开的障碍。
_PRIVATE_HINTS = [
    getpass.getuser(),
    os.path.basename(os.path.expanduser('~')),
    '\u7f05\u7538\u5730\u7f18\u667a\u80fd\u5206\u6790',      # 项目私密目录名（仓库名是英文，不会撞）
]

_TEXT_SUFFIXES = {'.py', '.md', '.json', '.tsv', '.csv', '.html', '.js',
                  '.css', '.yaml', '.yml', '.ini', '.txt', '.cfg', '.template'}


def _tracked_files():
    """被跟踪 + 未被忽略的新文件。

    只查已跟踪文件的话，泄漏要等到 commit 后才会被发现；
    把 `-o --exclude-standard`（未跟踪且非 ignore）一并纳入，才能在提交前拦住。
    """
    try:
        proc = subprocess.run(['git', 'ls-files', '-z', '-co', '--exclude-standard'],
                              cwd=str(ROOT), capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    names = [n.decode('utf-8', 'replace') for n in proc.stdout.split(b'\x00') if n]
    return [n for n in names if Path(n).suffix.lower() in _TEXT_SUFFIXES]


def _read_text(path):
    """按内容选编码读。直接用 utf-8 读 UTF-16 文件会得到满屏 NUL 夹字的乱码，
    盘符与用户名被拆散，正则和关键词双双失配——曾经就是这样让一份
    PowerShell 重定向出来的终端快照从本守卫眼下溜走的（守卫假绿）。
    """
    raw = path.read_bytes()
    utf16 = raw[:2] in (b'\xff\xfe', b'\xfe\xff') or (len(raw) > 16 and raw.count(b'\x00') * 4 > len(raw))
    return raw.decode('utf-16' if utf16 else 'utf-8', errors='ignore')


def test_tracked_files_do_not_leak_local_paths():
    files = _tracked_files()
    if files is None:
        return                      # 无 git 环境（如交付包）时不判失败
    hints = [h for h in _PRIVATE_HINTS if h and len(h) >= 4]
    offenders = []
    for name in files:
        path = ROOT / name
        if not path.is_file():
            continue
        # 本项目自己的说明文档允许出现“私密目录”这种泛指词，
        # 真正要拦的是带用户名的绝对路径，所以只匹配盘符 + Users 形态。
        try:
            text = _read_text(path)
        except OSError:
            continue
        if re.search(r'[A-Za-z]:[\\/]+[Uu]sers[\\/]+\w+', text):
            offenders.append(name)
        elif any(h in text for h in hints):
            offenders.append(name)
    assert not offenders, '被跟踪文件含本机绝对路径/私密目录名：%s' % offenders[:5]


def test_utf16_payload_is_not_invisible_to_the_guard(tmp_path):
    """守住的必须是解码后的内容：构造一份 UTF-16 文本，确认路径仍能被识别。"""
    sep = chr(92)
    payload = ('D:' + sep + 'Users' + sep + 'someone' + sep + 'x.txt' + chr(10)).encode('utf-16')
    hit = tmp_path / 'dump.txt'
    hit.write_bytes(payload)
    assert _read_text(hit).count(chr(0)) == 0, 'UTF-16 应被解成无 NUL 文本'
    assert re.search(r'[A-Za-z]:[\\/]+[Uu]sers[\\/]+\w+', _read_text(hit))


def test_guard_itself_has_no_literal_private_path():
    """守卫自己也不能落下字面绝对路径，否则它一落地就违反了它检查的规则"""
    here = Path(__file__).read_text(encoding='utf-8')
    assert not re.search(r'[A-Za-z]:[\/]+[Uu]sers[\/]+\w+', here)
    assert getpass.getuser() not in here.split('"""')[-1], '代码区不得出现本机用户名'
