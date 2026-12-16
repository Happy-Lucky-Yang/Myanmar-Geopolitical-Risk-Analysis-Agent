# -*- coding: utf-8 -*-
"""按《关键事件清单》配额定桶选样，生成一批待标注候选语料包。

为什么不用全局排序：上一版按「命中事件词数 + 篇幅」全局排，农业外贸稿一句话
同时含「贸易/投资/港口」就被顶到最前，139 条里农业主话题占 64%。现在改成
清单 20 项各建一桶、桶内只按篇幅排、配额用满即停，再补少量清单外稿保持时间分散。

双盲约束：之前任何一批（已交标注或已发候选）用过的链接与正文一律排除，
否则新批与校准集重叠，留出集不再独立。

产物（写到项目外的私密标注目录）：
  批次N候选语料_YYYYMMDD.json / .csv / .xlsx、标注模板_批次N_YYYYMMDD.json、
  批次N选样与缺口_YYYYMMDD.md（给组长看的配额与缺口说明）

用法：
    python scripts/build_annotation_batch.py --batch 2
    python scripts/build_annotation_batch.py --batch 3 --per-event 12
"""
import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding='utf-8')

from analyzer.data_loader import DataLoader  # noqa: E402
from analyzer.ner import EVENT_KEYWORDS_ZH as EVENT_WORDS  # noqa: E402
from openpyxl import load_workbook  # noqa: E402
from utils.annotation_guard import annotation_dirs, text_key  # noqa: E402
from utils.data_contract import article_identity, business_date  # noqa: E402

parser = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument('--batch', type=int, default=2, help='批次序号')
parser.add_argument('--list', default=str(ROOT / '关键事件清单.xlsx'))
parser.add_argument('--per-event', type=int, default=0, help='单项上限，0=用清单建议篇数')
parser.add_argument('--days', type=int, default=0, help='窗口半宽，0=用内置 ANCHOR_DAYS')
parser.add_argument('--others', type=int, default=18,
                    help='清单外补充稿上限；要快速凑总量可调高（实测库内还有 292 篇未用过的中文长文）')
parser.add_argument('--out-root', default=None, help='输出根目录，默认为私密标注目录')
ARGS = parser.parse_args()

STAMP = date.today().strftime('%Y%m%d')
BATCH = ARGS.batch
_seeds = annotation_dirs()
OUT_ROOT = Path(ARGS.out_root) if ARGS.out_root else (_seeds[0] if _seeds else ROOT)
OUT_DIR = OUT_ROOT / f'批次{BATCH}候选语料_{STAMP}'
MIN_LEN = 500
ANCHOR_DAYS = ARGS.days or 60      # 有确切日期的事件：前后各这么多天
OTHER_CAP = ARGS.others       # 清单外补充稿上限（默认保守，凑总量时可调高）
OTHER_MONTH_CAP = max(4, ARGS.others // 20)   # 按月摊开，避免又堆成单一时段

CJK = re.compile(r'[\u4e00-\u9fff]')
SENT = re.compile(r'[。！？；]')


def text_of(row):
    return str(row.get('content') or row.get('text') or '').strip()


def is_zh(row):
    lang = str(row.get('language') or '').lower()
    if lang:
        return lang.startswith('zh')
    blob = text_of(row)[:600]
    return len(CJK.findall(blob)) >= max(20, len(blob) * 0.2)


def norm(text):
    return re.sub(r'\s+', '', text or '').casefold()


def url_key(u):
    return re.sub(r'/+$', '', str(u or '').strip())


def day_of(row):
    for key in ('pub_time', 'published_at'):
        parsed = business_date(row.get(key))
        if parsed:
            return parsed.isoformat()
    return ''


# ---------- 1) 清单 ----------
wb = load_workbook(ARGS.list, data_only=True)
ws = wb[wb.sheetnames[0]]
grid = [['' if c is None else str(c).strip() for c in r] for r in ws.iter_rows(values_only=True)]
head_i = next(i for i, r in enumerate(grid) if r[:2] == ['序号', '优先级'])
items = []
for r in grid[head_i + 1:]:
    if not r[0].isdigit():
        continue
    kws = [k.strip() for k in re.split('[、,，]', r[6]) if k.strip()]
    anchor = None
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}', r[3]):
        anchor = ('day', datetime.strptime(r[3], '%Y-%m-%d').date())
    elif re.fullmatch(r'\d{4}-\d{2}', r[3]):
        anchor = ('month', r[3])
    elif re.fullmatch(r'\d{4}', r[3]):
        anchor = ('year', r[3])
    elif re.fullmatch(r'\d{4}-\d{4}', r[3]):
        anchor = ('years', r[3])
    elif re.fullmatch(r'\d{4}', r[3][:4]):
        anchor = ('year', r[3][:4])
    items.append({'no': r[0], 'pri': r[1], 'when': r[3], 'name': r[4], 'place': r[5],
                  'kws': kws, 'need': ARGS.per_event or (int(r[8]) if r[8].isdigit() else 3),
                  'window': r[9], 'anchor': anchor})

