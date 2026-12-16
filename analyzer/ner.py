"""
analyzer.ner - 命名实体识别模块
支持中文（LAC）和英文（spaCy）文本的实体提取
提取地名、组织名、人名等实体，输出统一格式
"""
import re
import json
import os
import logging
import threading
from pathlib import Path
from typing import Dict, List

from analyzer.entity_alias import alias_fields  # noqa: E402

logger = logging.getLogger(__name__)

# 中文 NER：百度 LAC（首选，需 paddlepaddle）
try:
    from LAC import LAC
except Exception as exc:
    LAC = None
    logger.warning('[NER] 可选LAC加载失败: %s', type(exc).__name__)

# 中文 NER 回退：jieba 词性标注（纯 Python，全版本可用）
try:
    import jieba
    import jieba.posseg as pseg
except ImportError:
    jieba = None
    pseg = None

# 英文 NER：spaCy
try:
    import spacy
except ImportError:
    spacy = None

# 英文地名词典（gazetteer）：spaCy en_core_web_sm 对缅甸地名存在系统性误判，
# 实测把 Naypyitaw / Rakhine / Shan State 全部标为 PERSON，导致关系网络把首都显示成"人物"。
# 这里只收录通用地理常识（省邦、主要城市、邻国），命中即强制归为地点。
EN_GEO_GAZETTEER = {
    # 缅甸省邦
    'naypyitaw', 'nay pyi taw', 'yangon', 'mandalay', 'rakhine', 'arakans', 'arakan',
    'shan', 'kachin', 'karen', 'kayin', 'chin', 'mon', 'kayah', 'sagaing', 'magway',
    'bago', 'tanintharyi', 'ayeyarwady', 'irrawaddy',
    # 主要城市与口岸
    'sittwe', 'kyaukphyu', 'mrauk-u', 'muse', 'myitkyina', 'lashio', 'pathein',
    'hpa-an', 'loikaw', 'dawei', 'myeik', 'bagan', 'meiktila', 'taunggyi',
    'mawlamyine', 'monywa', 'pyay', 'mogok', 'hkamti', 'paletwa', 'buthidaung',
    'maungdaw', 'laukkai', 'kokang', 'wa state',
    # 国家与区域
    'myanmar', 'burma', 'thailand', 'china', 'india', 'bangladesh', 'laos',
    'malaysia', 'indonesia', 'singapore', 'vietnam', 'cambodia', 'philippines',
    'japan', 'south korea', 'russia', 'australia', 'united states', 'united kingdom',
    'france', 'germany', 'asean', 'yunnan', 'ruili', 'bangkok', 'beijing',
    'new delhi', 'dhaka', 'washington', 'jakarta', 'manila', 'hanoi', 'vientiane',
    'phnom penh', 'kuala lumpur', 'tokyo', 'seoul', 'moscow', 'london', 'paris',
    'berlin', 'geneva', 'new york', 'brussels', 'mekong', 'salween', 'chindwin',
    'gulf of bengal', 'indian ocean', 'andaman sea',
}
# 行政区后缀："Shan State"、"Rakhine Region" 剥离后缀后再查词典
EN_GEO_SUFFIXES = (' state', ' region', ' division', ' province', ' township', ' city', ' district')


def is_known_en_location(name) -> bool:
    """实体名是否为已知地名（含行政区后缀变体），用于纠正 spaCy 的 PERSON 误判。"""
    if not isinstance(name, str):
        return False
    key = ' '.join(name.lower().split()).strip(' .,')
    if not key:
        return False
    if key in EN_GEO_GAZETTEER:
        return True
    for suffix in EN_GEO_SUFFIXES:
        if key.endswith(suffix):
            stem = key[:-len(suffix)].strip()
            if stem in EN_GEO_GAZETTEER:
                return True
    return False

