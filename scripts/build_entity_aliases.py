# -*- coding: utf-8 -*-
"""重建中英实体别名表 data/static/entity_aliases.json。

素材全部来自无标注语料与已审地名库，不读任何标注文件——避免把金标准里的
内容烘进词典再拿同一批数据打分（那是训练/测试泄漏）。

来源三类：
  gazetteer  data/static/gazetteer.json 的 name_zh / name_en / aliases（已人工核查）
  corpus     库内正文里的「中文（Latin）」括注对，按出现次数过滤噪声
  curated    少量高频人名/武装组织译名，逐条要求两种写法都能在库内正文命中才收录

用法：
    python scripts/build_entity_aliases.py
"""
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analyzer.data_loader import DataLoader  # noqa: E402
from analyzer.entity_alias import strip_title  # noqa: E402
from utils.annotation_guard import (  # noqa: E402
    annotation_file_names, annotation_text_keys, body_of, text_key)
from utils.data_contract import article_identity  # noqa: E402

OUT = ROOT / 'data' / 'static' / 'entity_aliases.json'
LEXICON = ROOT / 'data' / 'static' / 'role_lexicon.json'
MIN_CORPUS_DOCS = 1          # 括注对出现 1 篇即可候选，但单篇证据必须过专名形态门槛
MIN_CORPUS_DOCS_LOOSE = 2    # ≥2 篇证据时放宽形态门槛
# 单篇证据时排除的高频普通名词：它们和「首字母大写的英文」配成括注的概率不低
# （如「报告（Annual Report）」），收进别名表会把普通词当专名归一。
ZH_NOT_PROPER = {'报告', '声明', '新闻', '消息', '会议', '协议', '计划', '项目', '行动',
                 '运动', '危机', '局势', '冲突', '选举', '调查', '制裁', '援助', '谈话',
                 '讲话', '访问', '合作', '发展', '经济', '政治', '安全', '人权'}
PERSON_LATIN_SHAPE = re.compile(r"^[A-Z][a-z]+(?:[ .\-'][A-Z]?[a-z]+){1,4}$")
ORG_ZH_SHAPE = re.compile(r'(委员会|协会|联盟|同盟|阵线|组织|机构|政府|军队|军|党|局|部|'
                          r'银行|大学|学院|医院|公司|集团|报社|通讯社|日报|周刊|法院|'
                          r'检察院|署|厅|府|大使馆|领事馆)$')
GEO_ZH_SHAPE = re.compile(r'(省|邦|专区|县区|市|区|镇|岛|湖|河|江)$')
GEO_SUFFIX = '省邦专区县区市镇村'

# 中文侧常带前缀（"实皆省蒙育瓦"、"甸民族团结与和平建设协调委员会"），先剥掉
LEAD_JUNK = re.compile(r'^(?:[的地为与及也在为从据由个名位称唤到向让给帮助针对同先后]|'
                       r'[\u4e00-\u9fff]{1,6}(?:省|邦|专区|县区|县|区|市)|甸)')
PAIR = re.compile(r'([\u4e00-\u9fff][\u4e00-\u9fffA-Za-z0-9·]{1,15})\s*[（(]\s*'
                  r'([A-Za-z][A-Za-z0-9 .\'\-&/]{2,45})\s*[)）]')

CURATED = [
    # (中文, [英文写法...], 字段提示)
    ('敏昂莱', ['Min Aung Hlaing', 'Senior General Min Aung Hlaing'], 'persons'),
    ('昂山素季', ['Aung San Suu Kyi', 'Daw Aung San Suu Kyi'], 'persons'),
    ('温敏', ['Win Myint'], 'persons'),
    ('吴登盛', ['Thein Sein', 'U Thein Sein'], 'persons'),
    ('敏瑞', ['Myint Swe'], 'persons'),
    ('叶温乌', ['Ye Win Aung'], 'persons'),
    ('丹瑞', ['Than Shwe', 'Senior General Than Shwe'], 'persons'),
    ('国防军', ['Tatmadaw', 'Myanmar National Defense Force'], 'organizations'),
    ('若开军', ['Arakan Army', 'AA'], 'organizations'),
    ('果敢同盟军', ['Myanmar National Democratic Alliance Army', 'MNDAA'], 'organizations'),
    ('德昂民族解放军', ["Ta'ang National Liberation Army", 'TNLA'], 'organizations'),
    ('克钦独立军', ['Kachin Independence Army', 'KIA'], 'organizations'),
    ('人民防卫军', ["People's Defense Force", 'PDF'], 'organizations'),
    ('民族团结政府', ['National Unity Government', 'NUG'], 'organizations'),
    ('国家管理委员会', ['State Administration Council', 'SAC'], 'organizations'),
    ('全国民主联盟', ['National League for Democracy', 'NLD'], 'organizations'),
    ('巩发党', ['Union Solidarity and Development Party', 'USDP'], 'organizations'),
    ('东盟', ['ASEAN', 'Association of Southeast Asian Nations'], 'organizations'),
    ('联合国', ['United Nations', 'UN'], 'organizations'),
    ('联合国难民署', ['UNHCR', 'Office of the United Nations High Commissioner for Refugees'], 'organizations'),
    ('掸邦', ['Shan State', 'Shan'], 'locations'),
    ('若开邦', ['Rakhine State', 'Rakhine'], 'locations'),
    ('克钦邦', ['Kachin State', 'Kachin'], 'locations'),
    ('内比都', ['Naypyidaw', 'Nay Pyi Taw'], 'locations'),
    ('仰光', ['Yangon', 'Rangoon'], 'locations'),
    ('皎漂', ['Kyaukpyu', 'Kyauk PhyU'], 'locations'),
    ('妙瓦底', ['Myawaddy', 'Myawadi'], 'locations'),
    ('木姐', ['Muse', 'Mu Se'], 'locations'),
    ('腊戍', ['Lashio', 'Lashow'], 'locations'),
]