# ---------- 2) 语料池 + 已发批次排除（双盲） ----------
rows = DataLoader().load_raw_news()
uniq = {}
for row in rows:
    key = article_identity(row)
    prev = uniq.get(key)
    if prev is None or str(row.get('analyzed_at') or '') > str(prev.get('analyzed_at') or ''):
        uniq[key] = row


def prior_batch_seeds():
    """收集之前所有批次的链接与正文指纹。"""
    urls, texts = set(), set()
    patterns = (f'批次{BATCH}候选语料_*.json',        # 重跑同一批次时也要幂等
                '批次*_候选语料*.json', '批次*候选语料_*/**/*.json',
                'ner标注_*.json', '标注模板_*.json')
    seen_files = set()
    for base in _seeds + [ROOT / 'logs']:
        if not base.exists():
            continue
        for pat in patterns:
            for path in base.glob(pat):
                if not path.is_file() or str(path) in seen_files:
                    continue
                seen_files.add(str(path))
                try:
                    payload = json.loads(path.read_text(encoding='utf-8'))
                except (OSError, ValueError):
                    continue
                if isinstance(payload, dict):
                    payload = (payload.get('records') or payload.get('items')
                               or payload.get('meta') or [])
                if isinstance(payload, dict):      # _b1_provenance 形态
                    payload = list(payload.values())
                for row in payload or []:
                    if not isinstance(row, dict):
                        continue
                    if row.get('url'):
                        urls.add(url_key(row['url']))
                    body = row.get('text') or row.get('content')
                    if body:
                        texts.add(text_key(body))
    return urls, texts


used_urls, used_texts = prior_batch_seeds()
b1_urls = used_urls

pool, skipped_b1 = [], 0
for row in uniq.values():
    body = text_of(row)
    url = url_key(row.get('url') or row.get('link'))
    title = str(row.get('title') or '').strip()
    if not url or not title:
        continue
    if len(body) < MIN_LEN or not is_zh(row) or len(SENT.findall(body)) < 5:
        continue
    if url in b1_urls or text_key(body) in used_texts:
        skipped_b1 += 1                      # 双盲：已发批次用过的正文不再进新批
        continue
    pool.append({'title': title, 'source': str(row.get('source') or '-'), 'url': url,
                 'pub_time': day_of(row), 'language': 'zh', 'char_count': len(body),
                 'text': body, 'hit_words': [w for w in EVENT_WORDS if w in body],
                 'blob': title + '\n' + body})

# ---------- 2b) 定向补采的历史全文并入候选池 ----------
# 窗口外重大事件（2020 大选、2021 政变、2025 大地震等）由
# scripts/backfill_keylist_events.py 从缅华网历史档案补到隔离区：
# 它们不进 DATA_ROOT/raw、不参与评分链路，但可当人工标注语料用。
# 两种文件都得读：keylist_backfill_* 是按清单定向补的，
# keylist_spread_* 是为时间多样性做的年度铺开（漏掉后者等于白采）。
pool_urls = {d['url'] for d in pool}
backfilled, bf_skip = 0, 0
_bf_dir = ROOT / 'storage' / 'keylist_backfill'
_bf_files = sorted(_bf_dir.glob('keylist_backfill_*.json')) + \
    sorted(_bf_dir.glob('keylist_spread_*.json'))
for bf in _bf_files:
    for row in json.loads(bf.read_text(encoding='utf-8')):
        body = str(row.get('content') or '').strip()
        url = url_key(row.get('url'))
        title = str(row.get('title') or '').strip()
        if not url or not title or url in pool_urls or url in b1_urls:
            bf_skip += 1                    # 已收过或与已发批次同源
            continue
        if text_key(body) in used_texts:
            bf_skip += 1                    # 双盲：正文指纹也不能重复
            continue
        if len(body) < MIN_LEN or len(SENT.findall(body)) < 5:
            bf_skip += 1
            continue
        pool_urls.add(url)
        pool.append({'title': title, 'source': str(row.get('source') or '缅甸缅华网'),
                     'url': url, 'pub_time': str(row.get('pub_time') or '')[:10],
                     'language': 'zh', 'char_count': len(body), 'text': body,
                     'hit_words': [w for w in EVENT_WORDS if w in body],
                     'blob': title + '\n' + body, 'backfilled': True})
        backfilled += 1