# 缅甸地缘政治词典（jieba 自定义词，提升实体识别召回）
# (词, 词性)  ns=地名 nr=人名 nt=机构
JIEBA_GEO_DICT = [
    # 地名/行政区
    ("缅甸", "ns"), ("仰光", "ns"), ("内比都", "ns"), ("掸邦", "ns"), ("克钦邦", "ns"),
    ("克伦邦", "ns"), ("若开邦", "ns"), ("钦邦", "ns"), ("克耶邦", "ns"), ("孟邦", "ns"),
    ("实皆省", "ns"), ("马圭省", "ns"), ("勃固省", "ns"), ("伊洛瓦底省", "ns"),
    ("德林达依省", "ns"), ("曼德勒", "ns"), ("腊戌", "ns"), ("木姐", "ns"), ("勐拉", "ns"),
    # 人名
    ("昂山素季", "nr"), ("敏昂莱", "nr"), ("登盛", "nr"), ("吴廷觉", "nr"),
    # 机构/组织/武装
    ("缅甸国防军", "nt"), ("若开军", "nt"), ("克钦独立军", "nt"), ("德昂民族解放军", "nt"),
    ("缅甸民族民主同盟军", "nt"), ("民族团结政府", "nt"), ("国家管理委员会", "nt"),
    ("东盟", "nt"), ("联合国", "nt"), ("欧盟", "nt"), ("世界银行", "nt"),
    ("三兄弟联盟", "nt"), ("佤邦联合军", "nt"),
    # —— 通用领域地名表（gazetteer）：邻国 / 主要城市 / 边境口岸 ——
    # 仅收录任何缅甸地缘系统都应具备的通用地理常识，不含特定报道的复合标签
    # （带斜杠/括号的机构全称、文章专属人名不纳入，避免过拟合与子串误报）
    ("中国", "ns"), ("泰国", "ns"), ("印度", "ns"), ("孟加拉国", "ns"),
    ("老挝", "ns"), ("越南", "ns"), ("柬埔寨", "ns"),
    ("妙瓦底", "ns"), ("毛淡棉", "ns"), ("蒲甘", "ns"), ("密支那", "ns"),
    ("皎漂", "ns"), ("大其力", "ns"), ("帕敢", "ns"), ("果敢", "ns"),
    ("南坎", "ns"), ("贵概", "ns"), ("瑞丽", "ns"),
    # —— 通用机构 / 政治组织 ——
    ("军政府", "nt"), ("联邦议会", "nt"), ("缅甸中央银行", "nt"),
    ("国际货币基金组织", "nt"),
    # —— 通用人名（历史与国家领导人，避免与更长人名构成子串冲突）——
    ("温敏", "nr"), ("奈温", "nr"), ("丹瑞", "nr"), ("吴努", "nr"),
    ("敏瑞", "nr"), ("索温", "nr"),
]
_jieba_dict_loaded = False

# 无监督角色词典（由 scripts/build_role_lexicon.py 从「无标注」正文学出）：
# JIEBA_GEO_DICT 是人工精选的小表（人名仅十个），语料里的「吴哥哥伦」「缅甸国家人权委员会」
# 一类根本不在表内，这是 persons F1 0.119 / organizations 0.170 的直接原因。
# 只取机构与人名两类：地名交给已审 gazetteer 体系，未核的县区串会影响地图落点。
ROLE_LEXICON_PATH = Path(__file__).resolve().parent.parent / 'data' / 'static' / 'role_lexicon.json'
_role_lexicon_cache = None
_role_lexicon_lock = threading.Lock()


def _load_role_lexicon() -> Dict[str, tuple]:
    """懒加载角色词典；文件缺失或损坏时返回空表，不影响原有行为。"""
    global _role_lexicon_cache
    if _role_lexicon_cache is not None:
        return _role_lexicon_cache
    with _role_lexicon_lock:
        if _role_lexicon_cache is None:
            loaded = {'nt': (), 'nr': ()}
            try:
                if ROLE_LEXICON_PATH.exists():
                    raw = json.loads(ROLE_LEXICON_PATH.read_text(encoding='utf-8'))
                    # 长词优先，避免短词先命中后把长串切碎
                    loaded = {
                        'nt': tuple(sorted(raw.get('organizations') or [], key=len, reverse=True)),
                        'nr': tuple(sorted(raw.get('persons') or [], key=len, reverse=True)),
                    }
            except Exception as exc:
                logger.warning('[NER] 角色词典不可用，退回内置词典: %s', type(exc).__name__)
            _role_lexicon_cache = loaded
    return _role_lexicon_cache


