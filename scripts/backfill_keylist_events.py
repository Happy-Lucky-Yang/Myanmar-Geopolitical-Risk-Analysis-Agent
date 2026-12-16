# -*- coding: utf-8 -*-
"""按《关键事件清单》做日期定向补采：从缅华网历史档案里捞窗口外重大事件的中文全文。

背景：清单 20 项里有 13 项发生在采集时间窗之外（2020 大选、2021 政变、2023 1027 行动、
2025 大地震等），常规调度只取当前列表页，永远拿不到。Google News RSS 虽能检索到这些
历史条目，但其跳转链接已改为不可还原的内部编码，拿不到原文 URL 与正文（实测见
logs/_gn_unwrap.txt），因此改走缅华网自有档案：站点 ?page=N 翻页可回溯到 2015 年，
文章页含完整正文与发布日期。

流程：ID->日期锚点插值估位 -> 二分定位页码 -> 顺序扫页取标题 -> 标题命中清单关键词的
才抓正文 -> 校验发布日期落在事件窗口内 -> 写入隔离区（不进 raw，不触碰评分链路）。

用法：
    python scripts/backfill_keylist_events.py --dry-run --events 2,5,8
    python scripts/backfill_keylist_events.py --events all --per-event 12
"""
import argparse
import json
import random
import re
import sys
import time
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding='utf-8')

LIST_URL = 'https://www.mhwmm.com/miandianxinwen/'
SITE = 'https://www.mhwmm.com'
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                    'Chrome/125.0 MyanmarRiskSystem/1.0'}
DEFAULT_LIST = ROOT / '关键事件清单_可筛选.tsv'
DEFAULT_OUT = ROOT / 'storage' / 'keylist_backfill'
# 锚点为 2026-12-11 实测标定（logs/_mhwmm_idcal.txt）：文章 ID 与发布日期单调对应
ID_DATE_ANCHORS = [
    (87408, '2026-12-11'), (86000, '2026-09-10'), (84000, '2026-03-24'),
    (82000, '2025-10-21'), (80000, '2025-06-17'), (78000, '2025-01-13'),
    (74007, '2024-05-13'), (70000, '2023-09-06'), (65000, '2022-12-23'),
    (60000, '2022-04-01'), (55000, '2021-06-29'), (50000, '2020-10-09'),
    (45000, '2020-04-21'), (40000, '2019-08-21'), (35000, '2018-12-25'),
]
PAGE_MAX = 1400
DATE_RE = re.compile(r'(\d{4})-(\d{1,2})-(\d{1,2})')
ARTICLE_RE = re.compile(r'/miandianxinwen/(\d+)\.html$')


# ---------------------------------------------------------------- 时间 <-> ID 换算

def _anchor_pairs():
    out = []
    for aid, ds in ID_DATE_ANCHORS:
        out.append((aid, datetime.strptime(ds, '%Y-%m-%d').date()))
    return out


def date_to_id(target):
    """按相邻锚点的线性速率把日期折算成大致文章 ID（超出范围则按端点速率外推）。"""
    pairs = _anchor_pairs()
    if target >= pairs[0][1]:
        a_id, a_d = pairs[0]
        b_id, b_d = pairs[1]
        rate = (a_id - b_id) / max((a_d - b_d).days, 1)
        return int(a_id + (target - a_d).days * rate)
    if target <= pairs[-1][1]:
        a_id, a_d = pairs[-1]
        b_id, b_d = pairs[-2]
        rate = (b_id - a_id) / max((b_d - a_d).days, 1)
        return int(a_id - (a_d - target).days * rate)
    for i in range(len(pairs) - 1):
        new_id, new_d = pairs[i]
        old_id, old_d = pairs[i + 1]
        if old_d <= target <= new_d:
            rate = (new_id - old_id) / max((new_d - old_d).days, 1)
            return int(old_id + (target - old_d).days * rate)
    return pairs[-1][0]