def in_window(doc, item):
    kind, val = item['anchor'] if item['anchor'] else (None, None)
    day = doc['pub_time']
    if not kind:
        return False
    if kind == 'day':
        lo, hi = val - timedelta(days=ANCHOR_DAYS), val + timedelta(days=ANCHOR_DAYS)
        return day and lo.isoformat() <= day <= hi.isoformat()
    if not day:
        return False
    if kind == 'month':
        return day[:7] == val or abs(int(day[5:7]) - int(val[5:7])) <= 1 and day[:4] == val[:4]
    if kind == 'year':
        return day[:4] == val
    if kind == 'years':
        return val[:4] <= day[:4] <= val[5:]
    return False


def hits(doc, item):
    return sum(1 for k in item['kws'] if k in doc['blob'])


# ---------- 3) 定桶配额定量 ----------
buckets = defaultdict(list)
for doc in pool:
    for item in items:
        n = hits(doc, item)
        if n >= 2 or (n == 1 and len(item['kws']) <= 2):
            if in_window(doc, item):
                buckets[item['no']].append((n, doc))

assigned, per_item, picked = set(), {}, []
order = sorted(items, key=lambda x: (x['pri'], x['no']))
for item in order:
    ranked = sorted(buckets[item['no']], key=lambda x: (-x[0], -x[1]['char_count']))
    got = 0
    # 两轮：先取强匹配（命中 ≥2 个关键词），不够再用弱匹配（命中 1 个）填额，
    # 弱匹配在 keylist_match 里标出来，判不准则人工扫标题即可
    for tier in (2, 1):
        for n_hits, doc in ranked:
            if got >= item['need']:
                break
            if id(doc) in assigned or n_hits < tier:
                continue
            assigned.add(id(doc))
            doc['keylist'] = '%s %s' % (item['no'], item['name'])
            doc['keylist_hits'] = n_hits
            doc['keylist_match'] = 'strong' if n_hits >= 2 else 'weak'
            picked.append(doc)
            got += 1
    per_item[item['no']] = {'need': item['need'], 'got': got, 'pool': len(ranked),
                            'weak': sum(1 for d in picked
                                         if d['keylist'].startswith(item['no'] + ' ')
                                         and d.get('keylist_match') == 'weak'),
                            'name': item['name'], 'pri': item['pri'], 'window': item['window'],
                            'kws': item['kws']}

# 清单外补充：只补少量，按月份摊开，避免又堆成单一话题
per_month = Counter((d['pub_time'] or '?')[:7] for d in picked)
others = 0
for doc in sorted(pool, key=lambda d: -d['char_count']):
    if others >= OTHER_CAP:
        break
    if id(doc) in assigned:
        continue
    month = (doc['pub_time'] or '?')[:7]
    if per_month[month] >= OTHER_MONTH_CAP + 2:
        continue
    assigned.add(id(doc))
    doc['keylist'] = '清单外补充'
    doc['keylist_hits'] = 0
    doc['keylist_match'] = 'other'
    picked.append(doc)
    per_month[month] += 1
    others += 1

# ---------- 4) 判组提示（星形聚类，与批次1 复核同款口径） ----------
def same_event(a, b, near_set, pair_shared):
    if (min(a, b), max(a, b)) in near_set:
        return 'near-duplicate'
    return 'shared-phrase' if pair_shared.get((min(a, b), max(a, b)), 0) >= 4 else ''


n = len(picked)
near_set = set()
for i in range(n):
    na = norm(picked[i]['text'])[:400]
    for j in range(i + 1, n):
        sm = SequenceMatcher(None, na, norm(picked[j]['text'])[:400])
        if sm.quick_ratio() >= 0.9 and sm.ratio() >= 0.85:
            near_set.add((i, j))

WINDOW = 8
freq = Counter()
shingles = []
for doc in picked:
    head = re.sub(r'[^\u4e00-\u9fffA-Za-z]', '', norm(doc['title'] + doc['text'][:600]))
    s = {head[k:k + WINDOW] for k in range(0, max(0, len(head) - WINDOW + 1), 2)}
    shingles.append(s)
    freq.update(s)
by_shingle = defaultdict(list)
for i, s in enumerate(shingles):
    for sh in s:
        if 2 <= freq[sh] <= 6:
            by_shingle[sh].append(i)
pair_shared = Counter()
for ids in by_shingle.values():
    for a in range(len(ids)):
        for b in range(a + 1, len(ids)):
            pair_shared[(ids[a], ids[b])] += 1