def _en_rules_enabled() -> bool:
    """英文输出治理开关：默认开，设 NER_EN_TIDY=false 可回退做 A/B 对比。"""
    val = (os.environ.get('NER_EN_TIDY') or '').strip().lower()
    return val not in ('0', 'false', 'no', 'off')


# spaCy 会把这类通用词标成 ORG/GPE（实测 healthcare、Government、States），
# 它们不是专名，丢弃不会误伤真实体：按分桶统计这些形态的 TP 均为 0。
EN_GENERIC_WORDS = {
    'healthcare', 'government', 'states', 'nation', 'people', 'public', 'union',
    'authority', 'agency', 'department', 'office', 'committee', 'military', 'force',
    'army', 'party', 'region', 'zone', 'area', 'site', 'camp', 'village', 'town',
    'city', 'economy', 'sector', 'company', 'industry', 'media', 'news',
}


def _is_generic_single(text: str) -> bool:
    """只筛单个 token 的通用词；多词串（如 People's Defense Force）不受影响。"""
    if not _en_rules_enabled():
        return False
    toks = str(text or '').split()
    return len(toks) == 1 and toks[0].lower().strip('.-,') in EN_GENERIC_WORDS


def role_lexicon_size() -> Dict[str, int]:
    lex = _load_role_lexicon()
    return {'organizations': len(lex['nt']), 'persons': len(lex['nr'])}


# 地名从已人工核查的 gazetteer-v2 派生，不再依赖手抄小表：
# 实测 63 个县级名里只有 12 个在 JIEBA_GEO_DICT 里（实兑/八莫/密铁拉/彬乌伦全部缺失），
# 导致新闻地名落点层根本拿不到县名（落点层级分布 L1 490 / L2 32）。
# 风险控制：2 字名（葡萄/老街/直通）容易撞上普通词，要求附近有行政/地理上下文词；
# 3 字以上音译名（密铁拉/彬乌伦/木各具）几乎不会与普通词重合，直接匹配。
GAZETTEER_PATH = Path(__file__).resolve().parent.parent / 'data' / 'static' / 'gazetteer.json'
# 短名必须与行政词**紧邻**才算地名，不能用±5 字窗口：“市场上新鲜葡萄的零售价”
# 里的“市”来自“市场”，窗口法会误判；而“葡萄镇区”的“镇”紧接在后，才是真地名。
_PLACE_BOUND = set('省邦市县区镇')
_ADMIN_SUFFIXES = ('省', '邦', '市', '县', '区', '州')
_gazetteer_cache = None
_gazetteer_lock = threading.Lock()


def _load_gazetteer_places() -> Dict[str, tuple]:
    """懒加载 gazetteer 中文地名；文件缺失时返回空表，不影响原有行为。"""
    global _gazetteer_cache
    if _gazetteer_cache is not None:
        return _gazetteer_cache
    with _gazetteer_lock:
        if _gazetteer_cache is None:
            long_names, short_names = set(), set()
            try:
                if GAZETTEER_PATH.exists():
                    doc = json.loads(GAZETTEER_PATH.read_text(encoding='utf-8'))
                    for entry in doc.get('entries') or []:
                        forms = [entry.get('name_zh') or '']
                        forms += [a for a in (entry.get('aliases') or [])
                                  if any('\u4e00' <= ch <= '\u9fff' for ch in a)]
                        for form in forms:
                            form = (form or '').strip()
                            if len(form) == 2:
                                short_names.add(form)
                            elif len(form) >= 3:
                                long_names.add(form)
            except Exception as exc:  # noqa: BLE001
                logger.warning('[NER] gazetteer 不可用，仅用内置词典: %s', type(exc).__name__)
            _gazetteer_cache = {'long': tuple(sorted(long_names, key=len, reverse=True)),
                                'short': tuple(sorted(short_names))}
    return _gazetteer_cache


def gazetteer_lexicon_size() -> Dict[str, int]:
    g = _load_gazetteer_places()
    return {'long': len(g['long']), 'short': len(g['short'])}


