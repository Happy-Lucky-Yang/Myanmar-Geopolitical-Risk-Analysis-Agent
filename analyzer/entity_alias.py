"""中英文实体同义归一：把「敏昂莱」与「Min Aung Hlaing」、
「东盟（ASEAN）」与「ASEAN」折到同一个键，供评测比对与统计聚合使用。

背景：analyzer/evaluation.py 原先按 value.strip().casefold() 做精确集合匹配，
英文报道的系统输出是拉丁写法、人工金标准写中文，两边字面永不相等，
导致批次 1 里 38 条英文稿的事件/人名维度得分接近 0——那是匹配口径的问题，
不是标注质量问题。

别名表由 scripts/build_entity_aliases.py 从已审地名库与无标注语料生成，
不读任何标注文件，避免「把金标准烘进词典再拿同一批数据打分」的泄漏。
"""
import json
import re
import threading
from pathlib import Path
from typing import Dict, List, Optional

ALIAS_FILE = Path(__file__).resolve().parents[1] / 'data' / 'static' / 'entity_aliases.json'

_PAREN = re.compile(r'^(.*?)\s*[（(]\s*(.*?)\s*[)）]\s*$')
# 噪声字符必须同时包含 ASCII 撇号与排版撇号 ’：英文报道原文里两种写法混用，
# 只去其一会让 "People's Defense Force" 与 "People’s Defense Force" 归一成不同的键。
# 引号类同理，否则带引号的机构名永远对不上。
_NOISE = re.compile(r'[\s\u3000·.,;:!?\'"“”‘’()\[\]【】《》\-_/]+')
# spaCy 常把定冠词包进实体（"the Security Council"），而人工标注只写专名本身
_LEAD_ARTICLE = re.compile(r'^(?:the|a|an|this|these|those)\s+', re.IGNORECASE)
# 只剥**结尾**的所有格（"Mon State’s" → "Mon State"）。不能用全局 ['’]s\b，
# 那会把 "People’s Defense Force" 削成 "People Defense Force"，反而把现有命中弄坏。
_POSSESSIVE_TAIL = re.compile(r"(?:'s|’s)\s*$")
_EN_HONORIFIC = re.compile(
    r'^(?:senior general|general of the army|brigadier general|major general|general|'
    r'colonel|ambassador|prime minister|president|speaker|'
    r'u|daw|dr|mr|mrs|ms|prof|hon)\.?\s+', re.IGNORECASE)
_ZH_HONORIFIC = re.compile(
    r'^(?:缅甸国家|缅甸)?(?:代总统|总统|总理|代总理|主席|代主席|外长|总司令|副总统|副总理|'
    r'大将|上将|中将|将军|上将级|吴|杜)(?=[\u4e00-\u9fff]{2,})')

_lock = threading.Lock()
_cache: Dict[str, object] = {}


def _norm(text: str) -> str:
    return _NOISE.sub('', str(text or '')).casefold()


def _variants(value: str) -> List[str]:
    """拆全角/半角括注与敬称，候选写法按「越干净越优先」返回。

    顺序很关键：库内括注会把“缅甸国家总统吴敏昂莱”这类带头衔的长短语当成一个专名，
    假设先拿原串去查表，就会被这类噪声组抢走，反而比不上干净的写法。
    """
    raw = str(value or '').strip()
    if not raw:
        return []
    outs = [raw]
    m = _PAREN.match(raw)
    if m:
        outs = [g.strip() for g in m.groups() if g and g.strip()] + outs
    clean, whole = [], []
    for item in outs:
        whole.append(item)
        stripped = strip_title(item)
        if stripped and stripped != item:
            clean.append(stripped)
    return clean + whole


def strip_title(value: str) -> str:
    """去掉人名前的军职/敬称（英文 U/Daw/General，中文 吴/杜/总统/总司令等），
    以及被误包进实体的前导冠词与结尾所有格。"""
    text = str(value or '').strip()
    text = _EN_HONORIFIC.sub('', text)
    text = _ZH_HONORIFIC.sub('', text)
    prev = None
    while prev != text:                      # "the acting president" 一类需反复剥
        prev = text
        text = _LEAD_ARTICLE.sub('', text).strip()
        text = _POSSESSIVE_TAIL.sub('', text).strip()
    return text.strip()


def _index() -> Optional[Dict[str, str]]:
    """surface -> group id；别名表缺失时返回 None，调用方退回精确匹配"""
    if 'index' in _cache:
        return _cache['index']
    with _lock:
        if 'index' in _cache:
            return _cache['index']
        index: Dict[str, str] = {}
        fields_map: Dict[str, list] = {}
        try:
            payload = json.loads(ALIAS_FILE.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            payload = {}
        for pos, group in enumerate(payload.get('groups') or []):
            gid = '#%d' % pos
            fields_map[gid] = list(group.get('fields') or [])
            surfaces = [group.get('zh') or ''] + list(group.get('en') or [])
            for surface in surfaces:
                for variant in _variants(surface):
                    key = _norm(variant)
                    if len(key) >= 2 and key not in index:
                        index[key] = gid
        _cache['index'] = index
        _cache['fields'] = fields_map
    return index


def canonical_entity(value: str) -> str:
    """把一条实体写法归一成可比较的键。

    命中别名表时返回组号（中英文写法折到同一组）；未命中时返回去噪后的字面，
    与旧的 strip().casefold() 行为等价，因此接入评测后不会让原有对不上的项突然对上。
    """
    variants = _variants(value)
    if not variants:
        return ''
    index = _index()
    if index:
        for variant in variants:
            gid = index.get(_norm(variant))
            if gid:
                return gid
    return _norm(variants[0])


def alias_size() -> int:
    index = _index() or {}
    return len(index)


def alias_fields(value: str) -> set:
    """命中别名组时返回该组声明的字段集合；未命中或无声明时返回空集。

    用途：spaCy 小模型会把 ASEAN/UK 这类机构与国名标成 GPE/LOC，
    而别名表在人工核查时已经知道“东盟”属 organizations，拿它反过来纠正输出归类。
    """
    gid = canonical_entity(value)
    if not gid.startswith('#'):
        return set()
    if 'fields' not in _cache:
        return set()
    return set((_cache['fields'] or {}).get(gid) or ())


def reset_cache() -> None:
    """测试或重建别名表后清缓存"""
    with _lock:
        _cache.clear()
