"""生成地名库 data/static/gazetteer.json（GADM L1/L2 + 中英别名 + 现代拼写）。

用途：新闻地名 geocoding（analyzer/news_geocoder.py）的反查词典。
中文译名与现代拼写别名为机器整理初稿；县级中文译名已于 2026-12-02 经队友人工核查，
更正结果见 REVIEWED_ZH_OVERRIDES（现代拼写别名仍未经人工核查）。
只收录缅甸境内省级/县级地名；国家级地名（缅甸/中国/泰国等）由 geocoder 黑名单排除。
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding='utf-8')

from data.admin_boundaries import load_boundaries, PROVINCE_EN2CN  # noqa: E402
from shapely.geometry import shape  # noqa: E402

# GADM 旧拼写 → 新闻常用现代拼写 + 常见中文译名（机器整理初稿，待人工核查）
L2_ZH_AND_MODERN = {
    'Bassein': ('勃生', ['Pathein']), 'Bawlake': ('包拉克', []), 'Bhamo': ('八莫', []),
    'Buthidaung': ('布迪当', []), 'Dawei': ('土瓦', []), 'Hinthada': ('兴实达', []),
    'Hkamti': ('坎迪', ['Hkamti', 'Hamti']), 'Hpa-an': ('帕安', ['Hpa-An', 'Paan']),
    'Kalemyo': ('卡莱', ['Kale', 'Kalay']), 'Katha': ('杰沙', []), 'Kawkareik': ('高加力', []),
    'Kawthoung': ('高当', []), 'Kengtung': ('景栋', ['Kyaingtong']), 'Kunlong': ('昆龙', []),
    'Kyaukme': ('皎梅', []), 'Kyaukse': ('皎克西', []), 'Kyaunkpyu': ('皎漂', ['Kyaukpyu']),
    'Lasho': ('腊戍', ['Lashio']), 'Lauking': ('老街', ['Laukai', 'Laukkai']),
    'Loikaw': ('垒固', []), 'Loilen': ('莱林', ['Loilen', 'Laihka']),
    'MagweMinbu': ('马圭', ['Magway', 'Magwe']), 'Mandalay': ('曼德勒', []),
    'Maubin': ('茂宾', []), 'Maungtaw': ('孟都', ['Maungdaw']),
    'Mawlamyine': ('毛淡棉', ['Moulmein']), 'Mawleik': ('毛莱', ['Mawlaik']),
    'Meiktila': ('密铁拉', []), 'Mergui': ('丹老', ['Myeik']), 'Minbu': ('敏巫', []),
    'Mindat': ('敏达', []), 'Mongphat': ('孟帕亚', []), 'Mongsat': ('孟萨', []),
    'Monywa': ('蒙育瓦', []), 'Muse': ('木姐', []), 'Myawady': ('妙瓦底', ['Myawaddy']),
    'Myingyan': ('敏建', ['Myingyan']), 'Myitkyina': ('密支那', []),
    'Myoungmya': ('苗米亚', ['Myaungmya']), 'Naypyitaw': ('内比都', ['Naypyidaw', 'Nay Pyi Taw']),
    'Pakokku': ('帕科库', []), 'Palam': ('帕兰', []), 'Pegu': ('勃固', ['Bago']),
    'Pharpon': ('帕蓬', ['Pharpon']), 'Putao': ('葡萄', []), 'Pyay': ('卑谬', ['Prome', 'Pyay']),
    'Pyin-Oo-Lwin': ('彬乌伦', ['Pyin Oo Lwin', 'Maymyo']), 'Sagaing': ('实皆', []),
    'Shwebo': ('瑞波', []), 'Sittwe': ('实兑', ['Akyab']), 'Tamu': ('达木', []),
    'Tarchilaik': ('大其力', ['Tachileik', 'Tachilek']), 'Taunggye': ('东枝', ['Taunggyi']),
    'Taungoo': ('东吁', ['Toungoo']), 'Thandwe': ('丹兑', ['Sandoway']),
    'Thaton': ('萨通', []), 'Thayarwady': ('沙耶瓦底', ['Tharrawaddy']),
    'Thayetmyo': ('代德', ['Thayet']), 'Yamethin': ('耶梅丁', []),
    'Yangon-E': ('仰光', ['Yangon', 'Rangoon']), 'Yangon-N': ('仰光', ['Yangon', 'Rangoon']),
    'Yangon-S': ('仰光', ['Yangon', 'Rangoon']), 'Yangon-W': ('仰光', ['Yangon', 'Rangoon']),
}

# 人工核查结果（2026-12-02，队友核查《缅甸地名译名核查表_已核查.docx》）：
# GADM 旧名 → (核定中文译名, 核查意见带来的补充别名)。
# 旧译名保留为别名，避免已入库的历史新闻匹配回退。
REVIEWED_ZH_OVERRIDES = {
    'Maubin': ('马乌宾', []), 'Myoungmya': ('渺弥亚', []), 'Pharpon': ('壁磅', []),
    'Thaton': ('直通', []), 'Mawleik': ('茂叻', []), 'Shwebo': ('瑞保', []),
    'Tamu': ('达武', ['德穆']), 'Kunlong': ('滚弄', []), 'Loilen': ('垒林', []),
    'Yamethin': ('央米丁', []), 'Pakokku': ('木各具', []), 'Thayetmyo': ('德耶谬', []),
    'Kalemyo': ('卡莱', ['吉灵庙']),  # 核查意见：√（地图作吉灵庙）
}

# L1 中文简称（去行政后缀）
L1_ZH_SHORT = {
    '仰光省': '仰光', '曼德勒省': '曼德勒', '勃固省': '勃固', '马圭省': '马圭',
    '实皆省': '实皆', '伊洛瓦底省': '伊洛瓦底', '德林达依省': '德林达依',
    '掸邦': '掸', '克钦邦': '克钦', '克伦邦': '克伦', '钦邦': '钦',
    '克耶邦': '克耶', '孟邦': '孟', '若开邦': '若开', '内比都': '内比都',
}


def _split_variants(value):
    """GADM VARNAME/NL_NAME 用 | 、逗号或斜杠分隔；过滤 NA 与纯符号项。"""
    if not value or not isinstance(value, str):
        return []
    parts = []
    for chunk in value.replace('/', '|').replace(',', '|').split('|'):
        v = chunk.strip(' .\'"-')
        if v and v.upper() not in ('NA', 'N/A', 'NULL', 'NONE') and len(v) > 1:
            parts.append(v)
    return parts


def _entry(feature, level):
    from shapely.ops import unary_union
    geom = shape(feature['geometry'])
    if not geom.is_valid:
        from shapely import make_valid
        geom = make_valid(geom)
    if isinstance(geom, (list, tuple)):
        geom = unary_union(geom)
    pt = geom.representative_point()
    props = feature['properties']
    name_en = props.get(f'NAME_{level}', '')
    gid = props.get(f'GID_{level}', '')
    aliases = set()
    aliases.update(_split_variants(props.get(f'VARNAME_{level}')))
    nl = props.get(f'NL_NAME_{level}')
    if nl and isinstance(nl, str):
        aliases.update(_split_variants(nl))
    parent = (props.get('GID_2') if level == 3
              else props.get('GID_1') if level == 2 else None)
    entry = {'id': gid, 'level': level, 'name_en': name_en,
             'lat': round(pt.y, 5), 'lon': round(pt.x, 5),
             'parent': parent}
    if level == 3:
        # 镇区中文译名尚未迳行核查，不给机器初稿；沿用 2026-12-02 那套人工流程
        entry['name_zh'] = ''
        entry['needs_review'] = True
        aliases.discard(name_en)
        entry['aliases'] = sorted(a for a in aliases if a)
        return entry
    if level == 1:
        zh = PROVINCE_EN2CN.get(name_en, '')
        entry['name_zh'] = zh
        if zh:
            aliases.add(zh)
            short = L1_ZH_SHORT.get(zh)
            if short:
                aliases.add(short)
        entry['needs_review'] = False
    else:
        zh, modern = L2_ZH_AND_MODERN.get(name_en, ('', []))
        aliases.update(modern)
        reviewed = REVIEWED_ZH_OVERRIDES.get(name_en)
        if reviewed:
            corrected, extra_aliases = reviewed
            if zh and zh != corrected:
                aliases.add(zh)
            zh = corrected
            aliases.update(extra_aliases)
        entry['name_zh'] = zh
        if zh:
            aliases.add(zh)
        entry['needs_review'] = False  # 63 条县级译名已人工核查；现代拼写别名仍为机器整理
    aliases.discard(name_en)
    entry['aliases'] = sorted(a for a in aliases if a)
    return entry


def main():
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--l3', action='store_true',
                    help='额外收录 GADM 第三级镇区（仅英文名，中文译名待人工核查）')
    args = ap.parse_args()

    entries = []
    for feat in load_boundaries(1)['features']:
        entries.append(_entry(feat, 1))
    for feat in load_boundaries(2)['features']:
        entries.append(_entry(feat, 2))
    if args.l3:
        entries.extend(_entry(feat, 3) for feat in load_boundaries(3)['features'])
    version = 'gazetteer-v3' if args.l3 else 'gazetteer-v2'
    doc = {'version': version,
           'source': ('GADM 4.1 (L1/L2/L3) + 中英别名（省邦与县级中文译名已人工核查，'
                      '镇区只收录英文写法）' if args.l3 else
                      'GADM 4.1 (L1/L2) + 中英别名（县级中文译名已人工核查）'),
           'note': '仅缅甸境内省级/县级' + ('/镇级' if args.l3 else '') +
                   '；国家级地名由 news_geocoder 黑名单排除。坐标为行政区代表点。',
           'review': {'reviewed_at': '2026-12-02', 'scope': '县级译名 63 条',
                      'accepted': 51, 'corrected': 12,
                      'basis': '缅甸地名译名核查表_已核查.docx（队友人工核查）',
                      'note': '12 条更正项的旧译名保留为别名；现代拼写别名不在本次核查范围。'},
           'entries': entries}
    out = ROOT / 'data' / 'static' / 'gazetteer.json'
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding='utf-8')
    l1 = sum(1 for e in entries if e['level'] == 1)
    l2 = sum(1 for e in entries if e['level'] == 2)
    l3 = sum(1 for e in entries if e['level'] == 3)
    print(f'gazetteer: {len(entries)} entries (L1={l1}, L2={l2}, L3={l3}) -> {out}')
    print('sample L1:', json.dumps(entries[0], ensure_ascii=False)[:200])


if __name__ == '__main__':
    main()