def _gaz_place_enabled() -> bool:
    """gazetteer 地名注入开关：默认开，设 NER_GAZ_PLACE=false 可回退做 A/B 对比。"""
    val = (os.environ.get('NER_GAZ_PLACE') or '').strip().lower()
    return val not in ('0', 'false', 'no', 'off')


def _drop_admin_suffix_duplicates(items: List[str]) -> List[str]:
    """同一地名与其带行政后缀形式同时命中时，只留更完整的写法。

    只处理「实皆 / 实皆省」这种差一个后缀的情况；不同层级（掸邦 / 掸邦北部）
    不强行合并，因为金标准可能写的就是短形式。
    """
    keep = []
    for a in items:
        if any(b != a and b.startswith(a) and b[len(a):] in _ADMIN_SUFFIXES for b in items):
            continue
        keep.append(a)
    return keep


# 运行时构词规则：静态词典只收得到高频写法，而报道里的机构名长尾极多（“缅甸国家人权委员会”
# “若开民族军”），人工标注又是自由圈选，只靠词典召回上不去（批次1 中文稿 P 0.847 / R 0.394，
# 精确率有足够余量换召回）。这里按「专名 + 强机构后缀」匹配，并且只收多字后缀，
# 避免“英文版报”“媒体上也曾报”这类半句碎片被当成机构。
ZH_ORG_SUFFIXES = (
    '委员会', '代表大会', '政府', '联盟', '同盟', '阵线', '组织', '机构', '协会', '商会',
    '联合会', '基金会', '研究所', '研究院', '学院', '大学', '医院', '银行', '公司', '集团',
    '电视台', '电台', '报社', '通讯社', '杂志社', '日报', '周刊', '办公室', '办事处',
    '代表处', '秘书处', '工作组', '指挥部', '司令部', '军区', '海关', '交易所',
    '防卫军', '独立军', '同盟军', '民族军', '警察部队', '武装部队', '部队',
    '大使馆', '领事馆', '法院', '检察院', '救援中心', '发展署', '规划署',
    # 部委类：单字「部」会把“内部/部分/部署”一起吃进来，只收明确的多字部委后缀
    '事务部', '能源部', '农业部', '教育部', '卫生部', '外交部', '商务部', '劳工部',
    '移民部', '内政部', '财政部', '国防部', '运输部', '合作部', '宣传队', '救国政府',
    '临时政府', '执行委员会', '中央银行', '选举委员会', '民族联盟', '独立组织',
)
ZH_RULE_BAD = set('的了在了是为将已年月日这那等有被从对并之等我你他她它'
                  '该其此每各仍再又便且约超下至由归于不没很更最也都还只就把让使')
# 连词出现在机构名内部是合法的（“农业、畜牧与灌溉部”），但开头一定是吃到了上半句
ZH_RULE_LEAD = set('与和及或把被从其这那该各')
ZH_RULE_BAD_STARTS = ('报道', '媒体', '目前', '相关', '接近', '其中', '据悉', '同时', '另外',
                      '此外', '上述', '以下', '英文版', '中文版', '日报', '本报', '据',
                      '该', '各', '每', '本', '其', '此', '同', '约', '包', '占', '全')
_ZH_ORG_PAT = re.compile(r'[%s]{2,12}?(?:%s)' % (
    '\u4e00-\u9fff', '|'.join(sorted(ZH_ORG_SUFFIXES, key=len, reverse=True))))
# 缅文人名音译常带吴/杜敬称。不能用「后面不是汉字」作约束，因为正文里名字
# 往往直接接中文动词（“吴哥哥伦表示”）；改成要求右侧是标点、括注或言语动词。
ZH_PERSON_VERBS = ('表示', '称', '说', '指出', '强调', '介绍', '透露', '宣布', '会见', '会晤',
                   '出席', '参加', '访问', '抵达', '前往', '当选', '任命', '就任', '回应',
                   '认为', '谈到', '说道', '承诺', '要求', '呼吁', '表示欢迎')
