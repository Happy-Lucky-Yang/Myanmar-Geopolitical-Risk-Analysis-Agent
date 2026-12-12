# -*- coding: utf-8 -*-
"""从「无标注」新闻正文里学中文机构/人名的构词模式，产出可审的角色词典。

动机：analyzer/ner.py 的中文回退终点是 gazetteer 词典的字面包含匹配，词典里没有的机构与
人名一律抽不出来——批次1 实测 organizations F1 0.170、persons 0.119，瓶颈在覆盖而非算法。

防泄漏：本脚本只读两类文本——已审地名库、以及**剔除了全部标注与候选正文之后的库内新闻**。
排除集按正文指纹匹配，宁可多剔不可漏剔。生成结果里每条都带文档频次与上下文样例，人工
抽查后再决定是否放宽门槛；低置信候选只登记不参与抽取。

用法：
    python scripts/build_role_lexicon.py                # 生成并打印摘要
    python scripts/build_role_lexicon.py --min-df 5     # 调整入典门槛
"""
import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding='utf-8')

OUT_PATH = ROOT / 'data' / 'static' / 'role_lexicon.json'
GAZETTEER = ROOT / 'data' / 'static' / 'gazetteer.json'
NEWS_PREFIXES = ('myanmar_news_', 'gdelt_news_', 'myanmar_now_', 'rss_news_',
                 'keylist_backfill_', 'historical_events_')
# 标注与候选正文的排除机制与别名表生成器共用同一实现（utils.annotation_guard），
# 避免两处口径漂移；不在源码里写死本机绝对路径（仓库公开）。
from utils.annotation_guard import (  # noqa: E402
    annotation_file_names, annotation_text_keys, learning_bodies)

ORG_SUFFIXES = (
    '委员会', '人民代表大会', '议会', '国会', '政府', '联盟', '同盟', '阵线',
    '组织', '机构', '协会', '商会', '工会', '联合会', '基金会', '研究中心',
    '研究所', '研究院', '学院', '大学', '学校', '医院', '银行', '公司', '集团',
    '事务所', '电视台', '电台', '报社', '通讯社', '杂志社', '日报', '周刊',
    '办公厅', '办公室', '办事处', '代表处', '秘书处', '发言人办公室',
    '工作组', '指挥部', '司令部', '军区', '海关', '交易所', '保安营',
    '部队', '防卫军', '独立军', '同盟军', '民族军', '警察部队', '武装部队',
    '大使馆', '领事馆', '法院', '检察院', '总署', '稻米局', '移民局',
)
# 这些后缀指的是行政区划而非机构，归入 locations，否则会制造 1 个 FP + 1 个 FN
PLACE_SUFFIXES = ('专区', '县区', '镇区', '特区', '邦', '省', '市')
# 只保留真正的称谓/职务：把人名（敏昂莱、昂山）混进头衔表会把后接的动词当成人名，
# 把「代表」一类歧义职业词混进来会抽出「素季会面」这类串
PERSON_TITLES = (
    '吴', '杜', '总统', '副总统', '总理', '副总理', '主席', '国务资政', '部长',
    '副部长', '总司令', '副总司令', '司令', '大将', '将军', '准将', '上校',
    '议员', '大使', '总领事', '特使', '发言人', '秘书长', '博士', '教授',
    '法官', '市长', '州首席部长', '检察官', '代理总统',
)
# 人名右侧的强证据：言语/动作动词或外文本名括注，缺一律不收
PERSON_RIGHT = (
    '表示', '称', '说', '指出', '强调', '介绍', '透露', '宣布', '会见', '会晤',
    '出席', '参加', '访问', '抵达', '前往', '当选', '任命', '就任', '辞职',
    '发表', '接受', '呼吁', '承诺', '要求', '回应', '谈到', '说道', '讲话',
)
# 捕获串自身含这些字时多为动词/量词片段而非姓名
PERSON_BAD = set('表示说称会面谈道出点调究职务务员表向与和的了是在请将为已这那等')
# 出现在候选串里即判为噪声：虚词、时间单位、量词、常见动词、指代词
STOP_CHARS = set('的了和与或在是将为已年月份日时这那等有被从对并之与及其等我你他她它'
                 '该其此每各仍再又便且约超下至由对归于')
# 新闻行套语开头：这类串几乎一定是正则向左多吃了半句
ORG_BAD_STARTS = (
    '英文版', '中文版', '日报', '报道', '媒体', '目前', '相关', '接近', '占', '全',
    '各县', '期间', '上述', '以下', '该', '其中', '据悉', '同时', '另外', '此外',
    '本报', '据', '以下', '所有', '每', '各', '本', '其', '此', '同', '约', '包',
)
CJK = r'\u4e00-\u9fff'
ORG_PAT = re.compile(r'[%sA-Za-z0-9（）()·、\-]{2,18}?(?:%s)' % (
    CJK, '|'.join(sorted(set(ORG_SUFFIXES), key=len, reverse=True))))