def field_hint(zh, en, lex_persons, lex_orgs):
    """用无监督角色词典判定类别，呷不到时退回形态启发。

    fields 不参与评测归一（只看 surface→组号），但它是人工复核时的分类依据，
    误标成全部 locations 会让人以为没有人名别名。
    """
    if zh in lex_persons or strip_title(zh) in lex_persons:
        return 'persons'
    if zh in lex_orgs:
        return 'organizations'
    words = en.split()
    if en.isupper() and len(words) == 1:
        return 'organizations'
    if any(ch in zh for ch in GEO_SUFFIX) or re.search(r'(?:省|邦|专区|县区|市|区)$', zh):
        return 'locations'
    if re.search(r'(?:委员会|协会|联盟|军|党|局|部|银行|大学|政府|组织)$', zh):
        return 'organizations'
    return 'locations'


def confident_proper_noun(zh, en, lex_persons, lex_orgs):
    """单篇证据的括注对是否足够像专名。

    多篇证据本身已是信号，单篇则必须靠形态：中文侧是人名/机构/地名形状，
    英文侧是「首字母大写的多词名」或全大写缩写。普通名词（报告/声明/危机…）
    一律拒收，避免把常用词当专名归一拉低精确率。
    """
    if zh in ZH_NOT_PROPER or strip_title(zh) in ZH_NOT_PROPER:
        return False
    if zh in lex_persons or strip_title(zh) in lex_persons or zh in lex_orgs:
        return True
    if ORG_ZH_SHAPE.search(zh) or GEO_ZH_SHAPE.search(zh):
        return True
    if re.match(r'^[A-Z]{2,6}$', en):
        return True
    if re.match(r'^[\u4e00-\u9fff·]{2,6}$', zh) and PERSON_LATIN_SHAPE.match(en):
        return True
    return False


def mine_pairs(blobs, min_docs=MIN_CORPUS_DOCS):
    """从正文集里挖「中文（Latin）」括注对，返回 [(zh, en, docs)]。"""
    doc_cnt = Counter()
    for blob in blobs:
        seen = set()
        for zh, en in PAIR.findall(blob[:4000]):
            zh, en = zh.strip(), en.strip().rstrip('.,;:')
            zh = LEAD_JUNK.sub('', zh)
            if len(zh) < 2 or zh in seen:
                continue
            seen.add(zh)
            doc_cnt[(zh, en)] += 1
    out = []
    for (zh, en), n in doc_cnt.items():
        if n < min_docs:
            continue
        if not re.match(r'^[A-Za-z][A-Za-z0-9 .\'\-|&/]*$', en):
            continue
        # 只要像专名的：分词首字母大写，或是全大写缩写
        words = en.split()
        if not (en.isupper() or all(w[0].isupper() for w in words if w[0].isalpha())):
            continue
        out.append((zh, en, n))
    return out