_ZH_PERSON_PAT = re.compile(
    r'[吴杜]([%s]{2,4})(?=[，。、：；！？\s（(]|%s)' % (
        '\u4e00-\u9fff', '|'.join(ZH_PERSON_VERBS)))


def _zh_rules_enabled() -> bool:
    """构词规则开关：默认开。设 NER_ZH_RULES=false 可回到仅词典行为，
    便于 A/B 对比与出问题时快速回退。"""
    val = (os.environ.get('NER_ZH_RULES') or '').strip().lower()
    return val not in ('0', 'false', 'no', 'off')


def extract_zh_org_rules(text: str, existing) -> List[str]:
    """按后缀规则补机构名；已被更长实体包含的不再输出。"""
    out = []
    for m in _ZH_ORG_PAT.finditer(text or ''):
        cand = m.group(0)
        if not 4 <= len(cand) <= 18:
            continue
        if any(ch in ZH_RULE_BAD for ch in cand):
            continue
        if cand[0] in ZH_RULE_LEAD or cand.startswith(ZH_RULE_BAD_STARTS):
            continue
        if any(cand in e for e in existing):
            continue
        out.append(cand)
    return out


def extract_zh_person_rules(text: str, existing) -> List[str]:
    """按「吴/杜 + 2~4 字 + 标点或言语动词」补人名，同时输出带与不带敬称两种写法。"""
    out = []
    for m in _ZH_PERSON_PAT.finditer(text or ''):
        bare = m.group(1)
        if any(ch in ZH_RULE_BAD for ch in bare):
            continue
        if any(bare in e for e in existing):
            continue
        honor = m.group(0)
        out.append(bare)
        out.append(honor)          # 比对层 canonical 会把两种写法归一到同一人
    return out


def _ensure_jieba_dict():
    """向 jieba 注入缅甸地缘词典（仅一次）"""
    global _jieba_dict_loaded
    if _jieba_dict_loaded or jieba is None:
        return
    for word, flag in JIEBA_GEO_DICT:
        jieba.add_word(word, freq=100000, tag=flag)
    _jieba_dict_loaded = True
EVENT_KEYWORDS_ZH = [
    "冲突", "战斗", "空袭", "武装", "交火", "爆炸", "袭击", "制裁",
    "政变", "选举", "抗议", "暴动", "难民", "停火", "和谈",
    "贸易", "投资", "管道", "港口", "铁路", "经济走廊"
]

# 21 个事件概念的英文表层形式。英文报道也归一到同一套中文规范词输出：
# 金标准与下游统计共用一张事件词表，避免同一件事因报道语种不同而落到两个桶。
# 早先的英文词表只覆盖 15 个概念（无“战斗/武装/交火/爆炸/暴动/和谈”对应词），
# 导致英文稿里近半事件标注在词表内无处可匹。
EVENT_KEYWORD_GROUPS = [
    ("冲突", ["conflict", "conflicts"]),
    ("战斗", ["battle", "battles", "fighting", "combat"]),
    ("空袭", ["airstrike", "airstrikes", "air strike", "air strikes",
             "air raid", "air raids", "aerial bombardment"]),
    ("武装", ["armed", "arms", "armed forces", "insurgent", "insurgents"]),
    ("交火", ["clash", "clashes", "gunfight", "gunfighting", "firefight",
             "exchange of fire", "crossfire"]),
    ("爆炸", ["explosion", "explosions", "blast", "blasts", "bombing",
             "bombings", "bomb attack"]),
    ("袭击", ["attack", "attacks", "assault", "assaults", "raid", "raids",
             "ambush", "ambushes"]),
    ("制裁", ["sanction", "sanctions", "embargo"]),
    ("政变", ["coup", "coups", "seizure of power", "junta takeover"]),
    ("选举", ["election", "elections", "general election", "voting", "poll", "polls"]),
    ("抗议", ["protest", "protests", "demonstration", "demonstrations",
             "rally", "rallies", "march"]),
    ("暴动", ["riot", "riots", "uprising", "uprisings", "insurgency", "mutiny"]),
    ("难民", ["refugee", "refugees", "displaced", "displacement", "asylum seekers"]),
    ("停火", ["ceasefire", "truce", "cessation of hostilities", "moratorium"]),
    ("和谈", ["peace talk", "peace talks", "peace negotiation", "peace negotiations",
             "peace process", "peace dialogue", "peace framework", "peace plan"]),
    ("贸易", ["trade", "commerce", "export", "exports", "import", "imports"]),
    ("投资", ["investment", "investments", "invest", "investor", "investors"]),
    ("管道", ["pipeline", "pipelines", "gas pipeline"]),
    ("港口", ["port", "ports", "seaport", "seaports", "harbor", "harbour", "deep-sea port"]),
    ("铁路", ["railway", "railways", "railroad", "rail link", "railway line",
             "train service"]),
    ("经济走廊", ["economic corridor", "economic corridors"]),
]

