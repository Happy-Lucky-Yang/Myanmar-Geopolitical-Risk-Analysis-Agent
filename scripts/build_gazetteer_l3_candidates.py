"""把 GADM 镇区（L3）名册与《地名缺口候选》对齐，生成可直接填写的预填表。

背景：2026-12-16 从新闻标题挖出 73 个地名库缺口候选（如"马圭省本漂县区"），
但要核定中文译名，队友得先知道"那个省到底有哪些镇区、官方英文写法是什么"。
GADM 4.1 的 gadm41_MMR_3.json 有 286 个镇区，系统里已经装了（data/admin_boundaries.py
的 load_boundaries(3)）却从没被任何下游消费过——本脚本就是把它变成可核对的表格。

产出的两张表：
1. 缺口候选预填：每个候选带上上级省邦 + 该省全部镇区英文名（含所属县的已核中文译名），
   队友在名单里挑即可，不必再去查"这个省有哪些镇区"。
2. 镇区名册：286 条完整清单（GID/英文名/别名/类型/上级县省/中心坐标），作为标准答案池。

刻意不做的一件事：**不自动猜中文译名对应哪个英文镇区**。音译匹配需要拼音工具，
且猜错会把错译名烘进地名库（gazetteer 一旦入库，历史新闻就按错的点落图）。
译名核定是 2026-12-02 那轮人工核查的延续，必须由人签字。

用法：
    python scripts/build_gazetteer_l3_candidates.py
    python scripts/build_gazetteer_l3_candidates.py --candidates <csv> --out <dir>
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding='utf-8')

from data.admin_boundaries import load_boundaries  # noqa: E402
from shapely.geometry import shape  # noqa: E402

GAZETTEER = ROOT / 'data' / 'static' / 'gazetteer.json'
STATE_SUFFIX = re.compile(r'^(.*?(?:省|邦|地区|联邦))')
# 缅华网标题实测带零宽字符（如“\u200b\u200b实皆省…”），不先洗掉会导致省名对不上
ZERO_WIDTH = re.compile(r'[\u200b\u200c\u200d\u2060\ufeff]')


def _clean(text):
    return ZERO_WIDTH.sub('', str(text or '')).strip()


def _centroid(feature):
    """镇区代表点：用质心，落在凹陷/飞地时可能偏出，但作为核对参考足够。"""
    geom = feature.get('geometry')
    if not geom:
        return None, None
    try:
        c = shape(geom).centroid
    except Exception:  # noqa: BLE001 - 个别退化多边形，留空比报错好
        return None, None
    return round(c.y, 4), round(c.x, 4)


def load_gazetteer():
    """返回 (省英文名→中文名, 县 GID→中文名)，取自已人工核查的 gazetteer-v2。"""
    doc = json.loads(GAZETTEER.read_text(encoding='utf-8'))
    state_zh, district_zh = {}, {}
    for e in doc['entries']:
        if e['level'] == 1:
            state_zh[e['name_en']] = e['name_zh']
        elif e['level'] == 2:
            district_zh[e['id']] = e['name_zh'] or e['name_en']
    return state_zh, district_zh


def township_roster(state_zh, district_zh):
    """286 个 GADM 镇区 → 带中文上级的名册行。"""
    rows = []
    for feat in load_boundaries(3)['features']:
        p = feat['properties']
        name = str(p.get('NAME_3') or '').strip()
        if not name or name == 'NA':
            continue
        state_en = str(p.get('NAME_1') or '').strip()
        gid2 = str(p.get('GID_2') or '').strip()
        variants = [v.strip() for v in re.split(r'[|,;]', str(p.get('VARNAME_3') or ''))
                    if v.strip() and v.strip() != 'NA']
        lat, lon = _centroid(feat)
        rows.append({
            'gid': str(p.get('GID_3') or ''),
            'name_en': name,
            'variants': ' / '.join(variants),
            'type_en': str(p.get('TYPE_3') or '').replace('|', '·'),
            'state_en': state_en,
            'state_zh': state_zh.get(state_en, ''),
            'district_en': str(p.get('NAME_2') or '').strip(),
            'district_zh': district_zh.get(gid2, ''),
            'lat': lat, 'lon': lon,
        })
    rows.sort(key=lambda r: (r['state_en'], r['district_en'], r['name_en']))
    return rows


def guess_state(title, state_zh):
    """从"马圭省本漂县区……"这类标题里取上级省邦；取不到返回空串（不猜）。"""
    text = _clean(title)
    m = STATE_SUFFIX.match(text)
    if m:
        return m.group(1)
    for zh in state_zh.values():
        if zh and text.startswith(zh):
            return zh
    return ''


CANDIDATE_HEADER = ('候选写法', '出现次数', '标题样例')


def read_candidates(path):
    """读缺口候选 CSV；表头不对就当不是输入（避开本脚本自己的输出目录）。"""
    with path.open(encoding='utf-8-sig') as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames or []
        if not all(k in fields for k in CANDIDATE_HEADER):
            return []
        return [r for r in reader if (r.get('候选写法') or '').strip()]


def build_rows(candidates, roster, state_zh):
    by_state = {}
    for r in roster:
        by_state.setdefault(r['state_zh'] or r['state_en'], []).append(r)
    out = []
    for c in candidates:
        name = _clean(c['候选写法'])
        state = guess_state(c.get('标题样例'), state_zh)
        peers = by_state.get(state, [])
        out.append({
            '候选写法': name,
            '出现次数': c.get('出现次数', ''),
            '上级省邦（自动解析）': state,
            '该省邦镇区数': len(peers),
            '同省镇区候选（英文｜所属县中文）': '；'.join(
                '%s｜%s' % (p['name_en'], p['district_zh'] or p['district_en']) for p in peers),
            '标题样例': _clean(c.get('标题样例')),
            '核定中文译名（待填）': '',
            '对应英文镇区（待填）': '',
            '与候选写法是否同一地（待填）': '',
            '备注': '',
        })
    return out


def write_outputs(out_dir, cand_rows, roster):
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = out_dir / '地名缺口候选_镇区预填_20261217'

    with stem.with_suffix('.csv').open('w', encoding='utf-8-sig', newline='') as handle:
        w = csv.DictWriter(handle, fieldnames=list(cand_rows[0].keys()))
        w.writeheader()
        w.writerows(cand_rows)
    with stem.with_name(stem.name + '_镇区名册.csv').open('w', encoding='utf-8-sig', newline='') as handle:
        keys = ['gid', 'name_en', 'variants', 'type_en', 'state_zh', 'state_en',
                'district_zh', 'district_en', 'lat', 'lon']
        w = csv.DictWriter(handle, fieldnames=keys)
        w.writeheader()
        w.writerows({k: r.get(k, '') for k in keys} for r in roster)

    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = '缺口候选预填'
    ws.append(list(cand_rows[0].keys()))
    for row in cand_rows:
        ws.append([row.get(k, '') for k in cand_rows[0]])
    ws2 = wb.create_sheet('镇区名册286')
    keys = ['gid', 'name_en', 'variants', 'type_en', 'state_zh', 'state_en',
            'district_zh', 'district_en', 'lat', 'lon']
    ws2.append(['GID_3', '英文镇区名', '别名', '类型', '省邦中文', '省邦英文',
                '县中文', '县英文', '纬度', '经度'])
    for r in roster:
        ws2.append([r.get(k) if r.get(k) is not None else '' for k in keys])
    ws3 = wb.create_sheet('怎么填')
    for line in [
        '这张表要填什么',
        '1. 在「同省镇区候选」里找哪个英文镇区就是新闻里那个中文写法——不确定就留空，别硬填。',
        '2. 「核定中文译名」写你认为应该正式采用的译名（新闻里的写法可能不是最通行的）。',
        '3. 「与候选写法是否同一地」填 是/否/存疑。系统里已有 63 个县级译名，若候选其实是旧写法，'
        '在这里写「否，即某某」即可，我们会把它并成别名而不是新增条目。',
        '',
        '这张表是怎么来的',
        '· 候选写法来自 2026-12-16 从缅华网标题挖出的 73 个地名库缺口（省邦+专名+县区 结构）。',
        '· 镇区名单与坐标来自 GADM 4.1 第三级行政区划（286 个镇区），中文县名沿用 2026-12-02'
        '已核查的 gazetteer-v2。',
        '· 系统没有自动猜哪个英文镇区对应哪个中文写法：音译匹配容易错，而错译名一旦入库，'
        '历史新闻就会按错的点落图。所以只把候选范围缩到同省，判断留给人。',
        '',
        '填完直接把文件发回来就行，不用搭环境。',
    ]:
        ws3.append([line])
    ws3.column_dimensions['A'].width = 110
    wb.save(stem.with_suffix('.xlsx'))

    lines = ['# 地名缺口候选 × 镇区名册（2026-12-17 预填）', '',
             '这张表要填什么：',
             '1. 在「同省镇区候选」里找哪个英文镇区就是新闻里那个中文写法——不确定就留空，别硬填。',
             '2. 「核定中文译名」写你认为应该正式采用的译名（新闻里的写法不一定最通行）。',
             '3. 如果候选其实就是库里已有的旧写法，在「与候选写法是否同一地」里写「否，即某某」，'
             '我们把它并成别名而不是新增条目。',
             '',
             '怎么来的：',
             '· 候选写法来自 2026-12-16 从缅华网标题挖出的 %d 个地名库缺口。' % len(cand_rows),
             '· 镇区名单与坐标来自 GADM 4.1 第三级行政区划（%d 个镇区），'
             '中文县名沿用 2026-12-02 已核查的 gazetteer-v2。' % len(roster),
             '· 系统没有自动猜哪个英文镇区对应哪个中文写法：音译匹配容易错，'
             '而错译名一旦入库，历史新闻就会按错的点落图，所以判断留给人。',
             '',
             '填完直接把文件发回来就行，不用搭环境。', '']
    lines += ['| 候选写法 | 次数 | 上级省邦 | 同省镇区数 |', '|---|---|---|---|']
    for r in cand_rows:
        lines.append('| %s | %s | %s | %s |' % (r['候选写法'], r['出现次数'],
                                                r['上级省邦（自动解析）'], r['该省邦镇区数']))
    stem.with_suffix('.md').write_text('\n'.join(lines), encoding='utf-8')
    return stem


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--candidates', default='', help='缺口候选 CSV，默认取标注数据目录里最新一份')
    ap.add_argument('--out', default='', help='输出目录，默认标注数据目录下的 地名缺口候选_镇区预填_20261217')
    args = ap.parse_args()

    from utils.annotation_guard import annotation_dirs
    bases = annotation_dirs()
    if not bases:
        print('找不到标注数据目录，请用 --candidates / --out 显式指定')
        return 1
    base = bases[0]

    src = Path(args.candidates) if args.candidates else None
    if src is None:
        # 从新到旧找第一个“表头对得上”的：本脚本的输出目录也叫 地名缺口候选_*，
        # 不校验表头就会把自己的产物当输入读，第二跑就空转。
        for hit in sorted(base.glob('地名缺口候选_*/地名缺口候选_*.csv'), reverse=True):
            if read_candidates(hit):
                src = hit
                break
        if src is None:
            print('没找到缺口候选表：%s' % base)
            return 1

    state_zh, district_zh = load_gazetteer()
    roster = township_roster(state_zh, district_zh)
    candidates = read_candidates(src)
    cand_rows = build_rows(candidates, roster, state_zh)
    stem = write_outputs(Path(args.out) if args.out else base / '镇区缺口预填_20261217',
                         cand_rows, roster)

    parsed = sum(1 for r in cand_rows if r['上级省邦（自动解析）'])
    print('候选 %d 条，其中上级省邦解析成功 %d 条' % (len(cand_rows), parsed))
    print('镇区名册 %d 条，覆盖省邦 %d 个' % (len(roster), len({r['state_zh'] for r in roster})))
    print('输出：%s.csv / _镇区名册.csv / .xlsx / .md' % stem)
    return 0


if __name__ == '__main__':
    sys.exit(main())
