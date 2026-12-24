"""按当前线上地名库复测新闻落点，产出可直接填写的人工抽检表。

背景：`analyzer/news_geocoder.py` 的落点结果一直只有系统自评，缺少外部核验；
2026-12-23 地名库切到 gazetteer-v3（多出 286 个镇区级 L3）之后，旧抽检表
（只有 L1/L2）已经覆盖不到新引入的那一层，需要按当前线上口径重出一版。

抽样设计（与 12-16 版的差别写在括号里）：
  - L3 镇区级全收，不设配额（新增层风险最高，且绝对数量本就少）；
  - L1/L2 按「命中区划 × 是否嵌套解析」分桶轮转抽，避免全挤在实皆省这种高频区；
  - 歧义样本单独抽，用来确认"主动不落点"是不是过度保守；
  - 每行补「上级链」（镇区 → 县 → 省邦），否则判不了"落错上级"这种错；
  - L3 的中文译名库里是空的，多加一列让同一张表顺手把译名也核了。

刻意不做的一件事：不自动判断落点对错。"新闻提到某地"与"事件发生在某地"
是两回事，只有读过原文的人能签字，脚本代判等于把红线自己踩掉。

用法：
    python scripts/build_geocoding_spotcheck.py --report-only   # 只看层级分布
    python scripts/build_geocoding_spotcheck.py                 # 出表到标注数据目录
    python scripts/build_geocoding_spotcheck.py --out <dir> --seed <str>
"""
import argparse
import csv
import json
import random
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding='utf-8')

from analyzer.data_loader import DataLoader  # noqa: E402
from analyzer.news_geocoder import geocode_news_list, match  # noqa: E402
from utils.annotation_guard import annotation_dirs  # noqa: E402
from utils.data_contract import article_identity  # noqa: E402

GAZETTEER = ROOT / 'data' / 'static' / 'gazetteer.json'
LEVEL_CN = {1: '邦/省', 2: '县/区', 3: '镇区'}
FILL_COLUMNS = ('落得对不对（对/错/说不清）', '如果错了本该落在哪',
                '标题里的更细地名（若本行偏粗）', '这个地名中文该写什么（库里为空时）')


def entry_table():
    """id → 条目，用于回溯上级链。"""
    doc = json.loads(GAZETTEER.read_text(encoding='utf-8'))
    return doc['version'], {e['id']: e for e in doc['entries']}


def chain_of(region_id, table):
    """逐级往上取名字，返回 (直属上级, 再上一级)；缺项给空串而不是猜。

    镇区行拿到的是「所属县 → 所属省邦」，县行只拿到省邦，省邦行为空。
    """
    names = []
    seen = set()
    parent = (table.get(region_id) or {}).get('parent')
    while parent and parent in table and parent not in seen:
        seen.add(parent)
        entry = table[parent]
        names.append(entry.get('name_zh') or entry.get('name_en') or '')
        parent = entry.get('parent')
    while len(names) < 2:
        names.append('')
    return names[0], names[1]


def unique_rows():
    return list({article_identity(r): r for r in DataLoader().load_raw_news()}.values())


def news_locations(row):
    ent = row.get('entities')
    if isinstance(ent, str):
        try:
            ent = json.loads(ent)
        except ValueError:
            return []
    return (ent or {}).get('locations') or []


def rebuild_ambiguous(rows):
    """落点器只返回 located，歧义样本得自己扫：哪条新闻因为重名而没落点。"""
    out = []
    for row in rows:
        locs = news_locations(row)
        if not locs:
            continue
        statuses = [match(loc) for loc in locs[:10]]
        names = sorted({(m.get('entry') or {}).get('name_zh')
                        or (m.get('entry') or {}).get('name_en') or '?'
                        for m in statuses if m.get('status') == 'located'})
        located_ids = {(m.get('entry') or {}).get('id')
                       for m in statuses if m.get('status') == 'located'}
        if not (any(m.get('status') == 'ambiguous' for m in statuses) or len(located_ids) > 1):
            continue
        out.append({
            'matched_text': '、'.join(str(x) for x in locs[:4]),
            'matched_name': ' / '.join(names[:4]),
            'level': '', 'lat': '', 'lon': '', 'region_id': '',
            'title': str(row.get('title', ''))[:120],
            'date': str(row.get('published_at') or row.get('pub_time') or '')[:10],
            'url': row.get('url', ''),
        })
    return out