unassigned = set(range(n))
clusters = []
for i in range(n):
    if i not in unassigned:
        continue
    unassigned.discard(i)
    members, whys = [i], []
    for j in sorted(unassigned):
        if len(members) >= 8:
            break
        why = same_event(i, j, near_set, pair_shared)
        if why:
            members.append(j)
            whys.append(why)
            unassigned.discard(j)
    clusters.append((members, 'near-duplicate' if 'near-duplicate' in whys
                     else ('shared-phrase' if whys else '')))
for gi, (members, why) in enumerate(clusters, 1):
    for m in members:
        picked[m]['group_hint'] = 'G%03d' % gi
        picked[m]['group_basis'] = why if len(members) > 1 else ''

picked.sort(key=lambda d: (d['group_hint'], -(d.get('keylist_hits') or 0), -d['char_count']))
for idx, doc in enumerate(picked, 1):
    doc['doc_id'] = 'B2-%03d' % idx


def flat(text, limit):
    s = ' '.join(str(text).split())
    return s[:limit] + '……' if len(s) > limit else s


# ---------- 5) 落盘 ----------
OUT_DIR.mkdir(parents=True, exist_ok=True)
(OUT_DIR / f'批次{BATCH}候选语料_{STAMP}.json').write_text(
    json.dumps(picked, ensure_ascii=False, indent=2), encoding='utf-8')

with (OUT_DIR / f'批次{BATCH}候选语料_{STAMP}.csv').open('w', newline='', encoding='utf-8-sig') as fh:
    writer = csv.writer(fh)
    writer.writerow(['编号', '清单事件', '组号', '判组依据', '标题', '来源', '发布日期',
                     '正文字数', '正文开头', '原文链接', '命中事件词（技术参考，可忽略）',
                     '取得方式'])
    for d in picked:
        writer.writerow([d['doc_id'], d['keylist'], d['group_hint'], d['group_basis'], d['title'],
                         d['source'], d['pub_time'] or '未标注', d['char_count'],
                         flat(d['text'], 60), d['url'], '、'.join(d['hit_words']),
                         '定向补采(历史档案)' if d.get('backfilled') else '库内已采'])

from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Alignment, Font, PatternFill  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402

head = ['编号', '清单事件', '组号', '标题', '来源', '发布日期', '字数', '正文开头', '原文链接', '取得方式']
widths = [8, 26, 7, 38, 13, 12, 7, 44, 40, 16]
wbk = Workbook()
s1 = wbk.active
s1.title = '语料目录'
s1.append(head)
for c, w in enumerate(widths, 1):
    s1.column_dimensions[get_column_letter(c)].width = w
for i, d in enumerate(picked, 2):
    s1.append([d['doc_id'], d['keylist'], d['group_hint'], d['title'], d['source'],
               d['pub_time'] or '未标注', d['char_count'], flat(d['text'], 70), d['url'],
               '历史补采' if d.get('backfilled') else '库内已采'])
    s1.row_dimensions[i].height = 30
    band = PatternFill('solid', fgColor='F7F7F7' if int(d['group_hint'][1:]) % 2 else 'FFFFFF')
    for c in range(1, len(head) + 1):
        cell = s1.cell(row=i, column=c)
        cell.fill = band
        cell.alignment = Alignment(vertical='center', wrap_text=c in (2, 4, 8))
for c in range(1, len(head) + 1):
    cell = s1.cell(row=1, column=c)
    cell.font = Font(bold=True, color='FFFFFF')
    cell.fill = PatternFill('solid', fgColor='4F6228')
    cell.alignment = Alignment(horizontal='center', vertical='center')
s1.row_dimensions[1].height = 22
s1.freeze_panes = 'D2'
s1.auto_filter.ref = f'A1:{get_column_letter(len(head))}{len(picked) + 1}'

s2 = wbk.create_sheet('配额与缺口')
s2.append(['序号', '优先级', '事件', '建议篇数', '本轮实得', '库内够格条数', '其中弱匹配', '缺口', '状态'])
for c, w in zip('ABCDEFGHI', [6, 7, 40, 10, 10, 12, 10, 8, 22]):
    s2.column_dimensions[c].width = w
for item in order:
    st = per_item[item['no']]
    gap = max(0, st['need'] - st['got'])
    state = ('已满足' if not gap else
             ('窗口外，需人工找原文' if st['window'] == '窗口外' else '需定向补采'))
    s2.append([item['no'], item['pri'], item['name'], st['need'], st['got'], st['pool'],
               st.get('weak', 0), gap, state])
for c in range(1, 10):
    cell = s2.cell(row=1, column=c)
    cell.font = Font(bold=True, color='FFFFFF')
    cell.fill = PatternFill('solid', fgColor='4F6228')