def parse_event_date(raw):
    """清单时间列可能是 2021-02-01 / 2026-03 / 2026 年内 / 2025-2026，取可解析的锚定日。"""
    raw = (raw or '').strip()
    m = re.match(r'^(\d{4})-(\d{2})-(\d{2})$', raw)
    if m:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3))), 'exact'
    m = re.match(r'^(\d{4})-(\d{2})$', raw)
    if m:
        return date(int(m.group(1)), int(m.group(2)), 15), 'month'
    m = re.match(r'^(\d{4})-(\d{4})$', raw)
    if m:
        lo, hi = int(m.group(1)), int(m.group(2))
        return date(lo + (hi - lo) // 2, 6, 30), 'span'
    m = re.match(r'^(\d{4})', raw)
    if m:
        return date(int(m.group(1)), 6, 30), 'year'
    return None, 'unparsable'


# ---------------------------------------------------------------- HTTP

class Fetcher:
    """节流抓取：单次超时上限、429/5xx 退避、代理与直连互为兜底。

    缅华网是国内源，必须显式传空代理：否则 requests 会继承终端 HTTPS_PROXY，
    开了代理之后反而会被代理工具中断连接（与 data/crawler.py 同一约定）。
    """

    def __init__(self, use_proxy, sleep_s, retries=3):
        self.sess = requests.Session()
        self.sess.headers.update(UA)
        if use_proxy:
            from utils.net import proxy_channels
            self.sess.proxies = proxy_channels()[0] or {'http': None, 'https': None}
        else:
            self.sess.proxies = {'http': None, 'https': None}
        self.sleep_s = sleep_s
        self.retries = retries
        self.stats = Counter()

    def get(self, url):
        for attempt in range(self.retries):
            time.sleep(self.sleep_s * (0.6 + 0.8 * random.random()))
            try:
                r = self.sess.get(url, timeout=18)
            except requests.RequestException as exc:
                self.stats['net_%s' % type(exc).__name__] += 1
                time.sleep(2.0 * (attempt + 1))
                continue
            if r.status_code == 200:
                self.stats['ok'] += 1
                return r
            if r.status_code in (429, 500, 502, 503):
                self.stats['throttle_%d' % r.status_code] += 1
                time.sleep(4.0 * (attempt + 1))
                continue
            self.stats['http_%d' % r.status_code] += 1
            return None
        self.stats['exhausted'] += 1
        return None


# ---------------------------------------------------------------- 页面解析

def parse_list_page(html, fixed=frozenset()):
    """取列表页主内容区的 (id, title)。

    页面里混着三块与分页无关的固定内容：侧栏最新（li）、尾部热点（父级自带日期）、
    以及若干以 div 出现但每页都相同的推荐位。前两类靠 DOM 特征剔除，最后一类没有
    稳定的结构特征（实测深层页同样以 div 出现且不带日期），只能靠跨页交集识别，
    见 discover_fixed_ids()。不剔干净会让二分定位把固定区块的最新 ID 当成页首。
    """
    soup = BeautifulSoup(html, 'lxml')
    rows, seen = [], set()
    for a in soup.find_all('a', href=True):
        m = ARTICLE_RE.search(a['href'])
        if not m:
            continue
        node = a.parent
        if node is None or node.name == 'li':
            continue
        title = a.get_text(' ', strip=True)
        if len(title) <= 5:
            continue
        if DATE_RE.search(node.get_text(' ')):
            continue          # 尾部热点区块，每页内容固定
        aid = int(m.group(1))
        if aid in seen or aid in fixed:
            continue
        seen.add(aid)
        rows.append((aid, title))
    rows.sort(key=lambda x: -x[0])
    return rows


def discover_fixed_ids(fetcher, spread=(1, 700, 1200)):
    """相距极远的几页共有的文章 ID 即为固定区块（真实历史页不会与新页共享条目）。"""
    sets = []
    for page in spread:
        r = fetcher.get(page_url(page))
        if r is None:
            continue
        sets.append({aid for aid, _ in parse_list_page(r.text)})
    if len(sets) < 2:
        return frozenset()
    common = set.intersection(*sets)
    return frozenset(common)


def article_url(aid):
    return '%s/miandianxinwen/%d.html' % (SITE, aid)


def page_url(page):
    return LIST_URL if page == 1 else '%s?page=%d' % (LIST_URL.rstrip('/'), page)


def real_date(fetcher, aid, crawler):
    """取文章页真实发布日期；解析复用 NewsCrawler，避免与主采集口径漂移。"""
    r = fetcher.get(article_url(aid))
    if r is None or len(r.text) < 5000:
        return None, None
    parsed = crawler._parse_mhwmm_article(article_url(aid), r.text)
    m = DATE_RE.search(parsed.get('pub_time') or '')
    if not m:
        return None, parsed
    d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return d, parsed


# ---------------------------------------------------------------- 页码定位

def locate_page(fetcher, target_id, cache, fixed):
    """二分找到主内容首篇 ID 最接近 target_id 的页码（页码越大年代越早）。"""
    lo, hi = 1, PAGE_MAX
    best = None
    for _ in range(12):
        if lo > hi:
            break
        mid = (lo + hi) // 2
        if mid not in cache:
            r = fetcher.get(page_url(mid))
            cache[mid] = parse_list_page(r.text, fixed) if r is not None else []
        rows = cache[mid]
        if not rows:
            hi = mid - 1
            continue
        head = rows[0][0]
        best = mid
        if abs(head - target_id) <= 60:
            break
        if head > target_id:
            lo = mid + 1          # 需要更老的页
        else:
            hi = mid - 1          # 页太老了，往回
    return best or 1


# ---------------------------------------------------------------- 事件采集

def load_keylist(path):
    rows = []
    # utf-8-sig：清单表格导出件可能带 BOM，否则首列表头会变成 \ufeff序号
    with open(path, 'r', encoding='utf-8-sig') as f:
        header = [c.strip() for c in f.readline().rstrip('\n').split('\t')]
        for line in f:
            cells = line.rstrip('\n').split('\t')
            if len(cells) >= len(header) and cells[0].strip().isdigit():
                rows.append(dict(zip(header, [c.strip() for c in cells])))
    return rows


def collect_event(fetcher, crawler, item, half_days, per_event, scan_pages,
                  page_cache, fixed, log):
    seq = item['序号']
    ev_date, kind = parse_event_date(item['时间'])
    if ev_date is None:
        log.append('#%s 时间列无法解析（%r），跳过' % (seq, item['时间']))
        return []
    keywords = [k.strip() for k in re.split(r'[、,，]', item['中文检索关键词']) if k.strip()]
    lo, hi = ev_date - timedelta(days=half_days), ev_date + timedelta(days=half_days)
    start_page = locate_page(fetcher, date_to_id(hi), page_cache, fixed)
    log.append('#%s %s | %s | 目标 %s(%s) 窗口 %s..%s | 起始页 %d' % (
        seq, ev_date, item['事件/节点'][:22], ev_date, kind, lo, hi, start_page))

    kept, dropped = [], Counter()
    cand = 0
    for offset in range(scan_pages):
        page = start_page + offset
        if page > PAGE_MAX:
            break
        if page not in page_cache:
            r = fetcher.get(page_url(page))
            page_cache[page] = parse_list_page(r.text, fixed) if r is not None else []
        rows = page_cache[page]
        if not rows:
            dropped['empty_page'] += 1
            continue
        if rows[0][0] < date_to_id(lo) - 400:
            break                                   # 已扫到窗口早端之外
        for aid, title in rows:
            hits = [k for k in keywords if k in title]
            if not hits:
                dropped['title_miss'] += 1
                continue
            cand += 1
            d, parsed = real_date(fetcher, aid, crawler)
            if d is None:
                dropped['no_date'] += 1
                continue
            if not (lo <= d <= hi):
                dropped['out_of_window'] += 1
                continue
            content = (parsed or {}).get('content') or ''
            if len(content) < 200:
                dropped['thin_body'] += 1
                continue
            kept.append({
                'keylist_seq': seq,
                'keylist_event': item['事件/节点'],
                'keylist_date': item['时间'],
                'title': parsed['title'],
                'pub_time': parsed['pub_time'],
                'content': content,
                'url': parsed['url'],
                'source': '缅甸缅华网',
                'source_website': parsed.get('source_website') or '缅甸缅华网',
                'author': parsed.get('author', ''),
                'language': 'zh',
                'word_hits': hits,
                'char_count': len(content),
                'listed_on_page': page,
                'crawled_at': datetime.now().isoformat(),
            })
        if len(kept) >= per_event:
            break
    kept.sort(key=lambda x: (-len(x['word_hits']), -x['char_count']))
    kept = kept[:per_event]
    log.append('   候选 %d 命中 %d 丢弃 %s' % (cand, len(kept), dict(dropped)))
    return kept


def collect_spread(fetcher, crawler, year, per_year, scan_pages, page_cache, fixed, log):
    """按年份铺开采：不管清单关键词，只要正文够长、含中文、发表日在该年。

    动机（2026-12-16 实测）：库里尚未用过的中文长文 242 篇全部集中在 2026-08~12 五个月，
    直接凑批次会让留出集没有时段多样性。

    为什么分窗口：实测每页约跳 44 个文章 ID、每天约 18 个 ID，所以 40 页只能覆盖约 3 个月；
    单点向后扫会把整年样本全堆在年末。改成年内分 6 个双月窗口各自定位页码轮采。
    """
    windows = [((m, m + 1) if m + 1 <= 12 else (m, 12)) for m in (1, 3, 5, 7, 9, 11)]
    per_window = max(2, per_year // len(windows) + 1)
    kept, dropped = [], Counter()
    for m0, m1 in windows:
        lo = date(year, m0, 1)
        hi = date(year, m1, min(28, [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m1 - 1]))
        start_page = locate_page(fetcher, date_to_id(hi), page_cache, fixed)
        got = 0
        for offset in range(max(8, scan_pages // 4)):
            if got >= per_window:
                break
            page = start_page + offset
            if page > PAGE_MAX:
                break
            if page not in page_cache:
                r = fetcher.get(page_url(page))
                page_cache[page] = parse_list_page(r.text, fixed) if r is not None else []
            rows = page_cache[page]
            if not rows:
                dropped['empty_page'] += 1
                continue
            if rows[0][0] < date_to_id(lo) - 400:
                break
            for aid, title in rows:
                if got >= per_window:
                    break
                d, parsed = real_date(fetcher, aid, crawler)
                if d is None:
                    dropped['no_date'] += 1
                    continue
                if not (lo <= d <= hi):
                    dropped['out_of_window'] += 1
                    continue
                content = (parsed or {}).get('content') or ''
                if len(content) < 500:
                    dropped['thin_body'] += 1
                    continue
                kept.append({
                    'keylist_seq': 'spread-%s' % year,
                    'keylist_event': '年度铺开采样',
                    'keylist_date': d.isoformat(),
                    'title': parsed['title'],
                    'pub_time': parsed['pub_time'],
                    'content': content,
                    'url': parsed['url'],
                    'source': '缅甸缅华网',
                    'source_website': parsed.get('source_website') or '缅甸缅华网',
                    'author': parsed.get('author', ''),
                    'language': 'zh',
                    'word_hits': [],
                    'char_count': len(content),
                    'listed_on_page': page,
                    'crawled_at': datetime.now().isoformat(),
                })
                got += 1
    # 同月不超两篇，把样本在月份上摊开
    per_month, picked = Counter(), []
    for row in sorted(kept, key=lambda x: x['pub_time']):
        if len(picked) >= per_year:
            break
        month = row['pub_time'][:7]
        if per_month[month] >= 2:
            continue
        per_month[month] += 1
        picked.append(row)
    log.append('年份 %s | 候选 %d | 摊开后保留 %d | 覆盖月份 %d | 丢弃 %s' % (
        year, len(kept), len(picked), len({r['pub_time'][:7] for r in picked}), dict(dropped)))
    return picked


def promote(out_dir):
    """人工审定后把隔离区数据放行到 DATA_ROOT/raw（带 load_raw_news 认的前缀）。"""
    from utils.config import get_data_paths
    raw = Path(get_data_paths()['raw'])
    files = sorted(Path(out_dir).glob('keylist_backfill_*.json')) + \
        sorted(Path(out_dir).glob('keylist_spread_*.json'))
    if not files:
        print('隔离区里没有待放行文件', flush=True)
        return
    total = 0
    for src in files:
        rows = json.loads(src.read_text(encoding='utf-8'))
        dst = raw / ('myanmar_news_keylist_%s' % src.name.split('_', 2)[-1])
        existing = json.loads(dst.read_text(encoding='utf-8')) if dst.exists() else []
        seen = {e.get('url') for e in existing}
        added = [r for r in rows if r.get('url') not in seen]
        existing.extend(added)
        dst.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding='utf-8')
        total += len(added)
        print('%s -> %s（新增 %d 条，累计 %d）' % (src.name, dst, len(added), len(existing)),
              flush=True)
    print('已放行 %d 条。这些是 2018-2025 的历史正文，重跑 pipeline 会回溯改变日指标序列，' % total,
          flush=True)
    print('     请先对照 docs/ 里的基线数字再决定是否重算。', flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--list', default=str(DEFAULT_LIST))
    ap.add_argument('--events', default='all', help='序号列表（逗号分隔）或 all')
    ap.add_argument('--days', type=int, default=12, help='事件窗口半宽（天）')
    ap.add_argument('--per-event', type=int, default=10, help='单项最多收录篇数')
    ap.add_argument('--scan-pages', type=int, default=40, help='每项向后扫页数')
    ap.add_argument('--sleep', type=float, default=0.35, help='单次请求间隔基准秒')
    ap.add_argument('--proxy', action='store_true', help='缅华网为国内源默认直连')
    ap.add_argument('--out', default=str(DEFAULT_OUT))
    ap.add_argument('--dry-run', action='store_true', help='只出计划不落盘')
    ap.add_argument('--promote', action='store_true', help='把已审定数据从隔离区放行到 raw')
    ap.add_argument('--spread', default=None,
                    help='年度铺开模式：逗号分隔年份（如 2021,2022,2023,2024），不看清单关键词')
    ap.add_argument('--per-year', type=int, default=12, help='铺开模式每年目标篇数')
    args = ap.parse_args()

    if args.promote:
        promote(Path(args.out))
        return

    items = load_keylist(Path(args.list))
    if args.events.strip().lower() != 'all':
        want = {s.strip() for s in args.events.split(',') if s.strip()}
        items = [it for it in items if it['序号'] in want]

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    from data.crawler import NewsCrawler
    fetcher = Fetcher(args.proxy, args.sleep)
    crawler = NewsCrawler()
    page_cache, log, all_rows = {}, [], []
    fixed = discover_fixed_ids(fetcher)
    print('识别出分页无关的固定条目 %d 个' % len(fixed), flush=True)

    if args.spread:
        years = [int(y) for y in re.split(r'[,\s]+', args.spread) if y.strip().isdigit()]
        print('年度铺开模式：%s，每年目标 %d 篇' % (years, args.per_year), flush=True)
        for year in years:
            kept = collect_spread(fetcher, crawler, year, args.per_year,
                                  args.scan_pages, page_cache, fixed, log)
            all_rows.extend(kept)
            print('\n'.join(log[-2:]), flush=True)
        stamp = datetime.now().strftime('%Y%m%d')
        data = out_dir / ('keylist_spread_%s.json' % stamp)
        existing = json.loads(data.read_text(encoding='utf-8')) if data.exists() else []
        seen = {e.get('url') for e in existing}
        merged = existing + [r for r in all_rows if r['url'] not in seen]
        data.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding='utf-8')
        (out_dir / ('spread_report_%s.md' % stamp)).write_text(
            '# 年度铺开补采 %s\n\n```\n%s\n```\n\n新增 %d 篇，累计 %d 篇\n'
            % (stamp, '\n'.join(log), len(all_rows), len(merged)), encoding='utf-8')
        print('铺开补采 %d 篇（累计 %d）写入 %s' % (len(all_rows), len(merged), data), flush=True)
        print('注意：仍在隔离区，不进 raw、不参与评分；确认后用 --promote 放行。', flush=True)
        return

    print('待处理事件项 %d 个，窗口半宽 %d 天，单项上限 %d 篇' % (
        len(items), args.days, args.per_event), flush=True)
    for item in items:
        kept = collect_event(fetcher, crawler, item, args.days, args.per_event,
                             args.scan_pages, page_cache, fixed, log)
        all_rows.extend(kept)
        print('\n'.join(log[-2:]), flush=True)

    stamp = datetime.now().strftime('%Y%m%d')
    report = out_dir / ('report_%s.md' % stamp)
    body = ['# 关键事件清单定向补采报告 %s' % stamp, '',
            '- 窗口半宽 %d 天，单项上限 %d 篇，请求统计 %s' % (
                args.days, args.per_event, dict(fetcher.stats)), '',
            '## 逐项', '', '```'] + log + ['```', '',
            '## 收录 %d 篇' % len(all_rows), '']
    body.append('| 序号 | 发布日期 | 命中词 | 字数 | 标题 |')
    body.append('| --- | --- | --- | --- | --- |')
    for row in all_rows:
        body.append('| %s | %s | %s | %d | %s |' % (
            row['keylist_seq'], row['pub_time'][:10], '/'.join(row['word_hits']),
            row['char_count'], row['title'][:40].replace('|', '｜')))
    report.write_text('\n'.join(body) + '\n', encoding='utf-8')

    if args.dry_run:
        print('dry-run：未落盘数据，仅写报告', report, flush=True)
        return
    data = out_dir / ('keylist_backfill_%s.json' % stamp)
    existing = []
    if data.exists():
        existing = json.loads(data.read_text(encoding='utf-8'))
    seen = {e['url'] for e in existing}
    merged = existing + [r for r in all_rows if r['url'] not in seen]
    data.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding='utf-8')
    print('新增 %d 篇（累计 %d）写入隔离区 %s' % (len(all_rows), len(merged), data), flush=True)
    print('报告 %s' % report, flush=True)
    print('注意：数据未进入 DATA_ROOT/raw，不参与评分链路；确认质量后用 --promote 放行。',
          flush=True)


if __name__ == '__main__':
    main()