# 保留旧名（外部脚本/测试从这里取英文表层形式清单）：现覆盖全部 21 个概念
EVENT_KEYWORDS_EN = [en for _zh, forms in EVENT_KEYWORD_GROUPS for en in forms]


def _en_event_patterns():
    """编译英文事件词的词边界正则。

    原来的 `kw in text` 子串匹配会让 "port" 命中 "important/support/export"，
    "raid" 命中 "upraid" 类假阳性，所以英文侧统一改成前后不接字母的数字字母边界。
    """
    out = []
    for zh, forms in EVENT_KEYWORD_GROUPS:
        pats = [re.compile(r"(?<![a-z0-9])" + re.escape(f.lower()) + r"(?![a-z0-9])")
                for f in forms]
        out.append((zh, pats))
    return out


_EN_EVENT_PATTERNS = _en_event_patterns()


class NERExtractor:
    """命名实体识别器，支持中英文文本"""

    def __init__(self, jieba_fallback: bool = False):
        """懒加载模型。

        :param jieba_fallback: 是否在领域 gazetteer 词典对整段零命中时启用 jieba
            词性标注做召回兜底。默认关闭——batch1 人工金标准实测该兜底在 4 段
            零命中文本上净增 34 个假阳性、0 个真阳性，反把 micro-F1 从 0.494 拉低
            到 0.478，故仅作为面向域外文本的显式可选项保留。
        """
        self._lac = None
        self._nlp_en = None
        self._jieba_fallback = jieba_fallback
        self._backend_state = threading.local()

    @property
    def last_backend(self):
        return getattr(self._backend_state, 'name', 'not_run')

    def _ensure_lac_loaded(self):
        """确保 LAC 中文模型已加载"""
        if self._lac is None:
            if LAC is None:
                raise ImportError("LAC 未安装，请运行: pip install lac==2.1.2")
            self._lac = LAC(mode="lac")
            logger.info("[NER] LAC 中文模型加载完成")

    def _ensure_spacy_loaded(self):
        """确保 spaCy 英文模型已加载"""
        if self._nlp_en is None:
            if spacy is None:
                raise ImportError("spaCy 未安装，请运行: pip install spacy && python -m spacy download en_core_web_sm")
            self._nlp_en = spacy.load("en_core_web_sm")
            logger.info("[NER] spaCy 英文模型加载完成")

    def _detect_language(self, text: str) -> str:
        """简单语言检测：基于中文字符比例"""
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
        total_chars = len(text.strip())
        if total_chars == 0:
            return "zh"
        return "zh" if chinese_chars / total_chars > 0.3 else "en"

    def extract_entities(self, text: str) -> Dict[str, List[str]]:
        """
        从文本中提取命名实体（自动判断语言）

        :param text: 输入文本
        :return: {
            "locations": ["缅甸", "仰光", ...],
            "organizations": ["联合国", ...],
            "persons": ["昂山素季", ...],
            "events": ["武装冲突", ...]
        }
        """
        self._backend_state.name = 'failed'
        if not text or not text.strip():
            self._backend_state.name = 'empty_input'
            return {
                "locations": [],
                "organizations": [],
                "persons": [],
                "events": [],
            }

        lang = self._detect_language(text)

        if lang == "zh":
            entities = self._extract_zh(text)
        else:
            entities = self._extract_en(text)

        # 提取事件关键词
        entities["events"] = self._extract_events(text, lang)

        # 清洗：过滤脏文本产生的垃圾实体（整句/图注/页脚残留）
        for key in ("locations", "organizations", "persons"):
            entities[key] = self._clean_entity_list(entities.get(key, []))

        return entities

    @staticmethod
    def _clean_entity_list(items: List[str], max_len: int = 30,
                            cap: int = 30) -> List[str]:
        """过滤垃圾实体：过长（多为整句/图注）、过短、纯数字标点、含换行。

        用户上传的网页原文常含图注/页脚/推荐位文本，NER 会把整段
        句子误判为实体，需在源头清洗避免前端展示混乱。
        """
        seen = set()
        cleaned = []
        for item in items:
            if not isinstance(item, str):
                continue
            item = item.strip().strip("·|·")
            if len(item) < 2 or len(item) > max_len:
                continue
            if "\n" in item or "\r" in item:
                continue
            # 纯数字/标点/空白不是有效实体
            if not any(ch.isalnum() for ch in item):
                continue
            low = item.lower()
            if low in seen:
                continue
            seen.add(low)
            cleaned.append(item)
            if len(cleaned) >= cap:
                break
        return cleaned

    def _extract_zh(self, text: str) -> Dict[str, List[str]]:
        """中文 NER 后端优先级：LAC 统计模型 > 领域 gazetteer 词典（默认终点）。

        经 batch1 人工金标准实测：领域 gazetteer 词典 micro-F1 0.494（P 0.770）
        优于通用 jieba 词性标注 0.421（P 0.416，过度标注致精确率崩塌）；即便仅
        在词典零命中时用 jieba 兜底，也在 4 段文本上净增 34 FP / 0 TP，把整体
        拉低到 0.478。故默认以 gazetteer 词典为中文回退终点，jieba 兜底改由构造
        参数 jieba_fallback 显式开启，供域外文本的召回实验使用。
        """
        if LAC is not None:
            try:
                result = self._extract_zh_lac(text)
                self._backend_state.name = 'lac'
                return result
            except Exception as e:
                logger.warning('[NER] LAC不可用，回退词典: %s', type(e).__name__)
        result = self._extract_zh_regex(text)
        # 默认：领域 gazetteer 词典即中文回退终点（实测 micro-F1 0.494，P 0.770）
        if any(result.values()) or pseg is None or not self._jieba_fallback:
            self._backend_state.name = 'dictionary_regex'
            return result
        # 仅当显式开启 jieba_fallback 且词典对整段零命中时，才用词性标注兜底召回
        self._backend_state.name = 'jieba_posseg'
        return self._extract_zh_jieba(text)

    def _extract_zh_lac(self, text: str) -> Dict[str, List[str]]:
        """中文 NER：使用 LAC"""
        self._ensure_lac_loaded()

        result = self._lac.run(text)
        entities = {"locations": [], "organizations": [], "persons": []}

        if result and len(result) >= 2:
            words, tags = result[0], result[1]
            for word, tag in zip(words, tags):
                if tag in ("LOC", "GPE"):
                    entities["locations"].append(word)
                elif tag == "ORG":
                    entities["organizations"].append(word)
                elif tag == "PER":
                    entities["persons"].append(word)

        for key in entities:
            entities[key] = list(dict.fromkeys(entities[key]))
        return entities

    def _extract_zh_jieba(self, text: str) -> Dict[str, List[str]]:
        """中文 NER 回退：jieba 词性标注（ns/nr/nt）"""
        _ensure_jieba_dict()
        entities = {"locations": [], "organizations": [], "persons": []}
        for word, flag in pseg.cut(text):
            if flag == "ns":
                entities["locations"].append(word)
            elif flag == "nt":
                entities["organizations"].append(word)
            elif flag == "nr":
                entities["persons"].append(word)
        for key in entities:
            entities[key] = list(dict.fromkeys(entities[key]))
        return entities

    def _extract_zh_regex(self, text: str) -> Dict[str, List[str]]:
        """中文 NER 最后回退：内置领域词典 + 无监督角色词典的字面匹配"""
        entities = {"locations": [], "organizations": [], "persons": []}
        for word, flag in JIEBA_GEO_DICT:
            if word in text:
                if flag == "ns":
                    entities["locations"].append(word)
                elif flag == "nt":
                    entities["organizations"].append(word)
                elif flag == "nr":
                    entities["persons"].append(word)
        lex = _load_role_lexicon()
        for flag, key in (("nt", "organizations"), ("nr", "persons")):
            for word in lex.get(flag, ()):
                if word[0] not in text:      # 首字剪枝，避免全表逐词扫描
                    continue
                if word in text:
                    entities[key].append(word)
        # 静态词典只盖高频写法，长尾靠构词规则补召回
        if _zh_rules_enabled():
            entities["organizations"].extend(
                extract_zh_org_rules(text, entities["organizations"]))
            entities["persons"].extend(
                extract_zh_person_rules(text, entities["persons"]))
        # gazetteer 已核译名：长名直接匹配，2 字短名要行政上下文证据才收
        gaz = _load_gazetteer_places() if _gaz_place_enabled() else {'long': (), 'short': ()}
        for word in gaz.get('long', ()):
            if word[0] in text and word in text:
                entities["locations"].append(word)
        for word in gaz.get('short', ()):
            if word[0] not in text:
                continue
            for m in re.finditer(re.escape(word), text):
                before = text[m.start() - 1] if m.start() else ''
                after = text[m.end()] if m.end() < len(text) else ''
                if before in _PLACE_BOUND or after in _PLACE_BOUND:
                    entities["locations"].append(word)
                    break
        entities["locations"] = _drop_admin_suffix_duplicates(entities["locations"]) if \
            _gaz_place_enabled() else entities["locations"]
        for key in entities:
            entities[key] = list(dict.fromkeys(entities[key]))
        return entities

    def _extract_en(self, text: str) -> Dict[str, List[str]]:
        """英文 NER：使用 spaCy"""
        self._ensure_spacy_loaded()

        doc = self._nlp_en(text)
        self._backend_state.name = 'spacy:en_core_web_sm'
        entities = {"locations": [], "organizations": [], "persons": []}

        for ent in doc.ents:
            surface = ent.text
            if _is_generic_single(surface):
                continue          # “healthcare”“Government” 一类通用词不是专名
            # 人工核查过的别名组知道这个词属哪个字段（如 ASEAN 是机构不是地名），
            # 用它纠正 spaCy 小模型的标签；声明不唯一时不强行改，尊重模型判断。
            declared = alias_fields(surface)
            if len(declared) == 1:
                only = next(iter(declared))
                if only in ("locations", "organizations", "persons"):
                    entities[only].append(surface)
                    continue
            # 词典优先：spaCy 小模型常把缅甸地名误判为 PERSON
            if is_known_en_location(surface):
                entities["locations"].append(surface)
            elif ent.label_ in ("GPE", "LOC"):
                entities["locations"].append(surface)
            elif ent.label_ == "ORG":
                entities["organizations"].append(surface)
            elif ent.label_ == "PERSON":
                entities["persons"].append(surface)

        # 去重
        for key in entities:
            entities[key] = list(dict.fromkeys(entities[key]))

        return entities

    def _extract_events(self, text: str, lang: str) -> List[str]:
        """从文本中提取事件关键词（中英文统一输出 21 个中文规范词）"""
        if lang == "zh":
            return [kw for kw in EVENT_KEYWORDS_ZH if kw in text]

        text_lower = text.lower()
        found = []
        for zh, patterns in _EN_EVENT_PATTERNS:
            if any(p.search(text_lower) for p in patterns):
                found.append(zh)
        return found

    def extract_batch(self, texts: List[str]) -> List[Dict[str, List[str]]]:
        """批量提取实体"""
        return [self.extract_entities(text) for text in texts]


# 模块级单例
_ner_instance = None
_ner_lock = threading.Lock()


def get_ner_extractor() -> NERExtractor:
    """获取全局 NER 单例（线程安全）"""
    global _ner_instance
    if _ner_instance is None:
        with _ner_lock:
            if _ner_instance is None:
                _ner_instance = NERExtractor()
    return _ner_instance
