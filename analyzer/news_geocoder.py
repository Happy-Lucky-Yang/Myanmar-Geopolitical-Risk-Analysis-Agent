"""新闻地名 geocoding（实验层）：NER 地名 → gazetteer 反查 → 高置信唯一命中才落点。

红线（与 spatial_analysis.locate_event 的不变量一致）：
- 只消费 NER 已产出的 entities.locations，不扫描正文任意地名（提及≠事件发生地）；
- 国家级地名（缅甸/中国/泰国等）不落点——无定位价值且会系统性偏置；
- 多候选时省级(L1)优先；仍命中多个不同条目 → ambiguous，不落点（宁缺勿错）；
- 输出语义是"新闻提及地点（实验）"，前端为独立图层，不与 GDELT 事件图层混算；
- 只读派生：不修改新闻原始记录，每次按窗口实时计算。
"""
import json
import logging
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

logger = logging.getLogger(__name__)

ALGORITHM_VERSION = 'news-geocoder-v1'
GAZETTEER_PATH = Path(__file__).resolve().parents[1] / 'data' / 'static' / 'gazetteer.json'

# 国家级/国际组织黑名单（规范化后小写比对）：提及这些不构成缅甸境内定位
COUNTRY_BLOCKLIST = {
    '缅甸', '缅甸联邦', '中国', '泰国', '印度', '美国', '孟加拉', '孟加拉国', '老挝',
    '越南', '柬埔寨', '马来西亚', '巴基斯坦', '日本', '韩国', '俄罗斯', '英国', '法国',
    '德国', '澳大利亚', '印尼', '印度尼西亚', '新加坡', '尼泊尔', '不丹', '东盟', '联合国',
    'myanmar', 'burma', 'china', 'thailand', 'india', 'us', 'usa', 'united states',
    'bangladesh', 'laos', 'vietnam', 'cambodia', 'malaysia', 'pakistan', 'japan',
    'korea', 'russia', 'uk', 'united kingdom', 'france', 'germany', 'australia',
    'indonesia', 'singapore', 'nepal', 'bhutan', 'asean', 'un', 'united nations',
    'washington', 'beijing', 'bangkok', 'new delhi', 'delhi',
}

_SUFFIX_EN = (' state', ' region', ' division', ' province', ' city', ' district',
              ' township', ' zone', ' prefecture')
_SUFFIX_ZH = ('省', '邦', '市', '县', '区', '特区')


def normalize(name):
    """规范化地名：NFKC、去首尾标点、压缩空白、英文转小写。"""
    if not isinstance(name, str):
        return ''
    s = unicodedata.normalize('NFKC', name).strip().strip(' .,\'"·-—()（）')
    s = re.sub(r'\s+', ' ', s)
    return s.lower()


def strip_suffix(norm):
    """去行政后缀（英文 state/region/…，中文 省/邦/…），返回候选形式列表。"""
    forms = [norm]
    low = norm.lower()
    for suf in _SUFFIX_EN:
        if low.endswith(suf) and len(low) > len(suf) + 2:
            forms.append(low[:-len(suf)].strip())
            break
    for suf in _SUFFIX_ZH:
        if norm.endswith(suf) and len(norm) > len(suf):
            forms.append(norm[:-len(suf)])
            break
    return forms


@lru_cache(maxsize=1)
def _index():
    """gazetteer → {规范化别名: [entry,...]}；文件缺失返回空索引。"""
    try:
        doc = json.loads(GAZETTEER_PATH.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        logger.warning('[geocoder] gazetteer 不可用: %s', exc)
        return {'version': 'missing'}, {}
    lookup = {}
    for entry in doc.get('entries', []):
        keys = {normalize(entry.get('name_en', '')), normalize(entry.get('name_zh', ''))}
        keys |= {normalize(a) for a in entry.get('aliases', [])}
        for k in keys:
            if k:
                lookup.setdefault(k, []).append(entry)
    return doc, lookup


def match(name):
    """单个地名 → 匹配结果。status: located/country_level/ambiguous/no_match/empty"""
    n = normalize(name)
    if not n:
        return {'status': 'empty'}
    if n in COUNTRY_BLOCKLIST:
        return {'status': 'country_level', 'name': name}
    doc, lookup = _index()
    cands = []
    for form in strip_suffix(n):
        cands = lookup.get(form)
        if cands:
            break
    if not cands:
        return {'status': 'no_match', 'name': name}
    if len(cands) > 1:
        l1 = [c for c in cands if c.get('level') == 1]
        if len({c['id'] for c in l1}) == 1:
            cands = l1[:1]
        else:
            # 多个 L2 同名（如仰光四分区）：中文名唯一则视为同一地点，取排序首个保证确定性
            uniq_zh = {(c.get('name_zh') or c.get('name_en')) for c in cands}
            if len(uniq_zh) == 1:
                cands = [sorted(cands, key=lambda c: c['id'])[0]]
            else:
                return {'status': 'ambiguous', 'name': name,
                        'candidates': [c['id'] for c in cands[:6]]}
    e = cands[0]
    return {'status': 'located', 'name': name,
            'entry': {'id': e['id'], 'level': e['level'], 'name_en': e.get('name_en'),
                      'name_zh': e.get('name_zh'), 'lat': e['lat'], 'lon': e['lon']}}


def geocode_news_list(rows, limit_points=300):
    """对一批新闻记录做地名 geocoding。返回 {points, stats, algorithm_version}。

    points 为"新闻提及地点"，不是事件发生地；每条新闻最多贡献一个点
    （仅当全部命中地名指向唯一行政区时才落点）。
    """
    points = []
    stats = {'total': 0, 'with_locations': 0, 'located': 0, 'ambiguous': 0,
             'country_only': 0, 'no_match': 0}
    for row in rows:
        if not isinstance(row, dict):
            continue
        stats['total'] += 1
        ent = row.get('entities')
        if isinstance(ent, str):
            try:
                ent = json.loads(ent)
            except ValueError:
                ent = None
        locs = (ent or {}).get('locations') or []
        if not locs:
            continue
        stats['with_locations'] += 1
        hits, ambiguous, country_only = {}, False, True
        for loc in locs[:10]:
            m = match(loc)
            if m['status'] == 'located':
                country_only = False
                hits[m['entry']['id']] = (loc, m['entry'])
            elif m['status'] == 'ambiguous':
                country_only = False
                ambiguous = True
            elif m['status'] != 'country_level':
                country_only = False
        if len(hits) == 1 and not ambiguous:
            loc, e = next(iter(hits.values()))
            points.append({
                'lat': e['lat'], 'lon': e['lon'], 'level': e['level'],
                'matched_text': loc, 'matched_name': e.get('name_zh') or e.get('name_en'),
                'region_id': e['id'],
                'title': str(row.get('title', ''))[:120],
                'source': row.get('source', ''),
                'date': str(row.get('published_at') or row.get('pub_time') or '')[:10],
                'url': row.get('url', ''),
            })
            stats['located'] += 1
        elif ambiguous or len(hits) > 1:
            stats['ambiguous'] += 1
        elif country_only:
            stats['country_only'] += 1
        else:
            stats['no_match'] += 1
    return {'points': points[:limit_points], 'stats': stats,
            'algorithm_version': ALGORITHM_VERSION,
            'semantic': '新闻提及地点（实验），不是事件发生地；国家级提及与多地名新闻不落点',
            'gazetteer_version': _index()[0].get('version', 'missing')}