def stratified(items, quota, rng):
    """按「命中区划 × 是否嵌套解析」分桶轮转取，quota 为 None 时全收。"""
    if quota is None or len(items) <= quota:
        picked = list(items)
        rng.shuffle(picked)
        return picked
    buckets = defaultdict(list)
    for p in items:
        buckets['%s|%s' % (p.get('matched_name') or '?',
                           '嵌套' if p.get('nesting_resolved') else '直接')].append(p)
    for bucket in buckets.values():
        rng.shuffle(bucket)
    picked, cursor = [], 0
    while len(picked) < quota:
        added = False
        for key in sorted(buckets):
            if cursor < len(buckets[key]):
                picked.append(buckets[key][cursor])
                added = True
                if len(picked) >= quota:
                    break
        if not added:
            break
        cursor += 1
    return picked


def build_sample(points, l3_cap, per_level, rng):
    """L3 全收（超出 l3_cap 才分层），L1/L2 按配额分层。"""
    by_level = defaultdict(list)
    for p in points:
        by_level[int(p.get('level') or 0)].append(p)
    sample = []
    detail = {}
    for level in sorted(by_level):
        if level == 3:
            picked = stratified(by_level[level], l3_cap, rng)
        elif level in (1, 2):
            picked = stratified(by_level[level], per_level.get(level), rng)
        else:
            picked = stratified(by_level[level], 5, rng)
        detail[level] = (len(by_level[level]), len(picked))
        sample.extend(picked)
    return sample, detail


COLUMNS = ('类型', '新闻标题', '原文里的地名', '落到哪个区划', '层级', '上级链',
           '是否嵌套解析得到', '命中标题?', '经度', '纬度', '发布日期', '链接') + FILL_COLUMNS


def row_of(p, kind, table):
    up1, up2 = chain_of(p.get('region_id'), table) if p.get('region_id') else ('', '')
    level = p.get('level') or ''
    chain_txt = ' → '.join(x for x in (up1, up2) if x)
    if level == 3 and not chain_txt:
        chain_txt = '（未解析到上级）'
    return {
        '类型': kind,
        '新闻标题': str(p.get('title') or '')[:90],
        '原文里的地名': p.get('matched_text') or '',
        '落到哪个区划': p.get('matched_name') or '',
        '层级': LEVEL_CN.get(level, level),
        '上级链': chain_txt,
        '是否嵌套解析得到': '是' if p.get('nesting_resolved') else '',
        '命中标题?': '是' if (p.get('matched_name') or '') in str(p.get('title') or '') else '否',
        '经度': p.get('lon') if p.get('lon') != '' else '',
        '纬度': p.get('lat') if p.get('lat') != '' else '',
        '发布日期': str(p.get('date') or '')[:10],
        '链接': p.get('url') or '',
        FILL_COLUMNS[0]: '',
        FILL_COLUMNS[1]: '',
        FILL_COLUMNS[2]: '',
        FILL_COLUMNS[3]: '',    # 仅镇区行需要填，靠高亮与「层级」列区分，不往数据列塞占位符
    }


