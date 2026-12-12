# -*- coding: utf-8 -*-
"""utils.policy_watch - 政策监测条目的类别归一与按周聚合

双边关系面板的政策层原本只是一列新闻标题，看不出节奏（roadmap P3 待办：
按周聚合 + 制裁/外交/经济分类着色）。这里只做纯文本分类，不接大模型、不改评分，
输入是已入库的标题与来源名，输出可直接被前端消费。

分类口径（按优先级取第一个命中，一句多题时以制裁为先，因为制裁强度是
本项目回测锚点 2025-05 部分解除制裁的核心信号）：
  sanction  制裁/禁令/列名/关税等强制性措施
  economy   投资/贸易/走廊/援助等经济议题
  diplomacy 会见/访问/声明/决议等外交动作
  other     以上都不沾（多为评论与追踪报道）
"""
import re
from collections import Counter
from datetime import date, timedelta

CATEGORY_ZH = {'sanction': '制裁施压', 'economy': '经济合作',
               'diplomacy': '外交往来', 'other': '其他动态'}

# 英文短词必须带词边界：aid\b 会命中 "said"、UN\b 会命中 "fun"、talks? 会命中 "stalk"，
# 这些误匹配会把一句普通表态归到经济类。
_PATTERNS = (
    ('sanction', re.compile(
        r'\bsanctions?\b|\bembargos?\b|\bblacklist\b|entity list|\bban on\b|'
        r'arms (?:transfer|embargo)|\btariffs?\b|\bpenalt|\bdesignat|'
        r'冻结资产|制裁|禁运|武器禁|列名|关税|实体清单|出口管制|管控清单', re.I)),
    ('economy', re.compile(
        r'\binvest\w*|\btrade\b|\bexports?\b|\bimports?\b|corridor|\beconomic\w*|'
        r'\baids?\b|\bassistance\b|\bloans?\b|\bbank\b|pipeline|business forum|'
        r'经济|投资|贸易|走廊|援助|贷款|管道|能源', re.I)),
    ('diplomacy', re.compile(
        r'\bvisits?\b|\bmeeting\b|\bmeets\b|\btalks\b|\bdialog\w*|\bambassador\w*|'
        r'\benvoy\b|\bministers?\b|\bpresident\b|\bstatement\b|resolut|\bcondemn\w*|'
        r'\bsummit\b|\bUN\b|\bASEAN\b|\bembassy\b|\bconsul\w*|\bdiplomat\w*|'
        r'会见|会晤|访问|会谈|声明|决议|谴责|大使|外交|磋商', re.I)),
)


def classify_policy(title):
    """返回 sanction/economy/diplomacy/other 之一（只看标题文本）。"""
    text = '%s' % (title or '')
    for name, pat in _PATTERNS:
        if pat.search(text):
            return name
    return 'other'


def week_start(iso_day):
    """YYYY-MM-DD -> 该周周一的 YYYY-MM-DD；解析失败返回 None（不猜日期）。"""
    try:
        d = date.fromisoformat(str(iso_day or '')[:10])
    except ValueError:
        return None
    return (d - timedelta(days=d.weekday())).isoformat()


def summarize_policy(items):
    """把政策条目按类别与周次聚合。

    :param items: [{date, title, source, url}]，日期为 YYYY-MM-DD
    :return: {'by_category': {...}, 'weekly': [...], 'undated': n}
    """
    counter = Counter()
    weekly = {}
    undated = 0
    for row in items:
        cat = row.get('category') or classify_policy(row.get('title'))
        counter[cat] += 1
        week = week_start(row.get('date'))
        if week is None:
            undated += 1                      # 无可靠日期的只计类别，不进周序列
            continue
        bucket = weekly.setdefault(week, {'week': week, 'total': 0,
                                          'sanction': 0, 'economy': 0,
                                          'diplomacy': 0, 'other': 0})
        bucket['total'] += 1
        bucket[cat] += 1
    ordered = [weekly[k] for k in sorted(weekly, reverse=True)]
    return {'by_category': {k: counter.get(k, 0) for k in CATEGORY_ZH},
            'weekly': ordered,
            'undated': undated}