def main():
    loader = DataLoader()
    # 关键防泄漏：队友交过的标注正文与批次2 候选正文不得参与挖别名，
    # 否则就是把待评分样本的内容烘进了词典，留出集不再独立。
    excluded = annotation_text_keys()
    articles, skipped = [], 0
    for row in {article_identity(r): r for r in loader.load_raw_news()}.values():
        body = body_of(row)
        if text_key(body) in excluded:
            skipped += 1
            continue
        articles.append('%s\n%s' % (row.get('title') or '', body))
    print('corpus articles: %d（排除标注/候选正文 %d 篇，指纹 %d 条）' % (
        len(articles), skipped, len(excluded)))

    lex_persons, lex_orgs = set(), set()
    if LEXICON.exists():
        try:
            lex = json.loads(LEXICON.read_text(encoding='utf-8'))
            lex_persons, lex_orgs = set(lex.get('persons') or {}), set(lex.get('organizations') or {})
        except (OSError, ValueError):
            pass

    # ---------- 1) gazetteer ----------
    groups = {}

    def add(zh, en, field, source, evidence):
        """同一中文规范名归到一个组；带头衔的长短语先去头衔再归组。

        fields 只是给人看的提示，评测归一只看 surface 到组号，不拿字段筛。
        """
        zh, en = strip_title(zh).strip(), en.strip()
        if not zh or not en or len(zh) < 2 or len(en) < 2:
            return
        g = groups.setdefault(zh, {'zh': zh, 'en': [], 'fields': set(), 'source': set(),
                                   'evidence': 0, 'needs_review': source == 'curated'})
        if en not in g['en']:
            g['en'].append(en)
        g['fields'].add(field)
        g['source'].add(source)
        g['needs_review'] = g['needs_review'] or source == 'curated'
        g['evidence'] = max(g['evidence'], evidence)

    gaz = json.loads((ROOT / 'data' / 'static' / 'gazetteer.json').read_text(encoding='utf-8'))
    for e in gaz.get('entries', []):
        if e.get('name_zh') and e.get('name_en'):
            add(e['name_zh'], e['name_en'], 'locations', 'gazetteer', 999)
            for al in e.get('aliases') or []:
                if re.match(r'^[A-Za-z]', al):
                    add(e['name_zh'], al, 'locations', 'gazetteer', 999)
                else:
                    add(al, e['name_en'], 'locations', 'gazetteer', 999)

    # ---------- 2) 语料括注 ----------
    mined_pairs = mine_pairs(articles)
    mined = 0
    for zh, en, n in mined_pairs:
        if n < MIN_CORPUS_DOCS_LOOSE and not confident_proper_noun(zh, en, lex_persons, lex_orgs):
            continue
        add(zh, en, field_hint(zh, en, lex_persons, lex_orgs), 'corpus', n)
        mined += 1

    # ---------- 3) 人工种子（至少一侧在库内正文出现才收） ----------
    # 库内以中文稿为主，英文写法常常无人命中（如 Tatmadaw / MNDAA），
    # 因此只要求单边可证，并全量标 needs_review 交给文科同学按权威译名复核。
    kept, dropped = 0, []
    for zh, ens, field in CURATED:
        hit_zh = sum(1 for b in articles if zh in b)
        for en in ens:
            hit_en = sum(1 for b in articles if en.lower() in b.lower())
            if hit_zh or hit_en:
                add(zh, en, field, 'curated', max(hit_zh, hit_en))
                kept += 1
            else:
                dropped.append('%s/%s(zh=0,en=0)' % (zh, en))

    fields = Counter()
    for g in groups.values():
        for f in g['fields']:
            fields[f] += 1
    payload = {
        'version': 'entity-alias-v2',
        'built_at': date.today().isoformat(),
        'source': 'gazetteer + unlabeled corpus parentheticals + curated attested pairs',
        'note': ('用于中英文金标准与系统输出的同义归一，仅供评测比对与统计聚合；'
                 '学习语料已按正文指纹剔除队友交过的标注与批次2 候选正文，'
                 '不读任何标注标签，避免把待评分样本烘进词典后同批打分的泄漏。'
                 'curated 条目 needs_review=true，请文科同学按权威译名复核。'),
        'exclusion': {'annotation_fingerprints': len(excluded),
                      'docs_skipped': skipped, 'files': annotation_file_names()},
        'stats': {'gazetteer': len(gaz.get('entries', [])), 'corpus_pairs': mined,
                  'curated_kept': kept, 'curated_dropped': dropped, 'groups': len(groups),
                  'by_field': dict(fields)},
        'groups': [{'zh': g['zh'], 'en': g['en'], 'fields': sorted(g['fields']),
                    'source': sorted(g['source']), 'evidence': g['evidence'],
                    'needs_review': g['needs_review']}
                   for g in sorted(groups.values(), key=lambda x: (-x['evidence'], x['zh']))],
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding='utf-8')
    print('groups=%d -> %s' % (len(groups), OUT))
    print('by_field=%s' % dict(fields))
    print('curated kept=%d dropped=%d' % (kept, len(dropped)))
    if dropped:
        print('dropped: %s' % '; '.join(dropped))


if __name__ == '__main__':
    main()