GUIDE_LINES = [
    '这份表在核对一件事：新闻里提到的地名，系统标在地图上对不对。',
    '',
    '背景（重要）：新闻写"某某地在掸邦发生冲突"，不代表事件真的发生在掸邦，'
    '可能只是被提及。所以这一层在系统里是单独的实验图层，默认关闭，也不参与风险评分。',
    '',
    '怎么判断"对"：这个地名确实是新闻里说的事发地或相关地点，'
    '且系统标的行政区就是它所属的那个区（看「上级链」列对不对）。',
    '怎么判断"错"：地名被认成了另一个地方，或者原文只是在类比/背景里提到、根本不该落点。',
    '"说不清"：标题信息不够，要点进链接看原文才能判断——这种也算有效反馈。',
    '',
    '类型列说明：',
    '  落点 = 系统落了一个点，请判断该不该落、落得准不准。',
    '  歧义未落 = 系统发现地名有重名、主动没落点，请判断其实能不能落'
    '（如果多数都能落，说明我们太保守，可以放宽）。',
    '',
    '本轮（地名库升到三级）请重点看这几列：',
    '  「层级」= 镇区：这是 2026-12-23 新启用的一层，之前从没被人工验过，'
    '落得对不对、上级县写得对不对都待定，是这张表最需要的部分。',
    '  「上级链」= 系统认为这个镇区属于哪个县、哪个省邦；错了请直接写在「如果错了本该落在哪」。',
    '  「这个地名中文该写什么」：镇区层目前库里只有英文写法（地图上因此显示英文），'
    '你们核定中文译名后我才能换回中文。这一列和《镇区缺口预填表》不冲突：'
    '这张表只管新闻里真出现过的名字，那张表管词库缺口。',
    '',
    '填完直接把文件发回技术侧即可，不用跑任何脚本。',
]