TITLE_PAT = re.compile(r'(?:%s)\s*([%s]{2,5})(?![%s])' % (
    '|'.join(sorted(set(PERSON_TITLES), key=len, reverse=True)), CJK, CJK))
TITLE_RIGHT_PAT = re.compile(r'(?:%s)' % '|'.join(PERSON_RIGHT))
PLACE_PAT = re.compile(r'[%sA-Za-z0-9（）()·\-]{2,12}?(?:%s)' % (
    CJK, '|'.join(PLACE_SUFFIXES)))
# 「来源：NP新闻」「来源：十一新闻周刊」是本站最稳定的媒体名模式
SOURCE_PAT = re.compile(r'来源\s*[：:]\s*([\u4e00-\u9fffA-Za-z0-9 ]{2,20})')
GLOSS_PAT = re.compile(r'([%s]{2,8})\s*[（(]\s*((?:[A-Za-z][A-Za-z .\'’\-]{2,32})|[\u1000-\u109f\u0020]{2,40})\s*[)）]' % CJK)
# 人名尾部不能被称谓吃掉：标注规范明确「只写人名本身，不带职务」
PERSON_TAIL = re.compile(r'(?:博士|阁下|上将|中将|少将|将军|部长|秘书长|主席|总理|总统|司令|议员|大使|主任|长官|州长|市长)+$')
# 泛指量词/集合词开头的地名串不是专有地名
PLACE_BAD_STARTS = ('占', '全', '各', '内', '四', '三', '五', '六', '七', '八', '九', '十',
                    '两', '本', '该', '上', '下', '所', '每', '约', '媒', '目', '近', '下')


def strip_honor(name):
    """剥掉吴/杜等缅文敬称，得到裸名；与 analyzer.entity_alias 同一取向。"""
    for head in ('吴', '杜'):
        if name.startswith(head) and len(name) > 3:
            return name[len(head):]
    return name


MYANMAR_SCRIPT = re.compile(r'[\u1000-\u109f]')


def norm(text):
    return ' '.join((text or '').split()).casefold()


def annotation_texts():
    """标注/候选正文指纹——词典学习必须避开它们。"""
    return annotation_text_keys(), annotation_file_names()