s2.freeze_panes = 'A2'
s2.auto_filter.ref = f'A1:I{len(order) + 1}'

s3 = wbk.create_sheet('怎么填')
s3.column_dimensions['A'].width = 96
for ln, t in enumerate([
    '这个表只是目录，方便翻看和排序。真正要填的是同目录下的 标注模板_批次%d_%s.json。' % (BATCH, STAMP),
    '每条都标了它对应清单里的哪个事件（第二列），组号相同的几行是我预判同一件事的，觉得不对直接改。',
    '要填四处：entities（四类实体）、event_date（事件发生时间）、event_group_id（同一件事同组号）、note（随手记）。',
    '事件词只用那 21 个，词表外的先别圈，记在 note 里反馈给技术同学。',
    '填完把 json 发回来就行，格式检查这边我来跑。',
], 1):
    s3.cell(row=ln, column=1, value=t).alignment = Alignment(wrap_text=True, vertical='center')
    s3.row_dimensions[ln].height = 24
wbk.save(str(OUT_DIR / f'批次{BATCH}候选语料_{STAMP}.xlsx'))

(OUT_DIR / f'标注模板_批次{BATCH}_{STAMP}.json').write_text(json.dumps([{
    'doc_id': d['doc_id'], 'title': d['title'], 'source': d['source'], 'url': d['url'],
    'pub_time': d['pub_time'], 'language': 'zh', 'keylist': d['keylist'], 'text': d['text'],
    'event_date': '', 'event_group_id': '', 'group_hint': d['group_hint'],
    'entities': {'locations': [], 'organizations': [], 'persons': [], 'events': []},
    'note': '',
} for d in picked], ensure_ascii=False, indent=2), encoding='utf-8')

# ---------- 6) 给组长看的说明 ----------
groups = Counter(d['group_hint'] for d in picked)
filled = sum(v['got'] for v in per_item.values())
need_all = sum(v['need'] for v in per_item.values())
md = ['# 批次%d 选样与缺口（%s）' % (BATCH, date.today().isoformat()), '',
      '按《关键事件清单》20 项事件的配额选样，不再按命中词数全局排序；'
      '批次1 已用过的 %d 篇一律排除（双盲）。' % skipped_b1, '',
      '- 清单建议篇数合计 %d，本轮实际选到 %d（强匹配 %d / 弱匹配 %d），'
      '另有清单外补充 %d 篇，总计 %d 篇' % (
          need_all, filled,
          sum(v['got'] - v.get('weak', 0) for v in per_item.values()),
          sum(v.get('weak', 0) for v in per_item.values()), others, len(picked)),
      '- 事件组初判：多文档组 %d 组，单条 %d 组' % (
          sum(1 for v in groups.values() if v > 1), sum(1 for v in groups.values() if v == 1)),
      '- 话题构成（Top6）：%s' % Counter(d['keylist'] for d in picked).most_common(6), '',
      '## 逐项配额', '', '| 序号 | 优先级 | 事件 | 建议 | 实得 | 缺口 | 状态 |',
      '| --- | --- | --- | --- | --- | --- | --- |']
for item in order:
    st = per_item[item['no']]
    gap = max(0, st['need'] - st['got'])
    state = '已满足' if not gap else ('窗口外，需人工找原文' if st['window'] == '窗口外' else '需定向补采')
    md.append('| %s | %s | %s | %d | %d | %d | %s |' % (
        item['no'], item['pri'], item['name'][:28], st['need'], st['got'], gap, state))
md += ['', '## 剩余缺口', '',
       '已按清单日期从缅华网历史档案做了定向补采（窗口外的 2020 大选、2021 政变、'
       '2025 大地震等已拿到全文），补采稿在表里标为「历史补采」。',
       '仍为零的项是缅华网本身没报过的（若开战事、中美博弈、敏昂莱转任总统等），'
       '这类需要其它中文媒体的原文页面链接，找到发我们即可。']
(OUT_DIR / f'批次{BATCH}选样与缺口_{STAMP}.md').write_text('\n'.join(md), encoding='utf-8')

print(json.dumps({'picked': len(picked), 'filled': filled, 'need': need_all,
                  'backfilled_in_pool': backfilled, 'backfilled_skipped': bf_skip,
                  'backfilled_picked': sum(1 for d in picked if d.get('backfilled')),
                  'others': others, 'skipped_batch1_urls': skipped_b1,
                  'multi_groups': sum(1 for v in groups.values() if v > 1),
                  'out_dir': str(OUT_DIR)}, ensure_ascii=False, indent=1))