def write_outputs(out_dir, stamp, headers, rows, lines):
    out_dir.mkdir(parents=True, exist_ok=True)
    base = out_dir / ('落点抽检_%s' % stamp)

    with base.with_suffix('.csv').open('w', newline='', encoding='utf-8-sig') as fh:
        writer = csv.DictWriter(fh, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)

    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter

        wb = Workbook()
        sh = wb.active
        sh.title = '抽检样本'
        widths = [10, 44, 16, 18, 10, 22, 11, 10, 11, 11, 12, 34, 20, 22, 22, 22]
        sh.append(headers)
        for i, w in enumerate(widths[:len(headers)], 1):
            sh.column_dimensions[get_column_letter(i)].width = w
        for c in range(1, len(headers) + 1):
            cell = sh.cell(row=1, column=c)
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill('solid', fgColor='2F4858')
            cell.alignment = Alignment(vertical='center', wrap_text=True)
        sh.freeze_panes = 'A2'
        sh.row_dimensions[1].height = 30
        fill_cols = {headers.index(name) + 1 for name in FILL_COLUMNS}
        wrap_cols = {headers.index(name) + 1 for name in
                     ('新闻标题', '原文里的地名', '落到哪个区划', '上级链', '链接') + FILL_COLUMNS
                     if name in headers}
        for idx, values in enumerate(rows, 2):
            sh.row_dimensions[idx].height = 30
            sh.append([values[h] for h in headers])
            band = PatternFill('solid', fgColor='FFFFFF' if idx % 2 else 'F7F7F7')
            for c in range(1, len(headers) + 1):
                cell = sh.cell(row=idx, column=c)
                cell.fill = band
                cell.alignment = Alignment(vertical='center', wrap_text=c in wrap_cols)
        for c in fill_cols:                       # 待填列高亮，一眼看到要写哪儿
            for r in range(2, len(rows) + 2):
                sh.cell(row=r, column=c).fill = PatternFill('solid', fgColor='FFF6DA')

        guide = wb.create_sheet('怎么填')
        guide.column_dimensions['A'].width = 100
        for line in GUIDE_LINES:
            guide.append([line])
            guide.cell(row=guide.max_row, column=1).alignment = Alignment(wrap_text=True)
        wb.save(base.with_suffix('.xlsx'))
        lines.append('已生成 xlsx（待填列 %s）' % [c for c in FILL_COLUMNS])
    except Exception as exc:  # noqa: BLE001 - csv 已落地，xlsx 失败不该让整轮白跑
        lines.append('xlsx 生成失败（csv 仍可用）：%s: %s' % (type(exc).__name__, exc))

    base.with_suffix('.md').write_text(
        '# 新闻地名落点复测 %s\n\n%s\n' % (stamp, '\n'.join('- %s' % x for x in lines)),
        encoding='utf-8')
    return base


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', default='', help='输出目录，默认标注数据目录下的 geocoding抽检_<日期>')
    ap.add_argument('--seed', default='', help='抽样随机种子，默认按日期固定（同日重跑结果一致）')
    ap.add_argument('--placed', type=int, default=120, help='L1/L2 落点抽样上限（L3 不计入，另行全收）')
    ap.add_argument('--ambiguous', type=int, default=30, help='歧义样本条数')
    ap.add_argument('--l3-cap', type=int, default=None, help='镇区级最多抽几条，默认不限制（全收）')
    ap.add_argument('--report-only', action='store_true', help='只打印分布，不写文件')
    args = ap.parse_args()

    version, table = entry_table()
    rows = unique_rows()
    result = geocode_news_list(rows, limit_points=10 ** 6)
    stats, points = result['stats'], result['points']

    stamp = datetime.now().strftime('%Y%m%d')
    rng = random.Random(args.seed or 'geocoding-qc-%s' % stamp)
    by_level = Counter(int(p.get('level') or 0) for p in points)
    amb_rows = rebuild_ambiguous(rows)

    per_level = {1: args.placed // 3, 2: args.placed - args.placed // 3}
    sample, detail = build_sample(points, args.l3_cap, per_level, rng)
    amb_sample = rng.sample(amb_rows, min(args.ambiguous, len(amb_rows))) if amb_rows else []

    amb_pool = '歧义样本池 %d 篇（口径比 stats.ambiguous=%d 宽：还包括一篇命中多个不同区划的），抽 %d 篇' % (
        len(amb_rows), stats.get('ambiguous', 0), len(amb_sample))
    print('地名库 %s / 语料唯一正文 %d 篇' % (version, len(rows)))
    print('落点统计 %s' % json.dumps(stats, ensure_ascii=False))
    print('落点层级分布 %s' % {LEVEL_CN.get(k, k): v for k, v in sorted(by_level.items())})
    print('各层抽样 %s' % {LEVEL_CN.get(k, k): '%d/%d' % (n, t) for k, (t, n) in sorted(detail.items())})
    print(amb_pool)
    if args.report_only:
        return 0

    bases = annotation_dirs()
    if args.out:
        out_dir = Path(args.out)
    elif bases and bases[0].exists():
        out_dir = bases[0] / ('geocoding抽检_%s' % stamp)
    else:
        print('找不到标注数据目录，请用 --out 显式指定')
        return 1

    lines = ['地名库版本 %s' % version,
             '语料唯一正文 %d 篇' % len(rows),
             '落点统计 %s' % json.dumps(stats, ensure_ascii=False),
             '落点层级分布 %s' % {LEVEL_CN.get(k, k): v for k, v in sorted(by_level.items())},
             '命中行政区 Top12 %s' % Counter(str(p.get('matched_name') or '?') for p in points).most_common(12),
             '歧义未落 %d 篇 / 仅国家级 %d 篇 / 无匹配 %d 篇' % (
                 stats.get('ambiguous', 0), stats.get('country_only', 0), stats.get('no_match', 0)),
             '抽样明细 %s（落点共 %d 条）' % ({LEVEL_CN.get(k, k): '%d/%d' % (n, t) for k, (t, n) in sorted(detail.items())}, len(sample)),
             amb_pool,
             '抽检落点 %d 条 + 歧义 %d 条 -> %s' % (len(sample), len(amb_sample), out_dir)]
    base = write_outputs(out_dir, stamp, list(COLUMNS),
                         [row_of(p, '落点', table) for p in sample]
                         + [row_of(p, '歧义未落', table) for p in amb_sample], lines)
    print('\n'.join(lines[-1:]))
    print('输出：%s.csv / .xlsx / .md' % base)
    return 0


if __name__ == '__main__':
    sys.exit(main())
