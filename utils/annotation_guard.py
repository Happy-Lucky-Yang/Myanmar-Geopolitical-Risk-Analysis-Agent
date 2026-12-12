# -*- coding: utf-8 -*-
"""utils.annotation_guard - 词典/别名表生成器共用的「标注正文排除」机制

为什么需要：所有无监督词典都从库内新闻正文学习，而队友交来的标注正文本身就来自同一批
爬取新闻。如果不把这些正文剔掉再学，就等于把待评分样本的内容烘进词典——留出集不再是
独立留出，验收分数失去意义。多个生成器各写一套过滤迟早会漂移，所以收敛到这里一处。

纪律：本模块只读标注与候选文件的**正文文本**，用于排除；绝不读取 entities/labels 等
标注标签，学习信号一律来自无标注语料。
"""
import json
import os
from pathlib import Path
from typing import Dict, Iterable, List, Set

from utils.config import get_data_paths

# 标注/候选文件的文件名模式（含队友交来的批次与技术侧导出的候选包）
ANNOTATION_GLOBS = (
    'ner标注_*.json', 'ner_gold_*.json', '批次2候选语料_*.json', '标注模板_*.json',
    '历史事件_批次*.json',
)
ANNOTATION_DIR_ENV = 'ANNOTATION_DIR'
# 正文最短过滤门槛：低于此长度不足以判定实体口径
MIN_BODY_LEN = 120


def text_key(text) -> str:
    """正文指纹：折叠空白 + 大小写归一，用于跨文件比对同一篇稿子。"""
    return ' '.join(str(text or '').split()).casefold()


def annotation_dirs() -> List[Path]:
    """标注数据可能存放的位置：环境变量优先，其次从 DATA_ROOT 推导，最后退回仓库内夹具。

    不在源码里写死本机绝对路径——仓库是公开的，写死会泄露用户名与私密目录结构。
    """
    out: List[Path] = []
    env = (os.environ.get(ANNOTATION_DIR_ENV) or '').strip()
    if env:
        out.append(Path(env))
    try:
        raw = Path(get_data_paths()['raw'])
        # DATA_ROOT 形如 …/私密文件/运行数据，标注数据与它同级
        out.append(raw.parent.parent / '标注数据')
        out.append(raw.parent / '标注数据')
    except Exception:  # noqa: BLE001 - 路径推导失败时仍有环境变量与仓库内兜底
        pass
    out.append(Path(__file__).resolve().parents[1] / 'data' / 'static' / 'ner_annotations')
    seen, kept = set(), []
    for p in out:
        if p.exists() and str(p) not in seen:
            seen.add(str(p))
            kept.append(p)
    return kept


def _iter_rows(payload):
    if isinstance(payload, dict):
        payload = payload.get('records') or payload.get('items') or []
    if isinstance(payload, list):
        for row in payload:
            if isinstance(row, dict):
                yield row


def annotation_text_keys() -> Set[str]:
    """所有标注与候选正文的指纹集合。缺目录时返回空集（调用方应自行告警）。"""
    keys: Set[str] = set()
    for base in annotation_dirs():
        for pattern in ANNOTATION_GLOBS:
            for path in sorted(base.glob('**/' + pattern)):
                try:
                    payload = json.loads(path.read_text(encoding='utf-8'))
                except (OSError, ValueError):
                    continue
                for row in _iter_rows(payload):
                    body = row.get('text') or row.get('content') or ''
                    if body:
                        keys.add(text_key(body))
    return keys


def annotation_file_names() -> List[str]:
    """参与排除的文件名（只给名字，绝对路径不入公开产物）。"""
    names = set()
    for base in annotation_dirs():
        for pattern in ANNOTATION_GLOBS:
            for path in base.glob('**/' + pattern):
                names.add(path.name)
    return sorted(names)


def body_of(row: Dict) -> str:
    """取一条新闻/标注记录的正文文本。"""
    if not isinstance(row, dict):
        return ''
    return str(row.get('content') or row.get('text') or '')


def learning_bodies(rows: Iterable[Dict], exclude: Set[str],
                     min_len: int = MIN_BODY_LEN,
                     require_cjk: bool = False) -> List[str]:
    """返回可用于学习的正文：够长、不在排除集内；可选要求含中文。"""
    import re
    out = []
    for row in rows:
        body = body_of(row).strip()
        if len(body) < min_len:
            continue
        if require_cjk and not re.search(r'[\u4e00-\u9fff]', body):
            continue
        if text_key(body) in exclude:
            continue
        out.append(body)
    return out