def load_corpus(excluded):
    from utils.config import get_data_paths
    raw = Path(get_data_paths()['raw'])
    rows = []
    for f in sorted(raw.glob('*.json')):
        if not f.name.startswith(NEWS_PREFIXES):
            continue
        try:
            data = json.loads(f.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if isinstance(data, list):
            rows.extend(r for r in data if isinstance(r, dict))
    docs = learning_bodies(rows, excluded, min_len=120, require_cjk=True)
    return docs, len(rows) - len(docs)


def known_place_names():
    """锚定点：已审地名库（中文）+ NER 现有词典里的 ns/nt 词。

    gazetteer.json 只覆盖缅甸境内省县，故需叠加 ner.py 的通用邻国与机构词：
    「中国驻缅甸大使馆」一类因而能被认出，无专名开头的句子片段则被保守拒掉。
    """
    names = set()
    if GAZETTEER.exists():
        data = json.loads(GAZETTEER.read_text(encoding='utf-8'))
        for e in data.get('entries') or []:
            if not isinstance(e, dict):
                continue
            for val in [e.get('name_zh')] + list(e.get('aliases') or []):
                if isinstance(val, str) and 2 <= len(val) <= 12 and re.search('[%s]' % CJK, val):
                    names.add(val.strip())
    try:
        from analyzer.ner import JIEBA_GEO_DICT
        for word, _flag in JIEBA_GEO_DICT:
            names.add(word)
    except Exception as exc:  # noqa: BLE001
        print('警告：未能加载 NER 内置词典，锚定点会变窄（%s）' % type(exc).__name__)
    return names


def anchored(cand, places):
    """候选开头是已知专名或大写缩写时，才当作真机构名。

    正则向左延伸至多会吃到半个句子（“申请人可通过电子邮件联系…大使馆”），
    这类串没有专名开头，拒掉比误收划算：宁可少几个召回，不能把句子当机构。
    """
    if re.match(r'^[A-Z]{2,6}', cand):
        return True
    for p in places:
        if len(p) >= 2 and cand.startswith(p):
            return True
    return False


def clean_org(cand, places):
    if len(cand) < 4 or len(cand) > 20:
        return False
    if any(ch in STOP_CHARS for ch in cand):
        return False
    if cand.startswith(ORG_BAD_STARTS):
        return False
    if '（' in cand or '(' in cand:
        return False            # 带外文括注的多为“地名+括注”拼盘
    for p in places:
        if cand.startswith(p) and len(cand) - len(p) < 3:
            return False
    return True


def clean_person(cand):
    if len(cand) < 2 or len(cand) > 5:
        return False
    if any(ch in PERSON_BAD for ch in cand):
        return False
    if cand.startswith(ORG_BAD_STARTS):
        return False
    return True


def harvest_persons(docs):
    """只收「头衔+名+言语动词」或「头衔+名+外文括注」的双侧证据串。"""
    df, examples, evidence = Counter(), defaultdict(list), {}
    for body in docs:
        hits = set()
        for m in TITLE_PAT.finditer(body):
            cand = m.group(1)
            tail = body[m.end():m.end() + 6]
            head = body[max(m.start() - 14, 0):m.start()]
            has_gloss = (tail.startswith(('（', '('))
                         or bool(MYANMAR_SCRIPT.match(tail.lstrip(' （('))))
            if not (has_gloss or TITLE_RIGHT_PAT.match(tail)):
                continue
            cand = PERSON_TAIL.sub('', cand)
            if not clean_person(cand):
                continue
            hits.add(cand)
            # 外文括注是最强证据，同一候选取最强
            if evidence.get(cand) != 'gloss':
                evidence[cand] = 'gloss' if has_gloss else 'verb'
            if len(examples[cand]) < 2:
                examples[cand].append((head + cand + tail).replace('\n', ' ')[:70])
        for cand in hits:
            df[cand] += 1
    return df, examples, evidence


def count_df(docs, pat, group=0):
    df, examples = Counter(), defaultdict(list)
    for body in docs:
        hits = set()
        for m in pat.finditer(body):
            cand = m.group(group) if group else m.group(0)
            cand = cand.strip('、（）()· ')
            hits.add(cand)
            if len(examples[cand]) < 2:
                s = max(m.start() - 12, 0)
                examples[cand].append(body[s:m.end() + 12].replace('\n', ' '))
        for cand in hits:
            df[cand] += 1
    return df, examples


def clean_place(cand):
    if len(cand) < 3 or len(cand) > 12:
        return False
    if any(ch in STOP_CHARS for ch in cand):
        return False
    if cand.startswith(PLACE_BAD_STARTS):
        return False
    if re.search(r'[A-Za-z0-9()（）]', cand):
        return False            # 残括注交给别名表，不带着半个括号入典
    return True


def build(min_df, min_person_df):
    excluded, files = annotation_texts()
    docs, dropped = load_corpus(excluded)
    places = known_place_names()
    meta = {
        'version': 'role-lexicon-v1',
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'corpus_docs': len(docs),
        'corpus_excluded_by_annotation': dropped,
        'annotation_exclusion_fingerprints': len(excluded),
        # 产物会随公开仓库分发，只记文件名不记绝对路径（否则会泄露本机目录）
        'exclusion_files': sorted(files),
        'reads_annotation_labels': False,
        'min_df_org': min_df,
        'min_df_person': min_person_df,
    }
    org_df, org_ex = count_df(docs, ORG_PAT)
    per_df, per_ex, per_ev = harvest_persons(docs)
    place_df, place_ex = count_df(docs, PLACE_PAT)
    src_df, src_ex = count_df(docs, SOURCE_PAT, group=1)
    gloss_pairs = Counter()
    for body in docs:
        for zh, _latin in set(GLOSS_PAT.findall(body)):
            gloss_pairs[zh] += 1

    orgs, orgs_review = {}, {}
    for cand, df in org_df.items():
        if df < min_df or not clean_org(cand, places):
            continue
        row = {'df': df, 'examples': org_ex[cand][:2]}
        # 专名开头才入典，其余留在待审区供人工挑
        if anchored(cand, places):
            orgs[cand] = row
        else:
            orgs_review[cand] = row
    # 「来源：」抽出来的是媒体名，后缀多为“新闻/网/社”，不被 ORG_SUFFIXES 覆盖
    for cand, df in src_df.items():
        cand = cand.strip()
        if df >= 3 and 2 <= len(cand) <= 16 and cand not in orgs:
            if not any(ch in STOP_CHARS for ch in cand):
                orgs[cand] = {'df': df, 'examples': src_ex[cand][:2], 'rule': 'source-line'}

    persons, review = {}, {}
    for cand, df in per_df.items():
        if df < min_person_df:
            continue
        row = {'df': df, 'examples': per_ex[cand][:2], 'evidence': per_ev.get(cand, 'verb')}
        # 外文括注直接采信；仅靠言语动词的需多几篇佐证，否则进待审
        if row['evidence'] == 'gloss' or df >= min_person_df * 2 or cand in places:
            persons[cand] = row
            # 正文常常只写裸名不带「吴/杜」，两种写法都收录；
            # 比对层 canonical_entity 会把它们归一到同一人
            bare = strip_honor(cand)
            if len(bare) >= 3 and bare != cand and not any(ch in STOP_CHARS for ch in bare):
                persons.setdefault(bare, {**row, 'alias_of': cand})
        else:
            review[cand] = row

    locs, locs_review = {}, {}
    for cand, df in place_df.items():
        if df < min_df or cand in places or not clean_place(cand):
            continue
        row = {'df': df, 'examples': place_ex[cand][:2]}
        # 地名会影落点与地图图层，同样要求专名开头，不收「输送往仰光市」这类半句
        if anchored(cand, places):
            locs[cand] = row
        else:
            locs_review[cand] = row

    payload = {**meta,
               'organizations': orgs, 'organizations_needs_review': orgs_review,
               'persons': persons, 'persons_needs_review': review,
               'locations': locs, 'locations_needs_review': locs_review}
    return payload


def strip_examples(payload):
    """拆出上下文样例：入库件只留词条与频次，样例另存本地复核件。

    examples 是新闻正文片段，而 data/static/ 会随公开仓库分发；
    项目已有约定是第三方新闻内容不分发，所以把复核证据留在仓库外。
    """
    review = {}
    for key in ('organizations', 'organizations_needs_review', 'persons',
                'persons_needs_review', 'locations', 'locations_needs_review'):
        kept, snaps = {}, []
        for name, row in (payload.get(key) or {}).items():
            snaps.append({'name': name, **(row if isinstance(row, dict) else {})})
            kept[name] = {k: v for k, v in (row or {}).items() if k != 'examples'}
        if key in payload:
            payload[key] = kept
        if snaps:
            review[key] = snaps
    return review


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--min-df', type=int, default=5, help='机构入典的文档频次门槛')
    ap.add_argument('--min-person-df', type=int, default=4, help='人名的文档频次门槛')
    ap.add_argument('--out', default=str(OUT_PATH))
    args = ap.parse_args()

    payload = build(args.min_df, args.min_person_df)
    review = strip_examples(payload)
    review_path = ROOT / 'storage' / 'role_lexicon_review.json'
    review_path.parent.mkdir(parents=True, exist_ok=True)
    review_path.write_text(json.dumps({'meta': payload, 'entries': review},
                                      ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    Path(args.out).write_text(text + '\n', encoding='utf-8')
    print('语料正文 %d 篇（因出现在标注/候选文件而剔除 %d 篇）' % (
        payload['corpus_docs'], payload['corpus_excluded_by_annotation']))
    print('排除指纹 %d 条，来自 %d 个标注文件' % (
        payload['annotation_exclusion_fingerprints'], len(payload['exclusion_files'])))
    print('机构 %d 条（待审 %d），人名 %d 条（待审 %d），地名 %d 条（待审 %d）' % (
        len(payload['organizations']), len(payload['organizations_needs_review']),
        len(payload['persons']),
        len(payload['persons_needs_review']), len(payload['locations']),
        len(payload['locations_needs_review'])))
    # 上下文样例已从入库件剔掉，摘要打印改从本地复核件取
    def snaps(key):
        return {r['name']: (r.get('examples') or ['']) for r in review.get(key) or []}

    person_snaps, review_snaps = snaps('persons'), snaps('persons_needs_review')
    lines = ['', '## 机构（按 df）', '']
    for name in sorted(payload['organizations'], key=lambda k: -payload['organizations'][k]['df'])[:25]:
        lines.append('  %-24s df=%d' % (name, payload['organizations'][name]['df']))
    lines += ['', '## 人名', '']
    for name in sorted(payload['persons'], key=lambda k: -payload['persons'][k]['df'])[:20]:
        lines.append('  %-10s df=%d  %s' % (name, payload['persons'][name]['df'],
                                           person_snaps.get(name, [''])[0][:40]))
    lines += ['', '## 人名待审', '']
    for name in sorted(payload['persons_needs_review'],
                       key=lambda k: -payload['persons_needs_review'][k]['df'])[:20]:
        v = payload['persons_needs_review'][name]
        lines.append('  %-10s df=%d  %s' % (name, v['df'], review_snaps.get(name, [''])[0][:40]))
    lines += ['', '## 地名', '']
    for name in sorted(payload['locations'], key=lambda k: -payload['locations'][k]['df'])[:20]:
        lines.append('  %-16s df=%d' % (name, payload['locations'][name]['df']))
    (ROOT / 'logs' / '_role_lexicon_view.txt').write_text('\n'.join(lines) + '\n',
                                                        encoding='utf-8')
    print('摘要写入 logs/_role_lexicon_view.txt')
    print('写入', args.out)


if __name__ == '__main__':
    main()
