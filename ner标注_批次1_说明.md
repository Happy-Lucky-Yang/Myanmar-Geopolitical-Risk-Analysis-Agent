# ner标注_批次1 说明文档

> 对应数据文件：`ner标注_批次1.json`（UTF-8，无 BOM）
> 依据：《数据标注指南》（2026-07）任务 B
> 本文件记录四部分内容：**① 标注口径补充约定　② 待裁决事项（我的初步判断，待你拍板后固化）　③ 逐条备注（词表外事件词）　④ 参考来源**

---

## 一、标注口径补充约定（本批统一执行）

| 项目 | 处理方式 |
|---|---|
| 原文语言 | 英文稿 `text` 保留英文原文；`locations / organizations / persons / events` 一律输出中文。**中文稿（如金凤凰）`text` 与四个字段全部用中文**，不回填拉丁原名（即使原文括号里给了英文，如“觉汉（Kyaw Han）”仍标 `觉汉`）；机构缩写仍写“中文名（缩写）”，如 `若开军（AA）` |
| 时间表达 | **原文的相对时间词原样保留**（yesterday、last week、昨日、上周、上周五等），紧接其后用括号括注换算出的绝对日期，一律使用 **ISO 数字式 `YYYY-MM-DD`**；绝对日期依据该稿件的**发表日期**倒推。英文稿用半角括号 `yesterday morning (2026-12-08)`，中文稿用全角括号 `昨日上午（2026-12-08）`。不改写、不删除原词；**原文已有明确绝对日期的（如 `30 January 2025`）保持原样，不改写成 ISO、也不重复括注**；原文日期**缺年份**的（如 `on 3 December`、`12月5日`、`11月下旬`），其后**一律括注 ISO 日期**（`（2026-12-05）`；仅精确到月份的写 `（2026-11）`），**同一日期在文中每出现一次都补**，不依赖前文。**`近日` 也要括注年月**（2026-12-10 裁定）：`近日` 出现在标题/导读/正文中时，其后补 `（YYYY-MM）`，如 `近日（2026-08）`（记录 41 已按此回填）；**其他模糊时间词不括注**——`近期`、`最近`、`日前`、`recently`、`过去几个月中`、`for days` 等一律保持原样，仅在本文件备注中说明（`近期` 已明确不回填） |
| 导语段 | 网站上的加粗提要（deck）**保留**在 `text` 中，位于标题之后、正文第一段之前；**即使 deck 与正文首段内容重复，两者也都完整保留**（2026-12-10 裁定） |
| 不写入 `text` 的内容 | 页面日期行、作者/通讯社署名行（如 `— MNA/TTA`）、图片说明、相关阅读、分享按钮 |
| 段落 | 标题与各段之间用 `\n` 分隔；除时间换算外不改写、不删句、不纠错 |
| 人名 | 只写人名本身：**去掉职务军衔**（中将/上校/部长/主席/总统…），**敬称按原文保留**（吴/杜/苏/郭、U/Daw），括注里的原名同样保留敬称（写 `吴钦貌伊（U Khin Maung Yi）`）。英文稿写 `中文音译（英文原名）`，中文稿只写汉字。译写仍按当篇原文，不跨篇统一。**例外（2026-12-10 裁定）**：中文稿中原文**只给拉丁写法、未给汉字**的人名，写作 `中文音译（拉丁原名）`，如 `吴妙吞乌（U Mya Tun Oo）`（记录 39）；中文稿原文**已给汉字**的，仍只写汉字，括注里的拉丁名不进入实体 |
| 机构 | `中文全称（英文缩写）`，全角括号；同一机构全批只用一种写法；只由职务名隐含的部门（如“法务部副部长”→法务部）按前批先例收录 |
| 地名 | **一律保留原文译名**，不改成通用译名、也不采用核查表里的“更正译名”；只收原文真实出现的地名；国名用中文通名（缅甸、老挝，不写“缅甸联邦共和国”）；非中文地名写 `中文译名（原文）`。**《缅甸地名译名核查表（2026-12-02 已核查）》作为核对依据**（已抽取为 `地名译名表.tsv`，含县级 63 条、省邦级 15 条）：原文写法与表内译名/更正译名不一致时，**以原文为准，差异只记入本文件备注、不改动标注**。**建筑/场所（总统府接待厅等）保留**；**项目型名称（经济走廊/经济特区/深水港/水电站）不进 `locations`**，能对上 21 词表的归入 `events`；**工程设施中：桥梁算地点、机场不算地点（均已定）**，道路/口岸仍逐案提交判断，见第二节 |
| 事件词 | 只能从 21 词表选取：冲突、战斗、空袭、武装、交火、爆炸、袭击、制裁、政变、选举、抗议、暴动、难民、停火、和谈、贸易、投资、管道、港口、铁路、经济走廊。已定细则：① **只圈本篇报道的直接事件**——背景性、议题性、背景陈列式提及一律不圈（2026-12-10）；② **武装**——原文不出现“武装”字样，但出现武装冲突主体（resistance fighters、ethnic armed group 等）且构成报道对象时照样圈；③ **政变**——仅作时间背景提及不圈，正文以政变事件本身为主体时才圈 |
| 词表外词 | 不写入 JSON，统一记在本文件第三节，供技术侧决定是否扩词表 |

---

## 二、你的裁决（已定口径）

> 本节逐条记录**你**对疑点的判断，左侧为疑点，中间为你的判断（要点照录），右侧为落地情况。**本节结论优先于第一节的一般描述**；后续稿件一律按本节执行。仍未答复的事项见 §2.4。

### 2.1 实体与地点

| # | 疑点 | **你的判断** | 落地执行 | 日期 |
|---|---|---|---|---|
| 1 | 项目型名称（经济走廊 / 经济特区 / 深水港 / 水电站 / 机场 / 园区）是否收入 `locations` | **不收入，除非事件发生地点在那里** | 全批按项目名处理不入 `locations`；能对上 21 词表的归 `events`（经济走廊→经济走廊、深水港→港口、铁路→铁路、管道→管道） | 2026-12-11 |
| 2 | 记录 2 `Myanmar-Thailand Friendship Bridge II` | **不属于 `locations`，是缅泰合作的意向计划，不收入** | 复核记录 2：`locations` = 缅甸/中国/泰国/克伦邦，**该桥本未收录，无需改动** | 2026-12-11 |
| 3 | 建筑/场所（酒店、礼堂、会客厅、会议中心、办公大楼等） | **作为新闻事件发生地的建筑/场所收入；其他情况不收入** | 全批 28 处场所型 `locations` 逐一复核，均为事发地；据此补收 1 处、改归 1 处（见下两行） | 2026-12-11 |
| 4 | 记录 73 `Melia Hotel`（论坛举办地） | 按上条**作为事发地收入** | 补入 `美利亚酒店（Melia Hotel）` | 2026-12-11 |
| 5 | 记录 74 `民族团结与和平中心`（会谈举办地） | 按上条**作为事发地归入地点** | 由 `organizations` 移入 `locations` | 2026-12-11 |
| 6 | 记录 5 `国家和解与和平中心` | **在记录 5 是地点名称，收入 `locations`** | 维持 `locations` | 2026-12-11 |
| 7 | 桥梁、机场 | **桥梁算地点；机场不算地点**（民航） | `泰缅友谊大桥`（事发地）保留；`内比都机场`、`河内内排国际机场` 不收，仅备注 | 2026-12-10 |
| 8 | 具名设施（军械厂、海军基地）vs 军事机关 | **实体设施归 `locations`**；军事指挥机构、部队番号归 `organizations` | `隆舍军械厂`、`瑞敏甘海军基地`、`东莫乌海军基地` 入 `locations`；`实兑地区作战指挥部` 入 `organizations` | 2026-12-10 |
| 9 | 地名译名 | **一律保留原文译名**，不改通用译名、不采用核查表“更正译名” | `加叻丹河` 等按原文；与核查表差异只记备注、不改标注 | 2026-12-10 |
| 10 | 无准确译名的名称 | **所有没有准确译名的都括号标出原文名字** | 写作 `中文译名（原文）`；国名、省邦、常见城市等有通行译名者不加括注 | 2026-12-10 |
| 11 | 异体译名 / 异写 | **保留原文，在注释中对比整理** | 已在各条备注逐处登记：`加叻丹河`/`加拉丹河`、`雅比`/`耶比`/`雅毕`、`敏乃`/`敏奈`、NSPNC 两套译法、`APTERR` 译名 | 2026-12-11 |
| 12 | 中文稿只给拉丁人名 | **写成 `中文音译（拉丁原名）`** | 按此格式执行 | 2026-12-11 |
| 13 | 敬称（U / Daw / 吴 / 杜 / Dr 等） | **敬称按原文来**，括注内也保留 | `吴敏昂莱（U Min Aung Hlaing）`、`杜钦钦努（Daw Khine Khine Nwe）`；中文稿无敬称者不补 | 2026-12-10 |
| 14 | 泛称武装主体（`Kachin forces`、`resistance forces` 等） | **按原文补入，不臆补具体番号** | 按原文立条；纯功能描述（`the military`、`regime troops`）不立条 | 2026-12-10 |

### 2.2 时间

| # | 疑点 | **你的判断** | 落地执行 | 日期 |
|---|---|---|---|---|
| 15 | 原文日期**缺年份**是否括注 | **需要括注** | 缺年份一律补 ISO 日期；**含电头**（本轮补 5 处：记录 64/65/66/68/75）；复查中文、英文各 0 处遗漏 | 2026-12-11 |
| 16 | `近日` | **以后再有的话标注年月**，写作 `近日（YYYY-MM）` | 已执行（记录 68 `近日（2025-12）`、记录 71 `近日（2026-09）`） | 2026-12-10 |
| 17 | `近期` | **近期不用回填**（不加括注） | 全批不加括注 | 2026-12-10 |
| 18 | 日期区间（`5月6日至31日`、`Sept. 14 to 19`） | 两端均需体现年份 | 两端各加括注 | 2026-12-10 |
| 19 | 原文自带括注（如 `昨天（13日）`、`昨日（12月3日）`） | 保留原词与原括注，另加 ISO | 写作 `昨天（13日）（2026-11-13）` | 2026-12-11 |

### 2.3 事件与文本

| # | 疑点 | **你的判断** | 落地执行 | 日期 |
|---|---|---|---|---|
| 20 | 事件圈注范围 | **不是直接事件不圈**；**武装圈上，政变不圈** | 背景性冲突/战事/政变一律不圈；`武装` 在武装主体构成报道对象时圈 | 2026-12-10 |
| 21 | `难民` 是否入词表 | **加入 `events`** | 已按 21 词表使用（全批 6 次） | 2026-12-10 |
| 22 | 词表外概念（援助、外交访问、协议签署、电诈、地震等） | **不写入 JSON，统一记备注** | 已逐条记入 §3，供技术侧评估扩表 | 全批 |
| 23 | “文章导读/加粗导语”与正文首段重复 | **都保留** | 记录 40、71、76（缅华网导读与首段重复）、63（英文提要）、72（`摘要 In Brief`）均两段并存 | 2026-12-11 |
| 24 | 同一 URL 重复投喂 | **不写，报告重复** | 已执行 3 次（GNLM 缅马商务对话、缅华网 85610 等），均只在对话中报告 | 全批 |
| 25 | 页面元素取舍 | 发布行、记者署名、图片说明、来源行、责编行、页脚等不入 `text`；**电头保留** | 全批统一执行 | 2026-12-10 |

### 2.4 仍待你裁决（我按现行做法处理，未擅自定死）

| # | 事项 | 我的现行处理 | 涉及记录 |
|---|---|---|---|
| 1 | **事件词表是否扩容**：援助（11 次）、协议/备忘录签署（8 次）、外交访问（7 次）、和平进程（6 次）、电诈/网赌（5 次）、经贸论坛（4 次）、地震/洪灾（3 次）、IDP/流离失所（3 次）、和平计划、斡旋、伤亡统计等 | 一律不写入 JSON，只在 §3 备注登记 | 全批 |
| 2 | **时间细项**：`最近`/`日前`/`近年来`、`this month`/`this year`/`last year`、`Today`（记录 59 两处）、`当天`/`会谈当日` 回指 | 暂不括注（仅 `近日` 按 §2.2 处理） | 4、59、61、63、66、68、71、75、76 |
| 3 | **人名汉字基准**：`敏奈`/`敏乃`、`雅比`/`雅毕`、`吴昂觉霍`/`吴昂觉浩`、`吴妙吞乌`/`吴秒吞乌`、`埃温`/`吴埃温` | 按当篇原文各自保留，不跨篇强改 | 5、29、40、63、65、74、76 |
| 4 | **NSPNC 中文名**：`民族团结与和平谈判委员会` / `民族团结与和平建设协调委员会` / `国家团结与和平协商委员会` | 按当篇原文，未统一 | 5、29、56、58、59、60、74、76 |
| 5 | **APTERR 译名**：原文未给全称，是否可补通用译名 `东盟与中日韩大米紧急储备机制` | 现按通用译名 + 缩写 | 70 |
| 6 | **基层机关是否逐条收录**：县消防局、移民与人口管理局、土地登记局等同类罗列 | 不逐条，仅收具名金融机构 | 71 |
| 7 | **拟设行政区**（`德昂邦`）等未成立实体 | 不入 `locations`，仅备注 | 76 |
| 8 | **泛称会场**（`Meeting Hall 1`、`regional government` 等无专名会场） | 不立条 | 63、70 |
| 9 | **地名汉字基准**：`邦纳均`/`榜纳均`（同一镇区两篇两种写法） | 按当篇原文各自保留 | 13、72 |

### 2.5 工程设施逐案记录

| 案件 | 来源记录 | **你的判断** | 落地 |
|---|---|---|---|
| `缅泰友谊二号大桥（Myanmar-Thailand Friendship Bridge II）` | 记录 2 | 缅泰合作意向计划，**不算地点、不收** | 未收录 ✔ |
| `泰缅友谊大桥` | 记录 17 | 桥梁算地点；**2026-12-11 细化：仅当为事件发生地时收入**（本篇为泰方暂停该桥南侧货物进出的直接事发地） | 保留 ✔ |
| `内比都机场` | 记录 6 | 机场不算地点，仅备注 | 未收录 ✔ |
| `河内内排国际机场` | 记录 6 | 机场不算地点，仅备注 | 未收录 ✔ |
| `曼德勒－密支那公路` | 记录 16、35 | 按“事发地”通则：记录 35 为关键路段解封现场；记录 16 为交战与行军直接发生地 | 保留 ✔（记录 16 本轮补入） |
| `因多-迪姜公路（Indaw-Tigyaing Road）` | 记录 16 | 按“事发地”通则：军方沿该路推进、路边村庄发现遗体 | 本轮补入 ✔ |
| `卡莱-达武公路（Kale-Tamu Road）` | 记录 49 | 按“事发地”通则：本篇为国防军控制沿线村庄的战场 | 保留 ✔ |
| `金三角口岸（Kyin San Kyawt）`等 3 处口岸 | 记录 18 | 按“事发地”通则：本篇为口岸重开的直接对象 | 保留 ✔ |

> 后续遇到新的工程设施/场所，我按本节通则（**是否为新闻事件发生地**）先判，再在对话里报你一句；与通则不符的请直接纠正。

---

## 三、逐条备注（词表外事件词，按记录顺序）

### 记录 1 — Myanmar, Laos Pledge to Uphold Border Peace, Stability

- 语种：英文（GNLM 原文），`text` 保留英文
- 时间处理：原文 “yesterday morning” **原样保留**，其后括注换算日期 **（2026-12-08）**，已写入 `text`：`… in Nay Pyi Taw yesterday morning (2026-12-08).`（稿件发表日期 2026-12-09 倒推一日）
- 已圈事件词：`贸易`（border trade）、`投资`（investment）——均在 21 词表内
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 跨国犯罪 | cross-border crime | 高频议题，建议评估是否新增“犯罪”类标签 |
  | 毒品（贩运） | narcotic drugs | 缅甸稿件高频，建议评估 |
  | 人口贩运 | human trafficking | 建议评估 |
  | 网络诈骗 / 网络赌博 | online scams and gambling | 极高频议题（前批大量出现），建议优先评估 |
  | 战略伙伴关系 | bilateral strategic partnership | 属外交关系表述 |
  | 外交关系 | diplomatic relations | 同指南已举例的“外交斡旋”情形 |
  | 边境和平稳定 | peace and stability in the border region | 非事件词 |
  | 劳工事务 | labour affairs | 非事件词 |
  | 联合委员会会议 | 13th Meeting of the Myanmar-Lao Joint Commission for Bilateral Cooperation | 属会议/机制，非事件类型 |

- 覆盖率提示：本篇为外交会见类稿件，21 词表仅命中“贸易”“投资”两词，事件词召回天然偏低，属词表覆盖面问题而非漏标
- 边界判断说明：`缅甸内政部`、`缅甸外交部`、`老挝外交部` 在原文中仅以部长职务出现（“Union Minister for Home Affairs”“Minister of Foreign Affairs of the Lao PDR”），按前批“法务部副部长→法务部”先例收录；`老挝驻缅甸大使馆` 因原文只出现“Lao Ambassador to Myanmar”、未出现“大使馆”字样，**未收录**
  - 人名 `吴敏昂莱（U Min Aung Hlaing）`：原文写作“U Min Aung Hlaing”，按“敬称按原文保留”口径保留“吴/U”，不再沿用前批的 `敏昂莱`（2026-12-10 统一口径，全批一致）

### 记录 2 — Myanmar deports 254 Chinese nationals involved in telecom fraud

- 语种：英文（GNLM 原文），`text` 保留英文
- 时间处理：原文 “yesterday” **原样保留**，括注 **（2026-12-08）**（稿件发表日期 2026-12-09 倒推一日）；第 3 段原有明确日期 `30 January 2025`、`8 December 2026` 按口径**保持原样未改写**
- 版面说明：本篇无加粗导语（deck），标题下为图片说明 “Immigration processes underway for the repatriation of undocumented immigrants.”，按口径属图片说明，**未写入 `text`**；文末 `— MNA/KTZH` 署名行同样未写入
- 已圈事件词：**无**（`events: []`）——本篇为遣返/执法类稿件，正文语义集中在诈骗、赌博、非法移民、拘押上，21 词表无一命中
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 电信诈骗 / 网络诈骗 | telecom fraud / online scams | **建议优先扩表**：前批与 GNLM 稿件均高频 |
  | 网络赌博 | online gambling | 建议与“网络诈骗”一并评估 |
  | 遣返 / 驱逐出境 | deported / repatriation | 执法类高频动作，建议评估 |
  | 非法移民 / 拘押 | illegal immigrants / under detention | 建议评估 |
  | 犯罪活动 | criminal activities | 泛化表述，可归入上条 |
  | 毒品（法） | Narcotic Drugs and Psychotropic Substances Law | 仅出现于法律名称，未单独成事件 |
  | 缅泰友谊二号大桥 | Myanmar-Thailand Friendship Bridge II | **经确认属工程项目、非地点**，已从 `locations` 移除；四类实体均无对应类别（非地点/非机构/非人名），events 词表亦无“桥梁/工程”。建议技术侧评估是否单列“基础设施/项目”类 |

- 边界判断说明：`缅甸当局`（Myanmar authorities）与 `The government` 同指，统一并入 `缅甸政府`，不重复立条；`Myanmar Immigration (Emergency) Provisions Act` 为**法律名称**不是机构，未收为 organization；`缅泰友谊二号大桥` 属**工程项目而非地点**，已按此判断移出 `locations`，仅在备注中留档
- 字数说明：本篇正文极短（4 段），实体量天然偏少（1 机构、0 人名、0 事件词），非漏标

### 记录 3 — Myanmar participates in China-ASEAN Think Tank Forum 2026 in Nanning

- 语种：英文（GNLM 原文），`text` 保留英文
- 时间处理：原文 `on 3 December`（无年份）→ 保留原词并括注 **（2026-12-03）**（年份按稿件发表日期 2026-12-06 推定）。此为本批首次遇到“缺年份日期”，已按第二节 §2.2 第 15 条执行你确认
- 版面说明：无加粗导语；图片说明 “This photo features the China–ASEAN Think Tank Forum 2026 in progress.” 与文末 `— ASH/TH` 署名行均未写入 `text`；正文 5 段
- 已圈事件词：**无**（`events: []`）——论坛/研讨会类稿件，21 词表无一命中
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 论坛 / 研讨会 | Think Tank Forum / panel session | 高频会议类稿件，建议评估是否单列“会议/论坛”类 |
  | 学术交流 / 智库合作 | Think Tank Forum、presented a paper | 建议评估 |
  | 治理（善治） | Good Governance | 论文标题用语，非事件 |
  | 区域发展 / 共同未来 | regional development、shared future | 泛化表述 |
  | 开幕致辞 / 主旨发言 | opening remarks、moderator | 会议环节，非事件 |

- 边界判断说明：
  - `中国-东盟智库论坛 2026` 是**会议名称**，非机构，按四类实体不收入 `organizations`，仅备注留档；若技术侧认为常设论坛机制可算机构，请示下
  - `南宁国际会展中心豪生大酒店（Howard Johnson CAEXPO Plaza Nanning）` 属**建筑/场所**（活动举办地），按第二节 §2.1 第 3—4 条裁决**保留在 `locations`**
  - `老挝`、`越南` 仅出现在机构名（Lao Academy… / Vietnam Academy…）内部，未作为独立地点被叙述，**未收入 `locations`**；与记录 1 对 CLMV 中“柬埔寨/越南”的处理保持一致
  - 中国/越南人名按拼音**推定汉字**：`张宏石（Zhang Hongshi）`、`黄汝生（Huang Rusheng）`、`金鑫（Jin Xin）`、`谢明俊（Ta Minh Tuan）`；**汉字写法待核**（Zhang Hongshi 亦可能为“张洪石/张鸿石”，Huang Rusheng 亦可能为“黄儒生”），已按“汉字（拼音）”形式标注，便于后续校正

### 记录 4 — 传“若开军”高层在邻国被捕 背后原因“很复杂”（缅甸金凤凰）

- 语种：**中文**（缅甸金凤凰报），`text` 与四字段全部中文；正文含 8 处图片，图片与图注均未写入 `text`，成稿 10 段（含标题与“【缅甸金凤凰讯】”讯头）
- 时间处理：按第 5 项裁决**为所有缺年份日期补括注**，共 6 处（年份按稿件发表日期 2026-12-07 推定）：`12月5日（2026-12-05）`×2、`12月7日（今天）（2026-12-07）`×2、`12月4日（2026-12-04）`×1、`11月下旬（2026-11）`×1；原文已含年份的 `2026年6月`、`2036年` 未加括注。其中 `12月7日（今天）` 保留原括号、括注另起一个括号，若嫌两个括号连排可合并为 `12月7日（今天，2026-12-07）`
- 已圈事件词：`难民`（捷克认定难民身份）、`贸易`（对海上贸易具有重要位置）、`武装`（实施暴力行为的武装团体）——均在 21 词表内
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 逮捕 / 拘留 | 被泰国移民警察拘留、发出逮捕令 | 执法类高频，建议评估 |
  | 引渡 | 须走正式引渡程序 | 建议评估 |
  | 网络诈骗 / 非法赌博 | 打击网络诈骗与非法赌博 | 前批与 GNLM 均高频，**建议优先扩表** |
  | 难民庇护 / 政治庇护 | 获庇护、难民身份 | 与词表内“难民”部分重叠，可考虑合并 |
  | 军事据点收复 / 安全行动 | 收复…村庄、继续开展安全行动 | 军事类高频，建议评估 |
  | 遣返 / 甄别 | 无关者应尽快遣返 | 建议评估 |
  | 领事协助 | 提供领事协助 | 非事件 |

- 边界判断说明：
  - `觉汉` 原文写作“觉汉（Kyaw Han）”，按中文稿口径**只标汉字**，不回填拉丁原名
  - `西哈萨` 原文为中文写法，无拉丁名可对照，按汉字标注
  - 机构 `若开军（AA）` 在原文中被引号隔开（“若开军”（AA）），实体仍按规范写法 `若开军（AA）`；同理 `国防军` 与 `缅甸国防军` 同指，统一并入 `缅甸国防军`，不重复立条
  - `捷克驻泰大使`、`泰国驻缅大使` 原文只出现“大使”未出现“大使馆”，**未收为 organization**（与记录 1 处理一致）
  - `加叻丹河`：经《缅甸地名译名核查表》核对，前批作 `加拉丹河`；按“地名保留原文译名”口径**维持原文写法 `加叻丹河`**，未改成通用译名
  - `实兑`、`妙瓦底`、`若开邦`、`克伦邦`、`孟邦`、`仰光`、`内比都` 已与核查表逐条对过，均一致（表中打 √）
  - `包多` 在正文中另有简写出现，统一并入 `包多镇区`；`邦纳均` 同理并入 `邦纳均镇区`

### 记录 5 — 和谈再开 都谈了什么？（缅甸金凤凰）

- 语种：**中文**（缅甸金凤凰报），四字段全中文；成稿 5 段（标题 + 讯头首段 + 3 段），正文中的图片与“分享到”等页面元素未写入
- 时间处理：`昨日（12月3日）` 中日期缺年份，按第 5 项裁决追加括注 → `于昨日（12月3日）（2026-12-03）上午`（年份按稿件发表日期 2026-12-04 推定）
- 已圈事件词：`和谈`（和平进程对话、和平会议）、`武装`（少数民族武装组织）——均在 21 词表内
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 和平进程对话 / 和平会议 | 第二天和平进程对话、各省邦和平会议 | 与词表内“和谈”高度重叠，建议并入不新增 |
  | 宪法修正 | 宪法修正建议、现行宪法条款 | 政治类高频，建议评估 |
  | 民主与联邦制 | 以民主和联邦制为基础的联邦 | 制度表述，非事件 |
  | 过渡政策 | 四项过渡政策 | 政策类，建议评估 |
  | 签署文件 / 致谢 | 签署会议纪要文件 | 会议环节，非事件 |

- 边界判断说明：
  - 同篇内 NSPNC 主席先写 `雅比中将`、末段写 `耶比中将`，判为同一人，**只立一条 `雅比`**（取首次写法）；主席与秘书的译名与前批（`亚别`、`敏瑙`）不同，已并入第二节 §2.4 第 3 条（人名汉字基准）
  - `埃温中将（退役）` 去掉军衔与括注，标 `埃温`
  - `国防部长` 隐含部门，按惯例收 `国防部`；`国家政府`、`少数民族武装组织` 为泛指，未立条
  - `第20号办公室国家和解与和平中心` 取机构/场所名 `国家和解与和平中心`，按第二节 §2.1 第 6 条裁决归入 `locations`
  - `政党集群工作组` 为政党联合工作组，属组织，收 `organizations`

### 记录 6 — 吴敏昂莱总统率团抵达河内 二次访越行程开启（缅甸金凤凰）

- 语种：**中文**（缅甸金凤凰报），四字段全中文；成稿 7 段（标题 + 讯头首段 + 5 段），正文图片与“分享到”未写入
- 时间处理：`昨日（11月27日）` 追加括注 → `于昨日（11月27日）（2026-11-27）下午`（年份按稿件发表日期 2026-11-28 推定）；`当地时间下午3时45分` 无日期信息、属同一天，未加括注
- 已圈事件词：**无**（`events: []`）——出访/峰会类稿件，21 词表无一命中
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 峰会 / 会议 | ACMECS 峰会、CLMV 峰会 | 高频，建议评估是否单列“会议”类 |
  | 国事访问 / 出访 | 乘专机启程、访问期间 | 建议评估 |
  | 经济合作 | 经济合作战略 | 与“贸易/投资”分属不同层级，建议评估 |
  | 欢迎仪式 / 敬礼 | 仪仗队列队、举行欢迎仪式 | 礼宾环节，非事件 |

- 边界判断说明：
  - **两处机场不收录**：`内比都机场`、`河内内排国际机场` 经确认属工程设施、不算地点（2026-12-10 裁决），仅备注留档；`locations` 为 `缅甸 / 内比都 / 越南 / 河内`
  - 人名按原文保留敬称：`吴敏昂莱`、`吴纽索`、`吴钦貌伊`、`吴丁貌瑞`、`吴敏瑙`、`吴威林`；只去掉军衔职务（上将/准将/博士）。译写按原文（`纽索` 未改成前批的 `尼梭`、`南妮妮埃` 未改成 `楠尼尼艾`、`耶温乌` 未改成 `叶温乌`）
  - `国防军` 按原文写法，未补成“缅甸国防军”；`内比都军区` 按原文收为机构
  - `缅甸驻越南大使馆`：原文分别出现“缅甸驻越南大使吴威林”与“使馆和武官办公室”，据此收录，属名称补全（非字面串）；`越南驻缅甸大使` 只有“大使”无“使馆”，未立条
  - `柬埔寨`、`老挝` 仅出现在 CLMV 机制名内，未作为独立地点收录（与前几条一致）

### 记录 7 — 缅甸与联合国难民署规划2027年人道主义援助合作（缅华网）

- 取稿说明：该 URL 直接抓取两次均返回 **HTTP 500**，改用浏览器实际打开后取到正文（页面可正常渲染），正文内容与页面一致
- 语种：**中文**（缅华网），四字段全中文；成稿 5 段 = 标题 + “文章导读”（deck）+ 正文 3 段
- 版面说明：`编辑：`、`文章类型：缅甸新闻`、`发布于2026-11-13 22:38:17`、`共1436人阅读`、`缅华网 小玉报道` 署名、`来源：Popular News Journal`、上一篇/下一篇、评论列表、最新导读、热门文章等页面元素**均未写入 `text`**
- 时间处理：`11月12日上午` → `11月12日（2026-11-12）上午`（出现 2 次：deck 与正文首段各 1 次，按“每处都补”处理；年份按稿件发表日期 2026-11-13 推定）
- 已圈事件词：**无**（`events: []`）——本篇为人道援助合作会见，正文主体是境内流离失所者（IDPs）与援助资金筹措，21 词表无一命中
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 人道主义援助 | 继续提供人道主义援助 | 高频议题，建议评估是否单列“人道援助” |
  | 境内流离失所者（IDPs） | 优先救助境内流离失所者 | 与词表内“难民”相关但不等同，建议评估 |
  | 谅解备忘录（MoU） | 已签署的谅解备忘录所列合作事项 | 非事件 |
  | 签证 / 签证延期 | 外籍工作人员的入境签证及签证延期 | 行政事务，非事件 |
  | 筹措资金 / 援助资金 | 2027年为缅甸筹措资金 | 建议评估 |

- 边界判断说明：
  - **deck 与正文首段逐字相同**：该站“文章导读”块即为正文首段的重复，按“导语段保留”口径照录，因此 `text` 中同一句出现两次 —— ✅ 已确认（2026-12-10）：**导读与重复的正文均保留**，不作删改
  - `难民` 仅在机构名 `联合国难民署（UNHCR）` 内出现，正文另用“境内流离失所者（IDPs）”，**未据此圈 `难民`**（与记录 7 中“宾格利难民救助/收容难民”属实质难民语境不同）
  - `UNHCR办事处` 与 `联合国难民署（UNHCR）` 判为同一机构，合并为一条；`该部` 指 `社会福利、救济与安置部`，不重复立条
  - `吴哥哥伦`：原文写作“吴哥哥伦(ကိုကိုလွင်)”，按“敬称按原文保留”标 `吴哥哥伦`，缅文括注不进入实体；`巴纳比·琼斯（Barnaby Jones）` 按“中文音译（英文原名）”保留

### 记录 8 — 缅甸与白俄罗斯签署电力领域合作记录（缅华网）

- 取稿说明：该 URL 直接抓取同样返回 **HTTP 500**，改用浏览器打开后取到正文（页面正常渲染）。缅华网两篇均为此情况，后续该站一律改用浏览器取稿
- 语种：**中文**（缅华网），四字段全中文；成稿 7 段 = 标题 + “文章导读”（deck）+ 正文 5 段
- 版面说明：日期行、`缅华网 小玉报道` 署名、`来源 ：Popular News Journal`、上一篇/下一篇、评论列表、最新导读、热门文章**均未写入 `text`**
- 时间处理：`10月27日` → `10月27日（2026-10-27）`，共 2 处（deck 与正文首段各 1 次）；年份按稿件发表日期 2026-10-29 推定
- 已圈事件词：`投资`（在相关技术与投资领域加强协作）——在 21 词表内
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 签署合作协议 / 合作记录（RoC） | 签署电力领域合作记录 | 高频，建议评估是否单列“协议签署” |
  | 论坛 / 展会 | 第30届能源与生态论坛、Energy Expo | 建议评估“会议/展会”类 |
  | 输电线路升级 | 升级两国间高压输电线路 | 基础设施类；若扩“电力/电网”可一并考虑 |
  | 技术援助 / 人力资源培训 | 提供技术援助、派遣学员 | 非事件 |

- 边界判断说明：
  - `第30届能源与生态论坛`、`Energy Expo` 均为**活动/展会名称**，四类实体无对应类别（既非机构也非地点），未收录，仅备注留档
  - `高压输电线路` 未按“铁路/管道”类词表硬套——词表内无“输电线路”，且其不是独立地名，故 `locations` 只保留 `缅甸 / 白俄罗斯 / 明斯克`
  - `吴哥哥伦(ဦးကိုကိုလွင်)`：与本批记录 7 的“吴哥哥伦(ကိုကိုလွင်)”为**同一人**（原文缅文拼写略有差异），实体统一为 `吴哥哥伦`，缅文括注不入实体
  - `职业大学、培训学校` 为泛指，未立条

### 记录 9 — Myanmar Regime Airstrikes Kill 32 Children Since Genocide Verdict（The Irrawaddy）

- 取稿说明：`web_fetch` 直接失败（TypeError: fetch failed），改用浏览器取到全文；该站正文不在 `<article>` 容器内，需取整页文本
- 语种：**英文**（The Irrawaddy），`text` 保留英文原文，实体字段译成中文；成稿 18 段 = 标题 + 正文 17 段
- 版面说明：`By Myo Pyae December 4, 2026` 署名行、浏览量/分享按钮、两处图片说明（"Children killed in regime airstrikes over the last week"、"Locations of regime airstrikes and the number of children killed"）、`RelatedPosts` 区块、Tags、Similar Picks、页脚导航与 Cookie 提示**均未写入 `text`**
- 时间处理（共 9 处括注，均补 ISO 日期）：
  - `Between Nov. 26 and Dec. 4` → `Nov. 26 (2026-11-26) and Dec. 4 (2026-12-04)`
  - `On the afternoon of Nov. 26` → `(2026-11-26)`；`on Nov. 28`（2 处）→ `(2026-11-28)`；`On Dec. 3` → `(2026-12-03)`；`As of Nov. 30` → `(2026-11-30)`
  - `on Thursday` → `on Thursday (2026-12-03)`：按发布日 2026-12-04 为**周五**倒推，周四即 12-03，且与正文 "On Dec. 3" 的无人机袭击同日，相互印证
  - `UNICEF said Tuesday` → `said Tuesday (2026-12-01)`：按发布日倒推周二
- 已圈事件词：`空袭`（airstrikes/air raids/bombed）、`袭击`（attacked/aerial massacres）、`爆炸`（500-pound bombs struck / dropped bombs）、`武装`（resistance fighters、ethnic Arakan Army 等武装冲突主体，按 2026-12-10 细则：无“武装”字样也圈）——均在 21 词表内；`政变`**不圈**（"since the coup five years ago" 仅作时间背景）
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 种族灭绝（genocide） | found it guilty of genocide | **建议评估**，本批已多次出现 |
  | 无人机袭击（suicide drones / drone dropped bombs） | suicide drones、a regime drone dropped bombs | **建议优先扩表** |
  | 炮击（artillery shells） | artillery shells struck | 建议评估 |
  | 平民伤亡 / 死亡人数统计 | 19,771 civilians had been killed… | 数字类，建议评估 |
  | 学校、寺院、婚礼场所遭袭 | attacked schools, a monastery, a wedding venue | 属“袭击”对象，不单列 |
  | 谴责 / 国际压力 | UK, Canada… condemned | 非事件 |

- 边界判断说明：
  - `德耶谬（Thayet）`：地名按《缅甸地名译名核查表》“Thayetmyo 代德 → 德耶谬”的更正译名取定；`Thayet District Command` 作为机构译为 `德耶谬县指挥部`
  - `掸邦南部`：原文 "Southern Shan State"，按原文的范围表述写“掸邦南部”，未压缩成“掸邦”
  - `妙乌（Mrauk-U）`、`若开邦`、`克耶邦`、`马圭省` 与核查表一致；`辛邦圭（Sinbaungwe）`、`因雍村（Inyon）`、`莫别（Mobye）`、`贝贡镇区（Pekon Township）`、`德莫索镇区（Demoso Township）` 不在表内，按音译 + 括注原文
  - `武装`：正文只用 "resistance fighters"、"ethnic Arakan Army"，未出现 armed/武装 字样，原未圈；经 2026-12-10 指示**已圈上**，并定为通则（出现武装冲突主体即圈），后续稿件按此执行
  - `伊洛瓦底（The Irrawaddy）` 作为媒体机构收录（前批写作《伊洛瓦底》，本篇按“中文译名（原文）”格式）
  - `UN rights chief Volker Turk` 只作人物 `沃尔克·蒂尔克（Volker Turk）`，未据“UN rights chief”另立“联合国人权高专办”（原文未出现该机构全称）
  - **汉字待核**：`辛邦圭`、`因雍村`、`莫别`、`贝贡镇区`、`德莫索镇区`、`妙乌`、`德耶谬县指挥部`、`奈蓬拉`、`班亚·孔昂`、`沃尔克·蒂尔克`

### 记录 10 — 吴敏昂莱主持第11届ACMECS峰会 缅甸完成轮值主席国任期交接（缅甸金凤凰）

- 语种：**中文**（缅甸金凤凰报），四字段全中文；成稿 7 段 = 标题 + 正文 6 段（本篇无“文章导读”块），正文图片与“分享到”未写入
- 时间处理：`11月28日16时` → `11月28日（2026-11-28）16时`，年份按稿件发表日期 2026-11-30 推定；`过去二十年来` 为时长表述，未加括注
- 已圈事件词：`贸易`（“强化经贸合作”）——词表内命中，但原文用的是**“经贸”缩写**，属语义对应而非字面命中；2026-12-10 经逐项判读**裁定保留**（作为本篇回顾内容中的实质议题，与已移出的原第 7 条区分）
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 峰会 / 会议 | 第11届ACMECS峰会 | 高频，建议评估是否单列“会议” |
  | 互联互通（实体与数字） | 加强实体与数字互联互通 | 建议评估 |
  | 电子商务 / 数字经济 | 为MSME企业发展建立电子商务平台 | 建议评估 |
  | 粮食、水与能源安全 | 强调粮食、水和能源安全 | 非事件 |
  | 主席国轮值 / 职责移交 | 将轮值主席职责移交给泰国总理 | 礼宾性程序，非事件 |
  | 发展基金 / 财政支持 | 推动设立ACMECS发展基金 | 非事件 |

- 边界判断说明：
  - `河内国家会议中心` 按“建筑/场所保留”收录为地点（与记录 1 的“总统府接待厅”同处理）；两处机场已按定案不收
  - `内比都` 仅出现在文件名《第11届…峰会**内比都**宣言》中，**未**单独圈为地点（与“地名嵌在机构/文件名内不单列”的口径一致）
  - `ACMECS发展基金`、`ACMECS优先项目审查特设工作组` 按机构收录；`ACMECS` 统一写全称 `伊洛瓦底江—湄南河—湄公河经济合作战略（ACMECS）`，不因文中简写重复立条
  - 五国领导人只保留姓名、去职务：`吴敏昂莱`（按原文保留敬称“吴”）、`洪玛耐`、`宋赛·西潘敦`、`阿努廷·查恩维拉库尔`、`黎明兴`
  - **汉字待核**：`洪玛耐`（常见作“洪玛奈”）、`黎明兴`、`阿努廷·查恩维拉库尔`、`宋赛·西潘敦`——均按本篇原文写法，未改用其他常见译名
  - `MSME` 为文中缩写，未立条（非机构名）

### 记录 11 — 东盟峰会维持缅甸参会限制 设条件开放回归路径（缅甸金凤凰）

- 语种：**中文**（缅甸金凤凰报），四字段全中文；成稿 6 段 = 标题 + 正文 5 段（无“文章导读”块），正文图片与“分享到”未写入
- 时间处理：`11月15日` → `11月15日（2026-11-15）`，年份按稿件发表日期 2026-11-17 推定
- **原文疑似缺字，未改动**：第 4 段“东盟**于年**达成的五点共识”——“于”与“年”之间缺年份（应为 2021 年）。按“text 照录原文”未擅自补字；因源文本身缺年份，此处**不加日期括注**，请技术侧留意，或由我按 2021 年补成“于2021年达成”（**待你指示**）
- 相对时间未加括注：`过去几个月中`（无法定位到确定月份）、`日前`（疑指同一次 11 月 15 日峰会，源文未明说）——两者属模糊时段/模糊时点，强行括注会引入不可靠信息，故保留原文
- 已圈事件词：**无**（`events: []`）——原按“武装冲突”字样圈了 `冲突`、`武装`，经 2026-12-10 指示**撤回**：本篇是外交议程稿，武装冲突只作**背景**（“武装冲突仍在持续”“五点共识要求立即停止武装冲突”），不是本篇报道的直接事件
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 峰会 / 外长会议 | 第49届东盟峰会、东盟外长会议 | 高频，建议评估“会议”类 |
  | 五点共识 / 接触方针 | 东盟五点共识、以进展为基础的接触方针 | 机制类，非事件 |
  | 政治代表权 / 参会限制 | 恢复全面政治代表权、继续实施限制 | 非事件 |
  | 斡旋 / 外交接触 | 由东盟进行斡旋、加强接触 | 建议评估“外交斡旋” |
  | 人道主义援助 | 提供人道主义援助 | 建议评估（本批已多次出现） |

- 边界判断说明：
  - `东盟` 全篇统一为一条，文中“东盟组织”“东盟各国领导人”“东盟成员国”不重复立条
  - `缅甸外交部` 按“部委由职务/机构名直接出现即收”收录；`东盟事务局` 为其内设司局，未单独立条（如需收录请示下）
  - `东盟峰会`、`东盟外长会议`、`东盟高级别会议` 均为会议名称，四类实体无对应类别，未收录
  - 本篇**无具名人物**（只写“东盟各国领导人”“缅甸领导人”“局长”），`persons` 为空，属正常
  - `泰国` 在“泰国及部分东盟国家加强了与缅甸的接触”中出现，收为地点

### 已移出本批次的条目（不计入 60 条）

- **2026-12-10 裁决**：原第 7 条（旧编号）《西方施压缅甸谋求妥协 多方发声呼吁尊重主权》（缅甸金凤凰，2026-12-08）**整条移出本批次**；移出后编号顺延，原第 8–12 条改为第 7–11 条（正文备注与参考来源序号已同步）
- **移出理由**：该篇是安理会公开会议与联合国人权理事会各方发言的汇编，21 词表内的候选词（选举、冲突、制裁、空袭、难民）全部属议题性或背景性提及，没有本篇直接报道的事件
- **原文**：http://www.mmgpmedia.com/static/content/RD/2026-12-08/1579914544883568640.html
- 该篇 7 处事件词上下文的逐项判读已在会话中提交，正文与备注不再保留于本文件

### 记录 12 — China, Russia Rally Behind Myanmar Regime at UN Security Council（The Irrawaddy）

- 取稿说明：`web_fetch` 直接失败，改用浏览器取到全文（与记录 9 同一站，正文不在 `<article>` 容器内）
- 语种：**英文**（The Irrawaddy），`text` 保留英文原文，实体字段译成中文；成稿 23 段 = 标题 + 正文 22 段
- 版面说明：`By The Irrawaddy December 8, 2026` 署名行、浏览量/分享按钮、**两处图片说明**（"The UN Security Council meeting on Myanmar is held in New York on Monday."、"Russian Ambassador… speaks at the UN Security Council meeting"、"Chinese Ambassador… addresses…"）、两个**小标题**（"Russian backing"、"Chinese defense of Myanmar"）、`RelatedPosts`、Tags、Similar Picks、页脚导航与 Cookie 提示**均未写入 `text`**
- 时间处理（2 处）：`on Monday` → `on Monday (2026-12-07)`；`Monday’s UNSC meeting` → `Monday’s (2026-12-07) UNSC meeting`。按发布日 2026-12-08 为**周二**倒推，周一即 12-07。`Since the 2021 military coup`、`elections of 2025-26` 已含年份，未加括注
- 已圈事件词：`空袭`（airstrikes；recent wave of aerial massacres killing over 70 civilians）、`袭击`（arson attacks；aerial massacres）、`武装`（armed groups、anti-regime resistance groups 作为报道对象）——均在 21 词表内
- **按“只圈直接事件”撤回的候选词**（与已移出的原第 7 条同类判断，请你确认是否认可）：
  - `制裁`：全文多次出现（warning against Western sanctions、opposed sanctions、unlawful unilateral sanctions、Beijing criticized sanctions），但本篇**没有新的制裁事件**发生，属政策议题与既有制裁的引述 → 未圈
  - `选举`：`regime-organized elections of 2025-26`、`post-election government` 均为 2025–26 年**已完成的选举**，属背景 → 未圈
  - `政变`：`Since the 2021 military coup` 为时间背景 → 未圈（符合既定细则）
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 种族灭绝（genocide） | ruling that Myanmar committed genocide against the Rohingya | **建议评估**，本批已第 3 次出现 |
  | 安理会决议 / 表决 | ended without the adoption of a resolution | 建议评估“决议”类 |
  | 司法判决 / 国际法院裁决 | ICJ judgment、orders handed down | 建议评估 |
  | 人权 / 人道危机 | humanitarian crisis、human rights situation | 非事件 |
  | 纵火（arson attacks） | arson attacks | 可并入“袭击”，建议评估是否单列 |
  | 焦土行动（scorched-earth campaigns） | scorched-earth campaigns | 建议评估 |

- 边界判断说明：
  - `联合国安理会` 与 `Security Council`、`UNSC` 统一为一条；`联合国`（other UN bodies）另立一条；`国际法院（ICJ）` 按原文括注缩写
  - `Naypyitaw`（原文拼写）译 `内比都`，与核查表一致；`New York` 收为地点
  - `Beijing`、`Moscow` 作借代（指中国政府/俄罗斯政府），**未另立“北京”“莫斯科”地点**，已由 `中国`、`俄罗斯` 覆盖
  - 人名：`涅边贾（Vassily Nebenzia）`、`敏昂莱（Min Aung Hlaing）`、`傅聪（Fu Cong）`；英文原文无 U/Daw 敬称，故中文亦不带“吴”
  - `Rohingya` 为族群称谓，未收为地名/机构

### 记录 13 — Besieged Myanmar Military Claims Gains Near Rakhine Capital（The Irrawaddy）

- 语种：**英文**（The Irrawaddy），`text` 保留英文原文，实体字段译成中文；成稿 12 段 = 标题 + 正文 11 段
- 版面说明：`By Myo Pyae December 2, 2026` 署名行、图片说明（"Regime troops pose after seizing Arakan Army outposts in Ponnagyun Township, Rakhine State on Monday. / CINCDS"）、`RelatedPosts`、Tags、Similar Picks、页脚导航**均未写入 `text`**
- 时间处理（3 处）：`in September` → `September (2026-09)`；`September 4` → `September 4 (2026-09-04)`；`on November 26` → `November 26 (2026-11-26)`。`March 2024`、`December 3, 2023`、`in 2023`、`by 2027` 已含年份，未加括注
- 已圈事件词：`交火`（ongoing clashes）、`武装`（AA forces、the ethnic army 为报道对象）、`战斗`（21 battles to retake the three villages）、`袭击`（raided and torched、follow-up attacks）——均在 21 词表内
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 反攻 / 军事行动（Operation 4926） | counteroffensive、Operation 4926 | **建议评估“军事行动/反攻”** |
  | 围攻 / 包围 | Besieged、close in on Sittwe | 建议评估 |
  | 据点 / 军营被夺取 | recaptured three villages、seized the outposts | 建议评估 |
  | 纵火 / 焚村 | setting fire to their homes、torched | 本批第 2 次出现，建议评估 |
  | 伤亡数字 | 22 bodies、heavy casualties | 数字类，非事件 |
  | 无人机 | ammunition and drones | 装备，非事件 |

- 边界判断说明：
  - **三个村名与记录 4（中文稿）完全对应**：`耶尤彬（Yeyoepyin）`、`坎蒙多（Khamaungtaw）`、`萨当波（Hsartaungboh）`；记录 4 是中文原文写法，本篇按“中文音译（原文）”补括注，两边用字保持一致
  - `瑞敏甘海军基地（Shwe Min Gan Naval Base）`：**经 2026-12-10 指示改归地点**（原列机构），原文顺序位于 `萨当波` 之后；机构仅余 `若开军（AA）`
  - `实兑`、`皎漂`、`若开邦`、`钦邦` 在核查表内且已核，用中文名不另加括注；`百力瓦`、`邦纳均镇区`、`马楠` 表外，按音译 + 括注原文
  - `Operation 4926` 为行动代号，四类实体无对应类别，未收录（仅备注）
  - `the military`、`regime forces` 为泛指，未补成“缅甸国防军”（原文没有该名称）
  - **汉字待核**：`耶尤彬`、`坎蒙多`、`萨当波`、`邦纳均镇区`、`马楠`、`瑞敏甘海军基地`、`吞妙奈`

### 记录 14 — Myanmar Regime Rejects ‘Unfair’ Rohingya Genocide Ruling at ICJ（AFP / The Irrawaddy 转载）

- 语种：**英文**（AFP 稿，The Irrawaddy 发布），`text` 保留英文原文，实体字段译成中文；成稿 21 段 = 标题 + 正文 20 段
- 版面说明：`By AFP November 20, 2026` 署名行、图片说明（"The ICJ's reading of the judgment in the Myanmar genocide case brought by the Gambia. / ICJ"）、**小标题**（"No enforcement"）、`RelatedPosts`、Tags、Similar Picks、页脚导航**均未写入 `text`**；文末 `AFP / News Agency` 作者卡亦未写入
- 时间处理（3 处）：`said Friday` → `Friday (2026-11-20)`（发布日即周五，同日）；`on Thursday` → `Thursday (2026-11-19)`；`This year` → `This year (2026)`。`2017 crackdown`、`2021 coup`、`in 2022`、`80-year history` 已含年份或为时长表述，未加括注
- 已圈事件词：`难民`——`Hundreds of thousands of Rohingya were forced to flee to neighbouring Bangladesh`、`ordered refugees to be given safe passage home`；虽为 2017 年事实，但 2026-12-10 经确认**按“难民”圈入**。本篇其余无词表内直接事件
- **按“只圈直接事件”撤回的候选词，请你确认**：
  - `难民`：原按“2017 年历史事实”未圈，**经 2026-12-10 指示已圈入**；据此确定口径：**大规模人口逃亡/流离失所事实出现即圈 `难民`，不因其为历史叙述而排除**
  - `袭击`：`after a series of attacks left a dozen security personnel dead`——指 2017 年系列袭击，背景 → 未圈
  - `政变`：`in a 2021 coup`，时间背景 → 未圈（既定细则）
  - `选举`：`deeply restricted elections`，指 2026 年已完成选举 → 未圈
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 种族灭绝（genocide） | committed genocide against its Rohingya minority | **建议优先扩表**（本批第 4 次出现） |
  | 司法裁决 / 国际法院判决 | historic ruling、judgment、verdicts | 建议评估 |
  | 性暴力 / 针对儿童的暴力 | widespread sexual violence、extreme violence against children | 建议评估 |
  | 强制迁移 / 村庄被毁 | forced to flee、villages were systemically destroyed | 建议评估 |
  | 赔偿 | awarded compensation | 非事件 |
  | 记者会 | press conference | 建议评估“会议/记者会” |

- 边界判断说明：
  - `内比都` 对应原文 dateline `NAYPYITAW` 与 `the capital Naypyitaw`，与核查表一致
  - `中国`、`美国`（`U.S.`/`Washington` 借代）、`南非`、`以色列`、`加沙`、`孟加拉国`、`若开邦` 均按地名收录；`Washington` 未另立“华盛顿”
  - `国际法院（ICJ）` 为唯一机构；`top UN court`、`the court` 同指，未另立 `联合国`
  - 人名：`凯凯梭（Khaing Khaing Soe）`、`敏昂莱（Min Aung Hlaing）`、`昂山素季（Aung San Suu Kyi）`；英文原文均无 U/Daw 敬称，中文亦不带“吴”“杜”
  - `Rohingya` 为族群称谓，未收为地名/机构；`Gambia` 仅出现在图片说明，未收
  - **汉字待核**：`凯凯梭`

---

### 记录 15 — Myanmar Regime Routs Resistance HQ on Bago–Mon Border（The Irrawaddy）

- 语种：**英文**（The Irrawaddy），`text` 保留英文原文，实体字段译成中文；成稿 14 段 = 标题 + 正文 13 段
- 版面说明：`By Myo Pyae November 10, 2026` 署名行、图片说明（"Regime troops pose for photo after seizing the NUG’s Special Region Military Command HQ in Kyaikhto Township, Mon State on Sunday. / CINCDS"）、`RelatedPosts`、Tags、Similar Picks、页脚导航**均未写入 `text`**
- 时间处理（5 处，均补年份 2026）：`on Nov. 3` → `Nov. 3 (2026-11-03)`；`From Nov. 4 to 7` → `Nov. 4 (2026-11-04) to 7 (2026-11-07)`；`On Nov. 8` → `Nov. 8 (2026-11-08)`；`on Sept. 24` → `Sept. 24 (2026-09-24)`
- 已圈事件词：`战斗`（intense fighting、ground battles）、`交火`（the clashes）、`空袭`（airstrikes using drones and fighter jets；previously bombed）、`袭击`（the regime raid）、`武装`（KNLA、PDF、resistance forces 为报道对象）——均在 21 词表内，且都是本篇直接报道的交战行为
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 军事行动 / 反恐行动 | “counter-terrorism operation” | 建议评估“军事行动” |
  | 据点被攻占 / 武器缴获 | seized 11 resistance bases、seized 97 small arms | 建议评估 |
  | 无人机作战 | airstrikes using drones、drones and fighter jets | 建议评估（本批多次出现） |
  | 伤亡与弹药数字 | 12,285 ammunitions、heavy casualties | 数字类，非事件 |
  | 逃兵 / 叛逃（defector） | Air Force defector、military defector | 非事件 |

- 边界判断说明：
  - `勃固省`、`孟邦` 在核查表内且已核；`登扎亚（Theinzayat）`、`吉桃镇区（Kyaikhto Township）`、`瑞金镇区（Shwegyin Township）` 表外，按音译 + 括注原文
  - `特别区域军事指挥部`（NUG 的 Special Region Military Command）作为机构收录；未把 `Special Region Military Command HQ` 当地点（原文中它是被攻占的军事指挥机构）
  - `克伦民族解放军（KNLA）`、`人民防卫军（PDF）`、`民族团结政府（NUG）` 均按“中文全称（英文缩写）”收录，同篇简写不重复立条
  - `Myanmar’s military regime`、`the military`、`regime troops` 为泛指，未补成“缅甸国防军”
  - **汉字待核**：`登扎亚`、`吉桃镇区`、`瑞金镇区`、`特别区域军事指挥部`、`奈温昂`、`津尧`

---

### 记录 16 — Resistance Forces Inflict Heavy Losses on Regime Troops in Indaw（The Irrawaddy）

- 语种：**英文**（The Irrawaddy），`text` 保留英文原文，实体字段译成中文；成稿 17 段 = 标题 + 正文 16 段
- 版面说明：`By Myo Pyae October 28, 2026` 署名行、**两处图片说明**（"Troops of Katha District PDF Battalion 2…"、"Ammunition and military equipment seized by resistance forces…"）、正文中一处单独的 `—` 分隔符、`RelatedPosts`、Tags、Similar Picks、页脚导航**均未写入 `text`**
- 时间处理（8 处）：`on October 4`（2 处）→ `(2026-10-04)`；`at the end of April` → `(2026-04)`；`on October 23` → `(2026-10-23)`；`on October 25 and 26` → `(2026-10-25) and 26 (2026-10-26)`；`reported on Monday`、`faced heavy losses on Monday` → `(2026-10-26)`（按发布日 2026-10-28 为周三倒推，周一即 10-26）
- 已圈事件词：`战斗`（anti-regime fighting、fierce clashes）、`交火`（intense clashes）、`空袭`（bomb the area from the air、bombing）、`袭击`（ambushed）、`武装`（PDF / KIA / ABSDF / resistance forces 为报道对象）、`难民`（**residents of at least 35 villages forced to flee their homes**，按 2026-12-10 确立的“大规模逃亡/流离失所即圈”口径）——均在 21 词表内
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 伏击（ambush） | resistance ambushes、were ambushed | 本批高频，**建议评估** |
  | 攻势 / 反攻 | junta offensive、clearance operations | 建议评估“军事行动” |
  | 被俘 / 投降 | captured、surrendered、voluntarily surrendered | 建议评估 |
  | 道路控制权 | retook control of the Mandalay-Myitkyina road | 属战果表述，非事件 |
  | 伤亡与缴获数字 | 50 bodies、700 troops | 数字类，非事件 |

- 边界判断说明：
  - **`曼德勒－密支那公路`、`因多-迪姜公路（Indaw-Tigyaing Road）` 已收入 `locations`**：按第二节 §2.1 第 3 条“**作为新闻事件发生地的建筑/场所收入**”通则——本篇正文中两路均为交战/行军直接发生地（`regime retook control of … the Mandalay-Myitkyina road`、`advanced along the Indaw-Tigyaing road`、`bodies were spotted near villages on the Indaw-Tigyaing road`）；如你认定道路一律不作地点，我可整批移除
  - `实皆省`、`克钦邦` 在核查表内且已核；`因多镇区`、`温托`、`迪姜`、`南特村`、`马奥贡村` 表外，按音译 + 括注原文
  - `马达雅苗曼部队` 中的 `马达雅`（Madaya）为地名但仅嵌在部队名内，未单列地点（与“地名嵌在机构名内不单列”一致）
  - `因多革命（IR）` 为地方新闻信息页，按机构收录；`第331/332战术指挥部`、`第33轻步兵师（LID）` 按军事单位收录
  - `Myanmar junta`、`regime troops`、`pro-democracy forces` 为泛指，未补成“缅甸国防军”
  - `Colonel`/`Col.` 等军衔已去除；`津尧（Zin Yaw）` 与记录 15 为同一人，写法一致
  - **汉字待核**：`因多镇区`、`温托`、`迪姜`、`南特村`、`马奥贡村`、`第331战术指挥部`、`第332战术指挥部`、`第33轻步兵师`、`因多革命`、`马达雅苗曼部队`、`觉温吞`、`苗登`、`觉山温`

---

### 记录 17 — 受战事影响缅泰边境通道关闭（缅甸金凤凰）

- 语种：**中文**（缅甸金凤凰报），四字段全中文；成稿 4 段 = 标题 + 正文 3 段（无“文章导读”块），正文图片与“分享到”未写入
- 时间处理（4 处）：`10月30日` → `(2026-10-30)`；`截至10月30日晚` → `(2026-10-30)`；`10月29日` → `(2026-10-29)`；`10月30日至11月5日` → `(2026-10-30至2026-11-05)`。年份按稿件发表日期 2026-11-02 推定
- 已圈事件词：`交火`（地面交火暂时平息、尚未发生新的交火）、`冲突`（冲突地区、参与冲突的武装组织）、`空袭`（**缅甸国防军使用无人机投掷重型炸弹**，语义对应“空袭”，原文无“空袭”二字）、`武装`（疑似武装组织、参与冲突的武装组织）——均在 21 词表内
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 无人机投弹 | 使用无人机投掷重型炸弹 | 与“空袭”重叠，本批已多次出现，**建议评估是否单列“无人机打击”** |
  | 通道关闭 / 口岸临时封闭 | 临时暂停非法通道的货物进出活动 | 建议评估“口岸/通道管制” |
  | 增兵 / 军事部署 | 增派兵力、补充武器、部署兵力和重型武器 | 建议评估 |
  | 越境子弹 / 炮弹落入 | 炮弹及子弹落入泰国境内 | 属冲突外溢，建议评估 |
  | 反击准备 / 交战规则 | 按照交战规则做好反击准备 | 非事件 |

- 边界判断说明：
  - `泰缅友谊大桥`（湄索县）：**经 2026-12-10 指示收入地点**（桥梁算地点）；位置在原文顺序中位于 `湄索县` 之后
  - `明莱班村`：原文写作 `明莱班村（မင်းလက်ပံရွာ）`，实体保留中文名，缅文括注不入实体；`惠玛哈旺村（Huai Maha Wong）`、`帕蓬县（Phop Phra）` 按原文括注保留
  - `妙瓦底`、`湄索县`、`达府`、`泰国`、`缅甸` 按地名收录；`湄索县` 在泰国一侧（Mae Sot），中文用字与来源一致
  - `阿努廷`：本篇原文作 `泰国总理阿努廷`（简称），实体按原文写 `阿努廷`；与记录 10 的 `阿努廷·查恩维拉库尔` 为同一人，按“保留原文”未强行统一
  - `泰国边防部队`、`泰国军方`、`泰国政府`、`缅甸政府`、`缅甸国防军` 均按原文出现的机构写法收录；`安全部门` 为泛指未立条
  - `交战规则（Rules of Engagement）` 为术语，未立条

---

### 记录 18 — China Reopens Trade Through Border Crossings Controlled by Armed Groups（The Irrawaddy）

- 语种：**英文**（The Irrawaddy），`text` 保留英文原文，实体字段译成中文；成稿 14 段 = 标题 + 正文 13 段
- 版面说明：`By The Irrawaddy November 2, 2026` 署名行、图片说明（"The Kyin San Kyawt border crossing in Muse, controlled by the Brotherhood Alliance, in 2024 / The Irrawaddy"）、`RelatedPosts`、Tags、Similar Picks、页脚导航**均未写入 `text`**
- 时间处理（1 处）：`on Oct. 28` → `(2026-10-28)`。`in 2023–4` 含年份未加；`recently` 为模糊表述，未加括注
- 已圈事件词：`贸易`（边境贸易、货物进出口、走私与价格，为全篇主题）、`武装`（ethnic armed organizations、armed groups 为报道对象）——均在 21 词表内
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 货物禁令 / 限制解除 | lifted restrictions、previously banned imports | 建议评估“禁运/贸易限制” |
  | 走私 | smuggling、smugglers | **建议评估**（本批第 2 次出现） |
  | 查扣 / 拦截 | tries to intercept them | 建议评估 |
  | 税收 / 关税 | no longer tax imports、proper tax payments | 非事件 |
  | 物价上涨 | pushing up prices for consumers | 非事件 |
  | 检查站 / 关卡 | checkpoints、customs checkpoint | 建议评估“口岸/关卡” |

- 边界判断说明：
  - **`口岸` 暂按地点收入，待你确认**（承接 2026-12-10“桥梁算地点”的口径类推）：`金三角口岸（Kyin San Kyawt）`、`辛漂信口岸（Sinphyushin）`、`南多口岸（Nandaw）`、`南坎（Namhkam）` 均写入 `locations`；若判定口岸不算地点，将删除前三条（`南坎` 为城镇，仍保留）
  - `Kyin San Kyawt` 按该站同系列报道的中文叫法写作 `金三角口岸`；`Sinphyushin`、`Nandaw` 暂无通行中文名，暂音译并括注原文
  - `木姐`、`皎梅`、`彬乌伦`、`曼德勒`、`仰光`、`腊戍` 与核查表一致；`昔卜（Hsipaw）`、`瑙丘（Nawnghkio）`、`南坎（Namhkam）` 表外，按音译 + 括注原文；`掸邦北部` 按原文 `northern Shan` 译
  - `Brotherhood Alliance`（兄弟会联盟）仅出现在图片说明，未收；`Kachin forces` **按原文补入机构**，写作 `克钦武装力量（Kachin forces）`，不臆补为“克钦独立军（KIA）”（2026-12-10 指示）
  - `the military regime` 为政体描述而非机构名，未收；`中国政府`（the Chinese government）按原文收录
  - `Min Aung Hlaing` 原文称 `putschist president`，按“去职衔”只保留 `敏昂莱（Min Aung Hlaing）`
  - **汉字待核**：`蕾叶乌`、`金三角口岸`、`辛漂信口岸`、`南多口岸`、`昔卜`、`瑙丘`

---

### 记录 19 — Myanmar Regime Forces Beached in Battle for Sittwe（The Irrawaddy）

- 语种：**英文**（The Irrawaddy），`text` 保留英文原文，实体字段译成中文；成稿 18 段 = 标题 + 正文 17 段
- 版面说明：`By Lin Thit October 13, 2026` 署名行、图片说明（"Arakan Army troops pose after they destroyed and seized junta gunboats in Kyauktaw Township, Rakhine State in February 2024. / AA Info Desk"）、`RelatedPosts`、Tags、Similar Picks、页脚导航**均未写入 `text`**
- 时间处理（4 处）：`Since Oct. 7` → `(2026-10-07)`；`on Oct. 8` → `(2026-10-08)`；`As of Monday` → `(2026-10-12)`（按发布日 2026-10-13 为周二倒推）；`Last month` → `(2026-09)`。`Nearly one month later`、`recently`、`daily`/`Every day` 为时长、模糊或习惯性表述，未加括注
- 已圈事件词：`战斗`（Fierce battles、first three days of fighting）、`空袭`（backed by airstrikes、a dozen aircraft come and strike）、`袭击`（The attack on Nga Pyi Island、attacked by AA drones and artillery）、`武装`（AA 作为武装主体为报道对象）——均在 21 词表内
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 炮击 / 炮火 | artillery fire、firing heavy artillery、daily volleys | **建议评估“炮击”**（本批高频） |
  | 围攻 / 围城 | laying siege to the state capital、imminent siege | 建议评估 |
  | 舰船被击 / 海战 | gunboats、three ships hit、two sustaining damage | 建议评估“海战/舰船” |
  | 据点被夺取 | seized regime sentry bases、overrun two outposts | 建议评估 |
  | 征兵 / 强征入伍 | conscripts as cannon fodder | 建议评估 |
  | 海军基地 | Shwe Mingan / Taung Maw Oo naval base | 已按地点收录（2026-12-10），无需扩表 |

- 边界判断说明：
  - **本篇无具名人物**（全文只有 sources、a Pauktaw resident、a Sittwe resident），`persons` 为空
  - `瑞敏甘海军基地`：本篇原文拼作 `Shwe Mingan Naval Base`，记录 13 拼作 `Shwe Min Gan Naval Base`，**同一基地，中文统一为 `瑞敏甘海军基地`，括注保留各篇原文拼法**；按 2026-12-10 指示，`瑞敏甘海军基地` 与 `东莫乌海军基地（Taung Maw Oo Naval Base）` 均由 `organizations` 改归 `locations`
  - `实兑地区作战指挥部（Sittwe Regional Operations Command）` 按军事指挥机构收录（指挥机构归 `organizations`，实体设施归 `locations`）
  - `实兑镇区`（Sittwe Township）与 `实兑` 同指，只立 `实兑` 一条；`邦纳均（Ponnagyun）` 与记录 13 的 `邦纳均镇区（Ponnagyun Township）` 为同地，本篇补注原文
  - `恩加比岛（Nga Pyi Island）`、`阿敏昆村（Amhyint Kyun Village）`、`加拉丹河三角洲（Kaladan River delta）` 表外，按音译 + 括注原文
  - `马圭省`、`勃固省`、`伊洛瓦底省` 按 `Magwe, Bago and Ayeyarwady`（若开邦边界所邻省）译；`马楠（Manaung）` 与记录 13 写法一致
  - `Kyauktaw` 仅出现在图片说明，未收；`Chinese investment projects` 只作 `中国` 地点计，未立机构
  - **汉字待核**：`恩加比岛`、`阿敏昆村`、`加拉丹河三角洲`、`东莫乌海军基地`、`包多`、`拉代当`、`百力瓦镇区`

---

### 记录 20 — Ta’ang Rebels ‘Building New Bridge to China at Namhkam’（The Irrawaddy）

- 语种：**英文**（The Irrawaddy），`text` 保留英文原文，实体字段译成中文；成稿 12 段 = 标题 + 正文 11 段
- 版面说明：`By The Irrawaddy October 6, 2026` 署名行、**两处图片说明**（"The blueprint for the Namhkam–Nongdao crossing upgrade"、"Cargo trucks at Namhkam–Nongdao crossing /CJ"）、`RelatedPosts`、Tags、Similar Picks、页脚导航**均未写入 `text`**
- 时间处理（4 处）：`opened in January` → `(2026-01)`；`by the end of the year` → `(2026)`；`in September` → `(2026-09)`；`in March this year` → `(2026-03)`。`early 2024`、`By the end of 2023`、`Operation 1027` 已含年份，未加括注
- 已圈事件词：`贸易`（boost trade、imports/exports、border trade 为全篇主题）、`武装`（TNLA、MNDAA 为武装主体且为报道对象）——均在 21 词表内
- **按“只圈直接事件”未圈的候选**：
  - `战斗`：`During the fighting, China frequently restricted exports`——指 2023–24 年 Operation 1027 期间的战事，属时间背景 → 未圈
  - 全篇未出现 `冲突`、`空袭`、`袭击` 等词
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 桥梁建设 / 基建工程 | building new bridge、project envisions | 建议评估“工程建设” |
  | 口岸升级 / 开放 | upgrading the checkpoint、opened the border gate | 建议评估“口岸”类事件 |
  | 封锁 / 出口限制 | restricted exports or closed the gate entirely | 建议评估“禁运/封锁” |
  | 征收 / 补偿纠纷 | demanded compensation | 建议评估 |
  | 矿产出口 | coal, rice, sugarcane, timber, rare earths | 属贸易品类，不单列 |

- 边界判断说明：
  - **本篇正文未出现“缅甸”字样**（仅 Tags 有 Myanmar，已排除），故 `缅甸` 未收为地点；`中国` 按正文 `China` 收录
  - **桥梁未立条**：原文只说 `new two-lane bridge` / `the bridge`，**无专名**，四类实体不收录；若你认为应按工程设施补一条（如“南坎瑞丽江大桥”），请示下
  - `金三角口岸（Kyin San Kyawt）`、`木姐`、`105码贸易区（105-Mile Trade Zone）` 与记录 18 写法保持一致；`南坎（Namhkam）` 与记录 18 一致
  - `瑞丽江（Shweli River）`：原文括注 `or Ruili in Chinese`，按江名收为地点；`瑞丽`（Ruili city）另立一条（中方一侧城市）
  - `弄岛（Nongdao）` 为中缅边境中方口岸一侧地名；`南宫村（Nawngting）` 表外音译
  - `南渡（Namtu）`、`曼通（Mantong）` 为 TNLA 控制区矿产出口地，表外按音译 + 括注原文
  - `蕾叶乌（Lway Yay Oo）` 与记录 18 同一人（TNLA 发言人），写法一致
  - `The regime` 为泛指，未成立为机构
  - **汉字待核**：`弄岛`、`南宫村`、`南渡`、`曼通`、`105码贸易区`、`瑞丽江`

---

### 记录 21 — Battles Erupt in South Chin as Regime Launches Second Push for Rakhine Gateway（The Irrawaddy）

- 语种：**英文**（The Irrawaddy），`text` 保留英文原文，实体字段译成中文；成稿 13 段 = 标题 + 正文 12 段
- 版面说明：`By The Irrawaddy October 1, 2026` 署名行、**两处图片说明**（开篇 "An aerial view of damage in Kindwe town following airstrikes…"、中段 "Weapons and ammunition seized from regime forces during their failed Kanpetlet offensive in May 2026./ CPA"）、`RelatedPosts`、Tags、Similar Picks、页脚导航**均未写入 `text`**
- 时间处理（6 处）：`last Saturday` → `(2026-09-26)`（按发布日 2026-10-01 为周四倒推）；`on September 23` → `(2026-09-23)`；`by the 26th` → `(2026-09-26)`；`In late May` → `(2026-05)`；`in July` → `(2026-07)`；`Since May` → `(2026-05)`。`upcoming dry season`、`just months after`、`50-km` 未加括注
- 已圈事件词：`战斗`（Fierce battles）、`交火`（triggered clashes）、`空袭`（backed by airstrikes、daily air barrage、heavy air support、airstrikes never stopped）、`武装`（AA、Chin People’s Army、Yaw Defense Force、PDF 为武装主体）、`难民`（**residents of at least eight villages along the road have fled their homes**）——均在 21 词表内
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 攻势 / 二次推进 | second push、offensive、counteroffensive | **建议评估“军事攻势”**（本批高频） |
  | 炮火 / 空中火力压制 | daily air barrage、heavy air support | 可并入“空袭”，建议评估 |
  | 征兵 / 强制兵役 | conscripts drafted under the mandatory military service law | 建议评估（本批第 2 次） |
  | 阵亡与缴获 | killed or wounded、large caches of weapons seized | 数字类，非事件 |
  | 交通枢纽 | key transport hub | 非事件 |

- 边界判断说明：
  - `若开军（AA）`、`百力瓦镇区`、`敏达` 等与前面记录写法一致；`第77轻步兵师` 按军事单位收录（去“师”字号级差与前批一致）
  - `隆舍军械厂（Laungshae Ordnance Factory）`：**经 2026-12-10 指示归入地点**（原文顺序位于 `马萨兑村` 之后），已从 `organizations` 移出；`第77轻步兵师（77th Light Infantry Division）` 补注原文
  - `钦邦人民军（CPA）`、`尧防卫军（Yaw Defense Force）` 为本批新出组织，**汉字待核**；`CPA` 缩写取自同篇图片说明署名
  - `甘佩莱镇区（Kanpetlet Township）`、`京兑镇（Kyindwe）`、`隆舍（Laungshae）`、`敏东（Mindon）`、`额贝（Ngape）`、`班当（Pandaung）`、`额代羌（Ngathaingchaung）`、`马萨兑村（Masatwi）`、`索镇区（Saw Township）`、`民比亚（Minbya）`、`色多卡拉（Sedoktara）` 均表外，按音译 + 括注原文
  - `southern Chin State`（南钦）与 `Chin State` 同指，只立 `钦邦` 一条；`northern Rakhine`、`southern Chin` 不另立
  - `50-km Laungshae–Kyindwe road`：**公路无专名，未立条**（与本批“道路待裁定”一致；若道路算地点，此处可补 `隆舍-京兑公路`）
  - `The Irrawaddy` 为媒体署名，不入实体
  - **汉字待核**：`隆舍`、`京兑镇`、`甘佩莱镇区`、`敏东`、`额贝`、`班当`、`额代羌`、`马萨兑村`、`索镇区`、`民比亚`、`色多卡拉`、`钦邦人民军`、`尧防卫军`、`隆舍军械厂`、`纽吞昂`

---

### 记录 22 — Kokang’s MNDAA Joins Peace Talks with Myanmar Regime（The Irrawaddy）

- 语种：**英文**（The Irrawaddy），`text` 保留英文原文，实体字段译成中文；成稿 13 段 = 标题 + 正文 12 段
- 版面说明：`By Maung Kavi September 28, 2026` 署名行、图片说明（"The Myanmar National Democratic Alliance Army meets with the National Solidarity and Peacemaking Negotiation Committee in Naypyitaw on September 24, 2026. / GNLM"）、`RelatedPosts`、Tags、Similar Picks、页脚导航**均未写入 `text`**
- 时间处理（2 处）：`last Thursday` → `(2026-09-24)`；`Thursday’s meeting` → `(2026-09-24)`。与图片说明所记 `September 24, 2026` 相符。`over the last three years` 为时长、`the 2008 … Constitution` 已含年份，未加括注
- 已圈事件词：`和谈`（peace talks，全篇主题）、`贸易`（border trade、border trade routes）、`投资`（Chinese investment projects）、`武装`（armed group、armed struggle）、`经济走廊`（projects under the China–Myanmar Economic Corridor 因战事停滞）——均在 21 词表内
- **按“只圈直接事件”未圈的候选**：
  - `战斗`：`Fighting in the area has stalled projects`、`instead of the battlefield`——本篇直接事件是**会谈**，战事仅作背景 → 未圈
  - 无 `停火`（原文未出现 ceasefire）、无 `政变`、无 `选举`
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 网络诈骗园区 / 电诈 | online scam centers | **建议评估“电诈园区”**（本批第 2 次出现） |
  | 税收分成 | share of tax revenues | 建议评估 |
  | 特区 / 领土争议 | Special Region 1、territorial dispute | 属地域概念，已收地点 |
  | 议会席位 | joining the country’s legislature | 建议评估 |

- 边界判断说明：
  - **`中国－缅甸经济走廊（CMEC）` 未立条**：按既定口径“经济走廊属项目型名称、不算地点”，四类中亦无对应机构类别，仅在 `events` 中以 `经济走廊` 体现；若你认为应作为机构/项目收录，请示下
  - `第一特区（Special Region 1）` 为果敢特区建制，按地域收为地点；`果敢`、`掸邦北部`、`腊戍`、`木姐` 与前面记录写法一致
  - `兴威（Hsenwi）`、`贵概（Kutkai）`、`孟科（Monekoe）`、`清水河（Chinshwehaw）`、`萨尔温江（Salween River）` 表外或首次出现，均按“中文译名（原文）”处理
  - `民族团结与和平谈判委员会（National Solidarity and Peacemaking Negotiation Committee）`、`缅甸民族正义党（MNTJP）` 按机构收录；委员会全称较长，未擅自加中文缩写
  - 人名 `雅比（Yar Pyae）` 与记录 5 同一人，写法一致
  - `the central military regime`、`Parliament` 为泛指，未立条
  - **汉字待核**：`兴威`、`贵概`、`孟科`、`清水河`、`第一特区`、`民族团结与和平谈判委员会`、`缅甸民族正义党`、`雅比`

---

### 记录 23 — Myanmar Regime Seeks Military Cooperation in China, Belarus as Losses Mount（The Irrawaddy）

- 语种：**英文**（The Irrawaddy），`text` 保留英文原文，实体字段译成中文；成稿 10 段 = 标题 + 正文 9 段
- 版面说明：`By Maung Kavi September 22, 2026` 署名行、**三处图片说明**（开篇 "A regime delegation led by National Security Advisor Tin Aung San meets with Aleksandr Volfovich… in Minsk last week. / MWD"、中段 "Regime defense minister Tun Aung addresses the Beijing Shanxi Forum last week./ MWD"、"The Arakan Army displays regime POWs… on September 16, 2026. / AA Info Desk"）、`RelatedPosts`、Tags、Similar Picks、页脚导航**均未写入 `text`**
- 时间处理（6 处）：`from September 14 to 19` → `(2026-09-14) to 19 (2026-09-19)`；`from September 15 to 17` → `(2026-09-15) to 17 (2026-09-17)`；`in April` → `(2026-04)`；`on September 16` → `(2026-09-16)`。`since the 2021 coup`、`in 2023-24` 已含年份；`just weeks after` 为时长，未加括注
- 已圈事件词：`空袭`（air offensives、airstrikes and mass bombings）、`战斗`（fighting in Sittwe and Ponnagyun townships，9 月 16 日）、`袭击`（six drones … strike inside Tada-U Air Base）、`武装`（AA、KIA 为武装主体）——均在 21 词表内
- **按“只圈直接事件”未圈的候选**：
  - `政变`：`since the 2021 coup`、`coup leader Min Aung Hlaing`——时间/身份背景 → 未圈
  - `停火`：`pressured ethnic armed groups to halt fighting in Shan State`——是中方施压停战，并非停火协议 → 未圈（**如你认为可算，请示下**）
  - `冲突`：原文用 fighting / offensives，未出现 conflict 类表述 → 未圈
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 军事合作 / 军援 | military cooperation、propped up with funds, weapons, technology | **建议评估“军事合作”**（本篇主题） |
  | 无人机袭击 / FPV 自杀式无人机 | FPV suicide drones、six drones evaded air defenses | **建议评估“无人机打击”**（本批多次） |
  | 武器供应国 / 军售 | major arms supplier | 建议评估 |
  | 情报共享 / 网络安全 / 反恐 / 维稳培训 | intelligence sharing, cyber security, riot police training, counter-terrorism | 建议评估 |
  | 高层互访 / 外交出访 | visited Belarus、traveled to Beijing | 建议评估“外交访问” |
  | 指挥层改组 | reshuffles in the military command and Home Affairs Ministry | 建议评估 |

- 边界判断说明：
  - **`达杜空军基地（Tada-U Air Base）` 按地点收录**：属军事实体设施（与 `瑞敏甘海军基地` 同口径）；注意与记录 6 的“机场不算地点”不冲突——纯民航机场不计，军事基地计
  - `八莫（Bhamo）`、`索镇区（Saw Township）`、`邦纳均（Ponnagyun）` 与前面记录写法一致；`钦邦山区` 对应原文 `the Chin hills`，`克钦邦` 对应 `Kachin`
  - `北京`、`明斯克` 按城市收录；`中国`、`白俄罗斯`、`缅甸`、`掸邦`、`马圭省`、`若开邦`、`实兑`、`曼德勒` 为通行译名，不加括注
  - 机构侧：`总统府部`、`缅甸内政部` 与记录 1 写法一致；`缅甸国防部`、`中国国防部` 按“部长职衔所隐含的部委”收录；`香山论坛（Xiangshan Forum）`、`白俄罗斯国家安全委员会`、`白俄罗斯内务部`、`白俄罗斯军事学院（Belarusian Military Academy）` 均按原文机构收录
  - 人名：`丁昂山（Tin Aung San）`、`吞昂（Tun Aung）`、`董军（Dong Jun）`、`伊万·捷尔捷利（Ivan Tertel）`、`伊万·库布拉科夫（Ivan Kubrakov）`、`敏昂莱（Min Aung Hlaing）`；`Aleksandr Volfovich` 仅见图片说明，未收
  - 图片说明把香山论坛误拼为 `Shanxi Forum`，未影响正文实体
  - **汉字待核**：`八莫`、`达杜空军基地`、`钦邦山区`、`丁昂山`、`吞昂`、`伊万·捷尔捷利`、`白俄罗斯国家安全委员会`、`白俄罗斯军事学院`

---

### 记录 24 — KIA, Allies Repulse Regime Troops Trying to Reach Mansi（The Irrawaddy）

- 语种：**英文**（The Irrawaddy），`text` 保留英文原文，实体字段译成中文；成稿 12 段 = 标题 + 正文 11 段
- 版面说明：`By The Irrawaddy September 15, 2026` 署名行、图片说明（"KIA troops after capturing Mansi in 2025"，无署名）、`RelatedPosts`、Tags、Similar Picks、页脚导航**均未写入 `text`**
- 时间处理（6 处）：`on Sunday`（2 处）→ `(2026-09-13)`；`on Monday`（2 处）→ `(2026-09-14)`；`Since late August` → `(2026-08)`；`In early September` → `(2026-09)`。按发布日 2026-09-15 为周二倒推，周日即 09-13、周一即 09-14。`December 2024`、`January 8, 2025` 已含年份，未加括注
- 已圈事件词：`战斗`（The battle、fighting）、`交火`（the two sides clashed）、`袭击`（ambushed、attacked、used suicide drones to sink or burn）、`空袭`（heavy air support，同记录 21 口径）、`武装`（KIA 及盟军为武装主体）——均在 21 词表内
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 伏击（ambush） | ambushed、intercepted | **建议评估**（本批高频，第 3 次） |
  | 河上运输 / 船只被击沉 | vessels destroyed or sunk、flotilla wiped out | 建议评估“舰船被击” |
  | 围攻 / 围城 | began besieging both towns | 建议评估 |
  | 无人机袭击 | suicide drones | 建议评估（本批多次） |
  | 投降 / 被俘 | forced to surrender、some captured | 建议评估 |
  | 清剿行动 | clearance operations | 建议评估 |

- 边界判断说明：
  - `八莫（Bhamo）`、`曼德勒`、`掸邦南部` 与前面记录写法一致；`曼西（Mansi）` 为本批首次出现，**汉字待核**
  - `伊洛瓦底江（Irrawaddy River）` 按江名收为地点，与记录 9 的机构 `伊洛瓦底（The Irrawaddy）`（媒体）**不混**
  - `第236步兵营（Infantry Battalion 236）` 为具名部队建制，按机构收录；`the Myanmar military` 为泛指未立条
  - `东枝（Taunggyi）` 标为“掸邦南部”来源地，与 `掸邦南部` 并列收录
  - `瑙布（Naw Bu）` 为 KIA 发言人，军衔 `Colonel` 已去除
  - 四个村名（`康加尔扬村`、`萨瓦迪村`、`津邦村`、`新康村`）均为表外音译，**汉字待核**
  - **汉字待核**：`曼西`、`康加尔扬村`、`东枝`、`瑞古`、`萨瓦迪村`、`津邦村`、`新康村`、`瑙布`、`第236步兵营`

---

### 记录 25 — Kachin Rebels Rebuff Myanmar Regime’s Peace Talks Overture: Sources（The Irrawaddy）

- 语种：**英文**（The Irrawaddy），`text` 保留英文原文，实体字段译成中文；成稿 14 段 = 标题 + 正文 13 段
- 版面说明：`By Ah Htoi September 11, 2026` 署名行、图片说明（"KIA troops patrol during a four-day summit… in KIA-controlled Mai Ja Yang town in Kachin State in July 2016. / AFP"）、`RelatedPosts`、Tags、Similar Picks、页脚导航**均未写入 `text`**
- 时间处理（3 处）：`On Sept. 4` → `(2026-09-04)`；`in April this year` → `(2026-04)`；`only last year` → `(2025)`。`Since the 2021 coup` 已含年份；`65th anniversary` 无年份可定、`100-day window`、`decades-long` 为时长，未加括注
- 已圈事件词：`和谈`（peace talks、invitation to talks，全篇主题）、`战斗`（battles rage、has fought）、`空袭`（backed by airstrikes）、`武装`（KIA、EAOs、PDF）、`停火`（maintained decades-long ceasefires；TNLA 被中方迫停火）——均在 21 词表内
- **按“只圈直接事件”未圈的候选**：
  - `政变`：`Since the 2021 coup`、`coup leader Min Aung Hlaing`——时间/身份背景 → 未圈
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 和平邀约 / 拒谈 | rejected the invitation、rebuff | 建议评估（与 `和谈` 相近但方向相反） |
  | 军事攻势 | ramp up offensives | 建议评估（本批高频） |
  | 投降要求 | told … to surrender | 建议评估 |
  | 政党/政治组织 | KIO（political arm） | 已按机构收录 |
  | 革命纪念日 | 65th anniversary of the Kachin Revolution | 建议评估 |
  | 停火协议（长期） | decades-long ceasefires | 已按 `停火` 计入 |

- 边界判断说明：
  - `民族团结与和平谈判委员会（NSPNC）`：本篇原文给出缩写，**已同步记录 22 改为 `（NSPNC）`**，两篇写法统一（原记录 22 写的是英文全称）
  - `克钦独立组织（KIO）` 为 KIA 的政治翼，与 `克钦独立军（KIA）` 分列两条；`联邦民主联盟成立指导委员会（SCEF）`、`民族团结政府（NUG）`、`人民防卫军（PDF）`、`德昂民族解放军（TNLA）` 按“中文全称（英文缩写）”收录
  - `迪姜（Tigyaing）`、`八莫（Bhamo）`、`伊洛瓦底江（Irrawaddy River）` 与记录 16、24 写法一致；`掸邦北部`、`曼德勒`、`中国` 为通行译名
  - `Mai Ja Yang`（迈扎央）仅见图片说明，未收
  - 人名：`衮茂（Gun Maw）`（KIA 领导人，副将军衔已去除）、`瑙布（Naw Bu）`、`雅比（Yar Pyae）`、`敏昂莱（Min Aung Hlaing）`；均与前面记录写法一致
  - `停火` 属“既有停火状态”的事实陈述，按 2026-12-10 的 `难民` 口径（事实层面可圈）计入；**如需从严只圈“新发生的停火”，请示下**
  - **汉字待核**：`衮茂`、`联邦民主联盟成立指导委员会`、`克钦独立组织`

---

### 记录 26 — Over 3,000 Garment Jobs Lost as H&M Supplier Teng Hui Exits Yangon（The Irrawaddy）

- 语种：**英文**（The Irrawaddy），`text` 保留英文原文，实体字段译成中文；成稿 15 段 = 标题 + 正文 14 段
- 版面说明：`By Phoe Tar September 4, 2026` 署名行、图片说明（"Factory workers walk though Yangon’s Hlaing Tharyar Industrial Zone in 2020. /Myo Min Soe/ The Irrawaddy"）、`RelatedPosts`、Tags、Similar Picks、页脚导航**均未写入 `text`**；正文 `wo has spent`（原文漏字 has been）等**原文笔误一律照录，未擅改**
- 时间处理（2 处）：`at the end of this month` → `(2026-09)`；`on Wednesday` → `(2026-09-02)`（按发布日 2026-09-04 为周五倒推，最近周三为 09-02）。`in 2023`、`since the 2021 coup` 已含年份；`13 years`、`the last 10 years`、`30 days’ notice` 为时长，未加括注
- 已圈事件词：`投资`（Chinese-owned 制衣厂关厂退出、外资撤离与品牌撤出供应链）、`制裁`（ILO has sanctioned the regime，明确制裁行为）——均在 21 词表内
- **未圈的候选，请你确认**：
  - `贸易`：`a decline in orders from its main buyer, H&M`、`supply chains`——属需求与供应链表述，无明确贸易行为用语 → 未圈
  - `政变`：`since the 2021 coup`、`military-ruled`、`junta rule`——背景 → 未圈
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 工厂关闭 / 裁员 | factory closures、3,000 workers lose jobs | **建议评估“关厂/裁员”** |
  | 品牌撤出供应链 / 抵制 | eliminating Myanmar from its supply chain、boycott | 建议评估 |
  | 劳工权益侵害 | forced military conscription、detention and torture of union members | 建议评估 |
  | 停电 / 电力短缺 | frequent power outages | 建议评估 |
  | 最低工资 / 日薪 | 10,000 kyats a day | 非事件 |

- 边界判断说明：
  - **本篇无具名人物**（只有 a manager、a garment worker、staff），`persons` 为空
  - `腾辉缅甸公司（Teng Hui Myanmar）` 为企业实体，按机构收录（**汉字待核**，`Teng Hui` 暂无通行中文写法，暂按音译“腾辉”）
  - `H&M` 无通行中文译名，按原文收录，不加括注；`国际劳工组织（ILO）` 为通行译名 + 缩写
  - `莱达雅镇区（Hlaing Tharyar Township）` 表外音译；`瑞典` 由 `Swedish fashion brand` 引出，按国家收录
  - `TikTok` 为平台名，属产品而非机构，未立条（如你认为应算机构，请示下）
  - **汉字待核**：`腾辉缅甸公司`、`莱达雅镇区`

---

### 记录 27 — Fighting Surges Along Irrawaddy River as Military Flotilla Approaches Kachin（The Irrawaddy）

- 语种：**英文**（The Irrawaddy），`text` 保留英文原文，实体字段译成中文；成稿 13 段 = 标题 + 正文 12 段
- 版面说明：`By The Irrawaddy August 25, 2026` 署名行、图片说明（"A military supply flotilla bound for Kachin State travels on the Irrawaddy River in August 2026. / Wetlet PDF"）、**文末供稿致谢 `The Irrawaddy’s Lynn Thurein Kyaw contributed reporting.`**、`RelatedPosts`、Tags、Similar Picks、页脚导航**均未写入 `text`**
- 时间处理（6 处）：`on Tuesday`（3 处）→ `(2026-08-25)`；`on Monday`、`On Monday evening` → `(2026-08-24)`；`on August 21` → `(2026-08-21)`。发布日 2026-08-25 本身即周二，故周二为当日。`for days` 为模糊表述，未加括注
- 已圈事件词：`冲突`（Clashes）、`战斗`（intense fighting、fighting for the town）、`空袭`（airstrikes、bombing、Y-12 airplanes to bomb）、`袭击`（blocked and attacked、attacks on the flotilla、suicide drones to attack）、`武装`（KIA、allied resistance groups）——均在 21 词表内
- **未圈的候选，请你确认**：
  - `难民`：`urged residents to evacuate`——为**疏散劝告**，尚无实际大规模逃亡事实，故未圈（按你 2026-12-10 的难民口径，得有逃亡事实才计）→ 若你认为劝告即算，请示下
  - 炮击（shelling）、舰船被击（vessels targeted/burning）均无对应词表词
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 炮击 / 炮火 | shelling、indiscriminately bombing | **建议优先评估“炮击”**（本批第 4 次） |
  | 舰船被击 / 船队被袭 | flotilla、vessels burning、attacks on the flotilla | **建议评估“舰船/船队”** |
  | 无人机袭击 | suicide drones | 建议评估（本批高频） |
  | 疏散 / 撤离令 | urged residents to evacuate | 建议评估 |
  | 空中火力 / 军机轰炸 | Y-12 airplanes to bomb | 已并入 `空袭` |
  | 河运补给 | supply flotilla、rations | 建议评估 |

- 边界判断说明：
  - `杰沙镇区（Katha Township）`、`瑞古镇区（Shwegu Township）`：`瑞古` 与记录 24 写法一致；`杰沙` 为本批首次出现，**汉字待核**
  - `恩加奥（Ngar O）`、`丁保温村（Thinbawin Village）` 表外音译；`皎施县（Kyaukse District）` 为本批首次出现
  - `第33轻步兵师（LID）` 与记录 16 写法一致；`杰沙镇区人民行政组（Katha Township People’s Administration Group）`、`皎施县人民防卫军（Kyaukse District PDF）` 按原文机构全称收录
  - `瑙布（Naw Bu）` 与记录 24、25 同一人（KIA 发言人），写法一致；`Col.` 军衔已去除
  - `Lynn Thurein Kyaw` 为供稿记者，随致谢句一并排除，未立人名
  - **汉字待核**：`杰沙镇区`、`恩加奥`、`丁保温村`、`皎施县`、`杰沙镇区人民行政组`、`皎施县人民防卫军`

---

### 记录 28 — Myanmar Military Pushes Into KIA-Held Northern Shan as Fighting Escalates（The Irrawaddy）

- 语种：**英文**（The Irrawaddy），`text` 保留英文原文，实体字段译成中文；成稿 13 段 = 标题 + 正文 12 段
- 版面说明：`By The Irrawaddy August 13, 2026` 署名行、图片说明（"Troops of the KIA and an allied group fire mortar shells during a clash with Myanmar military forces in Kachin State in 2012. / AFP"）、`RelatedPosts`、Tags、Similar Picks、页脚导航**均未写入 `text`**
- 时间处理（7 处）：`since Tuesday`、`on Tuesday afternoon` → `(2026-08-11)`；`on Thursday`（受访日）→ `(2026-08-13)`；`the following day` → `(2026-08-12)`；`on Wednesday` → `(2026-08-12)`；`since late July` → `(2026-07)`；`as of August 8` → `(2026-08-08)`。按发布日 2026-08-13 为周四倒推，周二即 08-11。`In July 2024`、`in December 2025` 已含年份，未加括注
- 已圈事件词：`冲突`（Clashes）、`战斗`（Fighting has resumed、fighting）、`空袭`（airstrikes、Y-12 airplane to bomb、frequently bombs Mabein）、`袭击`（attack our forces、troops being attacked）、`武装`（KIA、ethnic armies、resistance allies）、`难民`（almost all residents of Nyaung Ni had been forced to flee their homes，大规模逃亡已发生）——均在 21 词表内
- **未圈的候选，请你确认**：
  - `政变`：原文未出现 coup，未圈
  - 炮击（mortar shells 仅见图片说明，正文无）→ 未涉及
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 攻势 / 军事推进 | Pushes Into、ongoing junta offensive | **建议评估**（本批高频） |
  | 直升机 / 军机扫射 | Mi-35 helicopter gunship to attack、Y-12 airplane to bomb | 已并入 `空袭`/`袭击` |
  | 炮击 | （仅图片说明出现 mortar shells） | 建议评估（本批第 4 次） |
  | 占领 / 易手 | fell into the hands of、handed … back | 建议评估“占领/移交” |
  | 洪水 | The town has also been hit by flooding | 建议评估 |
  | 平民伤亡 | killing at least four civilians and injuring eight | 建议评估“平民伤亡” |

- 边界判断说明：
  - **`Shwegu-Nga O Village route`（瑞古—恩加奥村一线）未立条**：属道路/线路类，仍按“道路/口岸逐案待定”挂起；其中两个端点为具体地点，已分别收录 `瑞古（Shwegu）`、`恩加奥村（Nga O Village）`。`恩加奥` 与记录 27 的 `Ngar O` 同一地，本篇原文写作 `Nga O`，括注按本篇原文
  - `孟密镇区（Mongmit Township）`、`马本（Mabein）`、`抹谷（Mogoke）`、`纽尼村（Nyaung Ni Village）` 表外音译，**汉字待核**
  - `曼德勒省北部` 对应 `northern Mandalay Region`；`掸邦北部`、`中国` 为通行译名
  - `兄弟会联盟（Brotherhood Alliance）`、`德昂民族解放军（TNLA）`、`掸邦人权基金会（Shan Human Rights Foundation）` 按机构收录
  - `Kachin State` 仅见图片说明，未收
  - **汉字待核**：`孟密镇区`、`纽尼村`、`抹谷`、`恩加奥村`、`马本`、`兄弟会联盟`、`掸邦人权基金会`

---

### 记录 29 — Myanmar’s Democratic Alliance Pushes to Unify Scattered Resistance（The Irrawaddy）

- 语种：**英文**（The Irrawaddy），`text` 保留英文原文，实体字段译成中文；成稿 25 段 = 标题 + **加粗导语（deck）** + 正文 23 段
- 版面说明：`By Myo Pyae July 28, 2026` 署名行、`RelatedPosts`、Tags、Similar Picks、页脚导航**均未写入 `text`**；本篇无图片说明。首段 `The Steering Council … held coordination meetings with 14 major resistance groups last week.` 为**加粗导语**，按既定口径保留
- 时间处理（9 处）：`last week`（导语、正文各 1 处）→ `(2026-07-20)`——取正文所述该周首场会谈日（7 月 20–23 日）；`in March` → `(2026-03)`；`for mid-July talks` → `(2026-07)`；`On July 20` → `(2026-07-20)`；`The following day` → `(2026-07-21)`；`On July 22` → `(2026-07-22)`；`On July 23` → `(2026-07-23)`；`rebranding in April` → `(2026-04)`。`in 2024`（3 处）、`2008 Constitution` 已含年份；`a week after`、`100-day ultimatum`、`single week` 为时长，未加括注
- 已圈事件词：`选举`（widely denounced elections）、`和谈`（join peace talks、NSPNC has since held talks）、`武装`（armed organizations、resistance forces、rebel group）、`停火`（National Ceasefire Agreement，同记录 25 口径）——均在 21 词表内
- **未圈的候选，请你确认**：
  - `战斗`：`joining the fight against the regime`——为阵营表述，非具体战斗 → 未圈
  - `政变`：全文未出现 coup → 未涉及
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 反政府联盟 / 统一战线 | SCEF push for unity、One Strategy, One Policy | **建议评估“联盟/联合”**（本篇主题） |
  | 政治谈判 / 协调会晤 | coordination meetings、strategic discussions | 与 `和谈` 有重叠，未单列 |
  | 占领 / 攻占 | has captured 14 out of 17 townships、pushing to capture | **建议评估“占领”**（本批多次） |
  | 治理 / 行政机构建设 | extending governance through legal and social institutions | 建议评估 |
  | 宪法废除 / 过渡司法 | abolishing the 2008 Constitution、transitional justice | 建议评估 |
  | 最后通牒 / 投降劝告 | 100-day ultimatum to join peace talks、warning the PDF to surrender | 建议评估 |
  | 改名 / 重塑政权 | After rebranding in April | 建议评估 |

- 边界判断说明：
  - 机构数量多（21 条），均已按“中文全称（英文缩写）”收录；原文以斜杠并列的双名组织（`KIO/KIA`、`KNU/KNLA`、`CNF/CNA`、`KNPP/KA`、`ULA/AA`、`PNLO/PNLA`）**保留斜杠合写**，未拆成两条
  - **`National Ceasefire Agreement`（NCA）与 `ASEAN’s Five-Point Consensus`（5PC）未立条**：属协议/文件类，四类中无对应机构类别；NCA 仅在 `events` 中体现为 `停火`。若你认为协议应算机构，请示下
  - `K3C + NUG` 为 KIO、KNU、KNPP、CNF 与 NUG 的组合称谓，各成员已分别收录，未另立条
  - `实皆`、`马圭`、`曼德勒`、`孟邦` 在原文为 “Sagaing, Magwe, Mandalay, and Mon State parliamentary bodies”，按地点收录（对应议会机构未单独立条）
  - `皎漂（Kyaukphyu）` 与记录 19 的 `皎漂` 写法一致，本篇按 4d 加括注原文；`百力瓦镇区（Paletwa Township）` 与记录 18 写法一致
  - 人名：`奈高萨`、`昆图伦`、`昆奥卡`、`昆魏图`、`吞妙奈`（AA 主席，军衔已去除）、`哥丁觉埃`；其中 `Ko` 为缅语敬称，按“敬称按原文”处理为 `哥丁觉埃（Ko Htin Kyaw Aye）`，**若你认为敬称应单列或不译，请示下**
  - **汉字待核**：`实皆`、`勃固`、`伊洛瓦底省`、`皎漂`、`克伦尼民族进步党`、`勃欧民族解放组织`、`勃欧民族联邦委员会`、`春季革命联盟`、`新孟邦党—反军事独裁派`、`钦兄弟会`、`缅族人民解放军`、`孟邦协商委员会`、`孟邦议会代表委员会`、`詹姆斯敦基金会`、`奈高萨`、`昆图伦`、`昆奥卡`、`昆魏图`、`哥丁觉埃`

---

### 记录 30 — 中缅外长级会谈在北京举行 讨论经济走廊与打击电诈（缅华网）

- 语种：**中文**（缅华网），全篇中文字段，`text` 按原文照录（含原文自带的缅文括注 `（ဦးအောင်ကျော်ဟိုး）`）；成稿 6 段 = 标题 + **文章导读** + 正文 4 段
- 版面说明：页首导航与日期条（`今天是：2026年12月10日`）、`编辑：`/`文章类型：`/`发布于 2026-11-03 18:32:11`/`共2027人阅读` 等元信息、`文章导读` 标签本身、`缅华网 小玉报道` 署名行、`来源： Popular News Journal` 来源行、上一篇/下一篇、评论列表、最新导读、热门文章、页脚**均未写入 `text`**
- **`文章导读` 与正文首段文字重复**：导读首句与正文第 1 段几乎完全相同，按“保留加粗导语”的既定口径**两者都保留**，故 `text` 第 2、3 段内容高度重合。✅ 已确认（2026-12-10）：**导读与重复的正文均保留**，与记录 7 一致
- 时间处理（2 处）：`11月3日` 在导读与正文各出现 1 次，**均补**为 `11月3日（2026-11-03）`（年内日期每次出现都括注）。`第十一届澜沧江—湄公河合作外长会` 无日期；页面 `发布于2026-11-03` 属元信息，未计入正文
- 已圈事件词：`投资`（投资项目安全、能源与自然资源领域合作投资）、`经济走廊`（稳步推进中缅经济走廊 CMEC 重点项目）——均在 21 词表内
- **未圈的候选，请你确认**：
  - `和谈`：`中方支持缅甸的政治和解努力`——为“政治和解”，非和谈进程 → 未圈
  - `贸易`：全文未出现贸易往来表述 → 未涉及
  - `冲突`：`防止妙瓦底地区局势再度复杂化`——属局势表述，无冲突事实 → 未圈
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 网络赌博 / 电信诈骗 | 联合打击网络赌博和网络诈骗活动、打击电诈（标题） | **建议评估“电诈”**（本批第 3 次） |
  | 外长会晤 / 双边会谈 | 中缅外长级会谈 | 建议评估“外交会谈” |
  | 命运共同体 / 战略合作 | 中缅命运共同体、战略合作伙伴关系 | 建议评估 |
  | 能源与自然资源合作 | 能源、自然资源领域合作 | 建议评估 |
  | 政治和解 | 支持缅甸的政治和解努力 | 建议评估 |

- 边界判断说明：
  - 中文稿**不做拉丁字母回填**；`中缅经济走廊（CMEC）` 的括注为原文自带，照录
  - `吴昂觉霍` 原文已给中文译名，实体字段只写中文，未加缅文；`王毅` 按通行译名
  - `中国外交部` 由“外交部长”职衔隐含收录；`缅甸计划、投资与对外经济关系部` 按原文部名全称收录；`澜沧江—湄公河合作` 按合作机制收录；`中国驻缅甸大使馆` 按原文机构收录
  - **`中共中央政治局` 未立条**：为党的机构，且仅在王毅职衔中出现；如你认为应算机构，请示下
  - `缅甸新政府` 为泛指，未立条
  - 记者 `小玉` 属署名，未立人名
  - **汉字待核**（原文即中文，仅记待与官方译名核对者）：`吴昂觉霍`、`妙瓦底`

---

### 记录 31 — 缅孟边境贸易或将恢复 双方近期磋商（缅华网）

- 语种：**中文**（缅华网），四字段全中文，`text` 按原文照录（含原文自带的英文括注 `（Teknaf）`、`（Matarbari）`）；成稿 11 段 = 标题 + 文章导读 + 正文 9 段
- 版面说明：`编辑：`、`文章类型：缅甸新闻`、`发布于2026-10-19 15:40:45`、`共2650人阅读`、`缅华网  小玉报道` 署名行（注意原文此处为两个空格）、`来源 ： NP新闻`、上一篇/下一篇、评论列表、最新导读、热门文章、页脚**均未写入 `text`**
- 文章导读与正文首段逐字相同，按 2026-12-10 裁定**两者都完整保留**
- 时间处理（1 处）：`下周` → `下周（2026-10-26）`（按发布日 2026-10-19 为周一推算，下周为 10 月 26 日至 11 月 1 日，取周一首日）。`近期`（2 处，正文第 3 段、商人口述中）为模糊表述，**未加括注**，仅在此备注
- 已圈事件词：`贸易`（边境贸易，全篇主题）、`港口`（提议改用孟加拉国 `马塔巴里（Matarbari）港` 开展贸易）——均在 21 词表内
- **未圈的候选，请你确认**：
  - `冲突`：`由于安全局势原因，贸易已经中断`——无冲突事实表述 → 未圈
  - `投资`：原文无投资内容 → 未涉及
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 边境贸易站 / 贸易通道管控 | 缅甸众多的边境贸易站、贸易已经中断 | **建议评估“边贸口岸”**（与 `贸易` 部分重叠） |
  | 正常贸易 vs 边境贸易 | 正常贸易、边境贸易 | 建议评估 |
  | 船舶等级 / 航运成本 | 船舶的船级等级需要提升 | 非事件 |
  | 磋商 / 代表团来访 | 孟加拉国代表团和商人计划来访 | 建议评估“磋商/访问” |

- 边界判断说明：
  - **本篇无具名机构、无具名人物**：全文只有“一位贸易商”“上述商人”“相关部门”“缅甸船主”，`organizations` 与 `persons` 均为空
  - `代格纳夫（Teknaf）`、`马塔巴里（Matarbari）` 为孟加拉国地名，原文自带英文括注，照录；`吉大港` 为通行译名，不加括注
  - `马塔巴里（Matarbari）港` 既是地点也是港口概念：地点收 `马塔巴里（Matarbari）`，港口属性在 `events` 中以 `港口` 体现，**未重复立两条地点**
  - 记者 `小玉` 属署名，未立人名
  - **汉字待核**：`代格纳夫`、`马塔巴里`、`吉大港`

---

### 记录 32 — 缅甸国家总统吴敏昂莱前往马来西亚国家进行正式访问（缅华网）

- 语种：**中文**（缅华网），四字段全中文，`text` 按原文照录；成稿 7 段 = 标题 + 文章导读 + 正文 5 段
- 版面说明：`编辑：`、`文章类型：缅甸新闻`、`发布于2026-10-10 22:38:59`、`共3947人阅读`、`缅华网    伊江树报道` 署名行（原文此处为四个空格）、上一篇/下一篇、评论列表、最新导读、热门文章、页脚、`0 0` 分享计数**均未写入 `text`**
- 文章导读与正文首段逐字相同，按 2026-12-10 裁定**两者都完整保留**
- 时间处理（5 处）：`10月7日`（导读、正文各 1 次）→ `（2026-10-07）`；`10月8日`（报纸出版日、返抵日各 1 次）→ `（2026-10-08）`；`今年4月份` → `（2026-04）`。`今年` 单独出现（如“今年缅甸第三届议会”）未括注
- **`events` 为空（本篇第 6 条空事件记录）**：本篇报道主体是**国事访问**，21 词表中无对应项 → 不勉强套用
- **按“只圈直接事件”未圈的候选**：
  - `选举`：`今年缅甸第三届议会正式启动后他才在议会上被选举成为国家的正式总统`——用于解释其身份变化，属背景 → 未圈；如你认为该圈，请示下
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 国事访问 / 正式访问 | 前往马来西亚国家进行正式的访问(Offical Visit) | **建议评估“外交访问”**（本篇主题，本批第 2 次） |
  | 出国访问次数统计 | 第九次出国访问、9 个国家 | 非事件 |
  | 就任总统 | 今年4月份就任总统 | 建议评估 |
  | 议会启动 | 缅甸第三届议会正式启动 | 建议评估 |

- 边界判断说明：
  - 中文稿不回填拉丁原名：`吴敏昂莱`（原文括号内 `U Min Aung Hlaing` 不进入实体，但**敬称“吴”按原文保留**）、`安瓦尔`（原文未给英文）
  - `东盟（ASEAN）` 按“机构中文名（缩写）”写；`缅甸之光报` 按媒体机构收录（原文作《缅甸之光》报）
  - `中南半岛` 为地理区域，按地点收录；`缅甸第三届议会` 为泛指性表述，未立条
  - 原文 `Offical Visit` 为英文拼写错误（正确应为 Official），**照录未改**
  - 记者 `伊江树` 属署名，未立人名
  - **汉字待核**：`安瓦尔`、`中南半岛`、`缅甸之光报`

---

### 记录 33 — 韩缅签署全面经济合作谅解备忘录（缅华网）

- 语种：**中文**（缅华网），四字段全中文，`text` 按原文照录（含原文自带的英文括注与缅文括注）；成稿 8 段 = 标题 + 文章导读 + 正文 6 段
- 版面说明：`编辑：`、`文章类型：缅甸新闻`、`发布于2026-09-18 23:40:09`、`共2141人阅读`、`缅华网  小玉报道` 署名行、`来源：NP新闻`、上一篇/下一篇、评论列表、最新导读、热门文章、页脚**均未写入 `text`**
- 文章导读与正文首段逐字相同，按 2026-12-10 裁定**两者都完整保留**
- 时间处理（1 处）：`9月15日` → `（2026-09-15）`（按发布日 2026-09-18 推定同一年）
- 已圈事件词：`投资`（缅甸重视外国投资、欢迎国际投资、能源与米糠油投资项目赴缅投资）、`贸易`（两国贸易状况）——均在 21 词表内
- **需你确认**：本篇直接事件是**签署全面经济合作谅解备忘录（MOU）**，属“经济合作”；`投资`、`贸易` 系该合作的具体内容与演讲所述现状，均按“报道对象”圈入。若你认为 MOU 签署本身无对应词表词、应作空事件处理，请示下
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 谅解备忘录 / 协议签署 | 签署全面经济合作谅解备忘录（MOU） | **建议评估“协议签署”** |
  | 经济论坛 / 研讨会 | KMAESS成立纪念经济论坛 | 建议评估 |
  | 智库 / 研究机构 | 非营利正式智库机构 | 非事件 |
  | 演讲 / 贺词 | 分别致贺词、发表演讲 | 建议评估 |
  | 能源合作 / 米糠油生产 | 能源领域合作、米糠油生产业务 | 建议评估 |

- 边界判断说明：
  - 中文稿不回填拉丁原名：`吴妙敏貌`（原文括注 `ဦးမျိုးမြင့်မောင်` 不进入实体，敬称“吴”保留）、`杜温帕帕杜`（原文 `ဒေါ်ဝင်းပပသူ` 不进入实体，敬称“杜”保留）、`林钟德`、`黄东俊`（原文 `Mr. Lim Jong-deck` / `Mr. Hwang Dong Jun` 不进入实体）
  - **`Super Seven Star 集团` 无通行中文译名**，按原文保留拉丁名 + “集团”；`韩缅经济与安全研究协会（KMAESS）` 按“中文名（缩写）”；`韩国国防外交协会` 原文未给缩写，未擅自加；`韩国工业、贸易和资源部（MOTIR）` 按原文缩写
  - `首尔LS Tower（MIR Hall）` 属**建筑/场所，按既定口径保留为地点**，实体写作 `LS大楼（LS Tower）`；`首尔` 已单列
  - `缅甸驻首尔大使馆` 按机构收录；`临时代办/大使` 为职务，不进入人名
  - 记者 `小玉` 属署名，未立人名
  - **汉字待核**：`林钟德`、`吴妙敏貌`、`黄东俊`、`杜温帕帕杜`、`Super Seven Star 集团`、`LS大楼`

---

### 记录 34 — 印缅签署5个快速见效项目谅解备忘录 印度承诺5年内提供最高200万美元援助（缅华网）

- 语种：**中文**（缅华网），四字段全中文，`text` 按原文照录（含原文自带的英文、缅文括注）；成稿 7 段 = 标题 + 文章导读 + 正文 5 段
- 版面说明：`编辑：`、`文章类型：缅甸新闻`、`发布于2026-09-13 22:59:57`、`共1735人阅读`、`缅华网   小玉报道` 署名行（原文为三个空格）、`来源：NP新闻`、上一篇/下一篇、评论列表、最新导读、热门文章、页脚**均未写入 `text`**
- 文章导读与正文首段逐字相同，按 2026-12-10 裁定**两者都完整保留**
- 时间处理（2 处）：`9月11日` 在导读与正文各出现 1 次，**均补**为 `（2026-09-11）`。`未来5年`、`过去3年间` 为时长，未加括注
- **`events` 为空（本篇第 7 条空事件记录）**：本篇主体是**发展援助/项目谅解备忘录签署**（QIP、MoU、援助 200 万美元），21 词表中无对应项 → 不勉强套用
- **按“只圈直接事件”未圈的候选**：
  - `投资`：`国家计划、投资与对外经济关系部` 为**部委名称**内含“投资”，非投资事件；正文亦无投资项目表述 → 未圈（此项与记录 33 的处理不同，见下）
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 发展援助 / 援助资金 | 印度政府援助、提供最高200万美元的援助 | **建议评估“援助”**（本批第 2 次，此前记录 7 的“筹措资金”） |
  | 谅解备忘录 / 协议签署 | 5个快速见效项目（QIP）谅解备忘录签署仪式 | **建议评估“协议签署”**（本批第 2 次） |
  | 快速见效项目（QIP） | 5个快速见效项目 | 建议评估 |
  | 能力建设 / 技能培训 | 能力提升、技能发展 | 建议评估 |
  | 文化遗产保护 | 文化遗产保护、文化遗产修复 | 建议评估 |
  | 减灾 | 减灾 | 建议评估 |

- 边界判断说明：
  - **同一人跨篇两种汉字写法**：本篇作 `吴昂觉浩`，记录 30 作 `吴昂觉霍`（原文缅文同为 `ဦးအောင်ကျော်ဟိုး`）。按“译写按当篇原文、不跨篇统一”的既定原则**各自保留**，差异在此登记，**如需统一请指定基准写法**
  - 中文稿不回填拉丁原名：`阿拜·塔库尔`（原文 `Abhay Thakur`）、`阿米特·什里安什`（原文 `Shri Amit Shreeansh`，`Shri` 为敬称，中文未译出）不进入实体
  - 部委名照原文写：`国家计划、投资与对外经济关系部`、`建设部`、`文化、酒店和旅游部`、`宣传部`、`合作社与农村发展部`；未擅自加“缅甸”前缀
  - `印度驻缅甸大使馆` 按机构收录；`一等秘书（发展合作）` 为职务，不进入人名
  - `那加自治区` 为缅甸自治区级地名，按地点收录；`德林达依省` 按通行译名
  - 记者 `小玉` 属署名，未立人名
  - **汉字待核**：`吴昂觉浩`、`阿拜·塔库尔`、`阿米特·什里安什`、`那加自治区`、`德林达依省`

---

### 记录 35 — 封锁数月后 曼德勒－密支那公路关键路段正式解封（缅华网）

- 语种：**中文**（缅华网），四字段全中文，`text` 按原文照录（原文地名为缅文括注，如 `（မန္တလေး -မြစ်ကြီးနား ）`）；成稿 10 段 = 标题 + 文章导读 + 正文 8 段
- 版面说明：`编辑：`、`文章类型：缅甸新闻`、`发布于2026-09-07 22:57:40`、`共2446人阅读`、`缅华网  小玉报道` 署名行、`来源：十一新闻周刊`、上一篇/下一篇、评论列表、最新导读、热门文章、页脚**均未写入 `text`**
- 文章导读与正文首段逐字相同，按 2026-12-10 裁定**两者都完整保留**
- 时间处理（3 处）：`9月5日`（导读、正文各 1 次）→ `（2026-09-05）`；`今年6月底` → `（2026-06）`。`自2021年政局变动以来`、`2023年后` 已含年份，未加括注
- 已圈事件词：`武装`（`因武装组织封锁`、`武装组织禁止各类车辆通过`、`地方武装组织频繁指定绕行路线`，武装主体为报道对象）——在 21 词表内
- **⚠️ 按“只圈直接事件”未圈——本篇为“事件未发生”的否认表述**：
  - `冲突`：`军方与司机之间并无直接冲突`、`绕行土路的过程并无实际冲突发生`——均为**否认存在冲突**
  - `交火`：`皎丹附近的绕行土路并未发生交火`——**否认**
  - `战斗`：`完全没有战斗迹象`——**否认**
  - 上述三处字面出现词表词，但语义是“没有发生”，故**一律不圈**。**若你的口径是“字面出现即圈”，请示下，我改**
- **未圈的候选，请你确认**：
  - `铁路`：`自2021年政局变动以来，铁路全线停运`——2021 年以来的背景状态 → 未圈
  - `政变`：`2021年政局变动` 为政变委婉表述，属时间背景 → 未圈
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 道路封锁 / 解封 | 封锁数月、正式解封、禁止各类车辆通过 | **建议评估“封路/解封”**（本篇主题） |
  | 交通改道 / 绕行 | 被迫改道乡村土路、指定绕行路线 | 建议评估 |
  | 过路费 | 或为收取过路费制造借口 | 建议评估 |
  | 票价上涨 / 物价上涨 | 票价有所回落、物资短缺与物价持续上涨 | 建议评估 |
  | 公路路面损毁 | 路面损毁严重 | 建议评估 |

- 边界判断说明：
  - **`曼德勒－密支那公路` 按地点收录**——与本批**待裁决的“道路是否算地点”同一对象**（记录 16 首见）。本篇整篇报道即围绕该公路解封，若最终裁定“道路不算地点”，本篇 `locations` 需删该条并另作处理，**请一并裁决**
  - 中文稿不回填拉丁原名，**原文缅文括注不进入实体字段**（`葛达`、`茵多镇区`、`毛卢镇`、`额奥`、`马德亚`、`德贡迪吉`、`莫宁`、`莫冈`、`实皆`、`瑞波`、`南德`、`皎丹` 均只写汉字），缅文原写法已留在 `text` 中
  - **跨篇译名差异（同一地）**：`葛达（ကသာ）`＝记录 27 的 `杰沙`（Katha）；`马德亚（မတ္တရာ）`＝记录 16 的 `马达雅`（Madaya）；`额奥（ငအိုး）`＝记录 27/28 的 `恩加奥`（Ngar O / Nga O）。按“译写按当篇原文、不跨篇统一”各自保留，如需统一请指定基准
  - 本篇**无具名机构、无具名人物**（运输业者、司机、当地居民均泛称），`organizations`、`persons` 为空
  - 记者 `小玉` 属署名，未立人名
  - **汉字待核**：`葛达`、`茵多镇区`、`毛卢镇`、`额奥`、`马德亚`、`德贡迪吉`、`莫宁`、`莫冈`、`瑞波`、`南德`、`皎丹`

---

### 记录 36 — 缅甸财政部会见俄缅友好协会主席 共商双边经贸与支付合作（缅华网）

- 语种：**中文**（缅华网），四字段全中文，`text` 按原文照录；成稿 4 段 = 标题 + 文章导读 + 正文 2 段
- 版面说明：`编辑：缅华网`、`文章类型：缅甸新闻`、`发布于2026-09-02 21:29:54`、`共1996人阅读`、`缅华网  小玉报道` 署名行、`来源：Popular News Journal`、上一篇/下一篇、评论列表、最新导读、热门文章、页脚**均未写入 `text`**
- 文章导读与正文首段前半句基本相同，按 2026-12-10 裁定**两者都完整保留**（正文首段在导读基础上续写了“双方就……交换了意见”）
- 时间处理（0 处）：`2026年8月31日` 原文已含完整年份，按口径**不加括注、不改写**
- 已圈事件词：`投资`、`贸易`（`双方就缅俄两国在银行业、投资、贸易与支付结算、税务管理及信息通信技术（ICT）等领域的合作事宜交换了意见`）——在 21 词表内
- **需你确认（与记录 33 同一问题）**：两词均出现在“合作领域清单”中，严格按“议题性提及不圈”可判为空事件；本篇按“报道对象即双边经贸合作”圈入。若你裁定议题性不圈，我同时删改记录 33 与本篇
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 金融/银行合作 | 银行业合作 | **建议评估“金融合作”** |
  | 支付结算 / 去美元化结算 | 支付结算 | 建议评估 |
  | 税务管理合作 | 税务管理 | 建议评估 |
  | 信息通信技术合作 | 信息通信技术（ICT） | 建议评估 |
  | 双边会谈 / 会见 | 会见、陪同出席此次会谈 | 建议评估“外交会谈” |

- 边界判断说明：
  - `财政部第26号办公室` 按既定口径“建筑/场所保留”收入 `locations`，与记录 5 的“第20号办公室”同类处理
  - 中文稿不回填拉丁原名；`甘佐`（原文 `ကံဇော်`，**“博士”为学位，已去除**）、`布洛奇尼科夫·阿纳托利·米哈伊洛维奇`（俄式全名，原文未给拉丁转写，未自行补）
  - `缅甸财政部`、`俄罗斯—缅甸友好协会` 按机构收录；`财政部副部长、常任秘书及相关职能部门负责人` 均无姓名，未立人名、未立机构
  - 记者 `小玉` 属署名，未立人名
  - **汉字待核**：`甘佐`、`布洛奇尼科夫·阿纳托利·米哈伊洛维奇`、`俄罗斯—缅甸友好协会`

---

### 记录 37 — 老挝驻缅大使拜会缅甸工商联合会 共推双边经贸合作落地（缅华网）

- 语种：**中文**（缅华网），四字段全中文，`text` 按原文照录；成稿 6 段 = 标题 + 文章导读 + 正文 4 段
- 版面说明：`编辑：`、`文章类型：缅甸新闻`、`发布于2026-08-29 22:47:51`、`共1827人阅读`、`缅华网  小玉报道` 署名行、`来源:  Popular News Journal`、上一篇/下一篇、评论列表、最新导读、热门文章、页脚**均未写入 `text`**
- 文章导读与正文首段逐字相同，按 2026-12-10 裁定**两者都完整保留**
- 时间处理（0 处）：`2026年7月3日`、`2026年8月26日` 原文均含完整年份，**不加括注、不改写**
- 已圈事件词：`贸易`、`投资`（`双边贸易与投资现状`、`贸易与投资领域的务实合作`）——在 21 词表内，与记录 33、36 同一判法（报道对象即双边经贸合作）
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 高层会晤 / 正式友好访问 | 缅甸高级代表团对老挝进行正式友好访问、老缅高层会晤 | **建议评估“外交访问/会晤”**（本批第 3 次） |
  | 工商会合作 / 会晤机制 | 两国工商会间的定期会晤机制 | 建议评估 |
  | 青年交流计划 | 青年交流计划 | 建议评估 |
  | 文化活动 / 泼水节 | 包括泼水节在内的文化活动 | 建议评估 |

- 边界判断说明：
  - 国名按口径用通名：`老挝`（原文“老挝人民民主共和国”），未写全称
  - `缅甸工商联合会（UMFCCI）`、`缅甸老挝友好协会（MLFA）`、`老挝驻缅甸大使馆` 按机构收录；**`两国驻外使馆` 为泛称未另立条**（已由 `老挝驻缅甸大使馆` 体现）；**`缅甸工商联总部` 与 `缅甸工商联合会` 判为同一主体，未重复立条**
  - **本篇无具名人物**：只有“老挝驻缅甸大使”“工商联主席及其团队”，`persons` 为空
  - 记者 `小玉` 属署名，未立人名
  - **汉字待核**：`缅甸老挝友好协会`、`缅甸工商联合会`

---

### 记录 38 — 缅越定下10亿美元贸易新目标 着力破除通关与投资壁垒（缅华网）

- 语种：**中文**（缅华网），四字段全中文，`text` 按原文照录（含原文缅文括注）；成稿 8 段 = 标题 + 文章导读 + 正文 6 段
- 版面说明：`编辑：`、`文章类型：缅甸新闻`、`发布于2026-08-27 20:37:56`、`共2599人阅读`、`缅华网  小玉报道` 署名行、`来源：NP新闻`、上一篇/下一篇、评论列表、最新导读、热门文章、页脚**均未写入 `text`**
- 文章导读与正文首段逐字相同，按 2026-12-10 裁定**两者都完整保留**
- 时间处理（2 处）：`8月26日`（导读、正文各 1 次）→ `（2026-08-26）`。`2019年3月`、`2020年`、`2025年`、`2026年上半年`、`2026年6月30日`、`2027年` 均含年份，未加括注
- 已圈事件词：`贸易`（双边贸易额数据、贸易便利化、贸易效率）、`投资`（投资促进、越南在缅投资项目 107 个、投资总额 14 亿美元、提供投资便利）、`经济走廊`（`强化区域经济走廊的互联互通能力`，原文直接出现该词）——均在 21 词表内
- **本篇事件判定较前几篇更实**：与记录 33、36、37 的“议题性提及”不同，本篇有**具体贸易额数据、投资项目数与总金额、通关便利化措施**等实质内容，故 `贸易`、`投资` 应圈无争议
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 通关便利化 / 清关 | 简化进口许可证审批流程、优化海关清关程序、破除通关壁垒 | **建议评估“通关/清关”** |
  | 质量标准认证 | 统一质量标准认证体系 | 建议评估 |
  | 互联互通 / 公路网络升级 | 升级越南—缅甸—老挝三国间的公路交通网络 | 建议评估（`铁路` 不适用，原文为公路） |
  | 联合委员会会议 | 缅越双边合作联合委员会第10次会议 | 建议评估“双边机制会议” |
  | 全面合作伙伴关系 | 2027年建立全面合作伙伴关系10周年 | 建议评估 |

- 边界判断说明：
  - `越南—缅甸—老挝三国间的公路交通网络` 为**多国路网泛称**，未具名单一公路，**未立条**（与记录 35 具名的“曼德勒－密支那公路”不同）；三国国名已分别收录
  - `缅越双边合作联合委员会` 按机制名收录；`缅甸外交部`、`越南外交部` 由“外交部长”职衔隐含收录
  - 中文稿不回填拉丁原名：`吴丁貌瑞`（原文 `ဦးတင်မောင်ဆွေ` 不进入实体，敬称“吴”保留）、`黎怀忠`（越方已有中文名）
  - `党际、政府、议会和民间交往` 中“议会”为泛指，未立条
  - 记者 `小玉` 属署名，未立人名
  - **汉字待核**：`吴丁貌瑞`、`黎怀忠`、`缅越双边合作联合委员会`

---

### 记录 39 — 缅甸投资委员会批准14个新投资项目将可创造3,300个就业岗位（缅华网）

- 语种：**中文**（缅华网），`text` 按原文照录；成稿 7 段 = 标题 + 文章导读 + 正文 5 段
- 版面说明：`编辑：缅华网`、`文章类型：缅甸新闻`、`发布于2026-08-20 22:29:23`、`共2218人阅读`、`缅华网    伊江树报道` 署名行（原文为四个空格）、上一篇/下一篇、评论列表、最新导读、热门文章、页脚、`0 0` 分享计数**均未写入 `text`**
- 文章导读与正文首段内容重复（正文加了“据8月15日出版的《缅甸之光》、《苗瓦底》报报道”前缀），按 2026-12-10 裁定**两者都完整保留**
- 时间处理（3 处）：`8月14日`（导读、正文各 1 次）→ `（2026-08-14）`；`8月15日`（报纸出版日）→ `（2026-08-15）`。`2026年7月底` 已含年份，未加括注
- 已圈事件词：`投资`（批准 14 个新投资项目、投资金额、外资来源国排序、行业投资占比，全篇主体）——在 21 词表内
- **未圈的候选**：
  - `贸易`：全文无贸易内容 → 未涉及
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 投资委员会审批 | 批准了新的14个投资项目 | 已并入 `投资` |
  | 就业岗位创造 | 创造 3,336 个就业工作岗位 | **建议评估“就业”** |
  | 全外资 / 合资 / 本国投资 | 2项全外资投资项目、6项本国企业家投资项目 | 建议评估 |
  | 工业区/厂房建设 | 廉价住房建设出售租赁、太阳能发电厂兴建 | 建议评估 |
  | SKD / CMP 制度 | 采用SKD制度装配货车、采用CMP制度生产塑胶片 | 非事件 |

- 边界判断说明：
  - **人名处理（已定）**：原文只给拉丁写法 `U Mya Tun Oo`，未给汉字 → 按 2026-12-10 裁定写入 `吴妙吞乌（U Mya Tun Oo）`（敬称 U 译为“吴”并保留拉丁原名），与记录 7 的 `巴纳比·琼斯（Barnaby Jones）` 同一口径
  - `第5号会议厅` 按“建筑/场所保留”收入 `locations`（与记录 5 的“第20号办公室”、记录 36 的“财政部第26号办公室”同类）
  - `缅甸之光报`（记录 32 同源写法）、`苗瓦底报` 按媒体机构收录；`缅甸投资委员会` 按机构收录
  - `香港(中国特别行政区)` 按地点收录为 `香港`；`新加坡`、`中国` 为通行译名
  - 原文 `国内企业家们 的3项投资项目` 有多余空格，**照录未改**
  - 记者 `伊江树` 属署名，未立人名
  - **汉字待核**：`吴妙吞乌`、`苗瓦底报`、`第5号会议厅`

---

### 记录 40 — 敏昂莱总统会见勐拉军领导人 呼吁民族团结共同推进持久和平（缅华网）

- 语种：**中文**（缅华网），四字段全中文，`text` 按原文照录（含原文缅文括注）；成稿 8 段 = 标题 + 文章导读 + 正文 6 段
- 版面说明：`编辑：缅华网`、`文章类型：缅甸新闻`、`发布于2026-08-12 23:30:51`、`共2576人阅读`、`缅华网 小玉报道` 署名行、`来源：NP新闻`、上一篇/下一篇、评论列表、最新导读、热门文章、页脚、`0 0` 分享计数**均未写入 `text`**
- 文章导读与正文首段前半相同，按 2026-12-10 裁定**两者都完整保留**
- 时间处理（2 处）：`8月11日`（导读、正文各 1 次）→ `（2026-08-11）`。`《2008年宪法》` 已含年份，未加括注；`近期` 为模糊表述，未括注
- 已圈事件词：`武装`（`他呼吁各民族武装组织积极投身于……`，武装组织为报道对象）——在 21 词表内
- **未圈的候选，请你确认**：
  - `和谈`：`双方就和平进程、地区发展及民生援助等议题交换了意见`——属**议题性**提及，非谈判/会谈进程本身 → 未圈
  - `停火`：全文未出现停火表述 → 未涉及
  - `投资`：`水电开发及太阳能发电等多元化项目` 为政府投资项目表述，但属规划承诺、未落地 → 未圈
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 和平进程 / 民族和解 | 和平进程、持久和平 | **建议评估“和平进程”** |
  | 民生援助 | 民生援助、医疗队驻点 | 建议评估“援助”（本批第 3 次） |
  | 基础设施建设 | 改善交通网络、校舍建设、医院设施升级 | 建议评估 |
  | 水电 / 太阳能开发 | 水电开发及太阳能发电项目 | 建议评估 |
  | 首脑会见 / 代表团来访 | 会见……代表团一行 | 建议评估“会见/访问” |

- 边界判断说明：
  - **机构名跨篇差异**：本篇作 `民族团结与和平建设协调委员会`（主席 `雅比`），记录 22/25 作 `民族团结与和平谈判委员会（NSPNC）`。原文机构名本身就不同（前者含“建设协调”），按“按原文写、不跨篇统一”**各自保留**，**如需统一请指定基准**
  - `总统府会客厅` 按“建筑/场所保留”收入 `locations`（与记录 5、36、39 同类）
  - 中文稿不回填拉丁原名：所有缅文括注不进入实体字段，`敏昂莱`、`吴腾林`、`吴纽索`、`雅比`、`敏奈`、`觉哥泰`、`吴桑佩`、`吴桑鲁`、`吴基敏`、`吴艾潘` 均只写汉字（敬称“吴”按原文保留）
  - 军衔 `中将` 一律从人名中去掉（`雅比中将`→`雅比`、`敏奈中将`→`敏奈`、`觉哥泰中将`→`觉哥泰`）
  - `民族团结与和平建设协调委员会`、`国防军总司令办公厅`、`掸邦东部民族民主同盟军（NDAA）` 按机构收录；`勐拉地区医院` 为未具名设施，未立条
  - `勐拉`、`掸邦东部` 按地点收录（`勐拉` 与前面记录写法一致）
  - 记者 `小玉` 属署名，未立人名
  - **汉字待核**：`吴腾林`、`吴纽索`、`敏奈`、`觉哥泰`、`吴桑佩`、`吴桑鲁`、`吴基敏`、`吴艾潘`、`总统府会客厅`

---

### 记录 41 — 缅北冲突加剧：KIO主席喊话政治解决（缅华网）

- 语种：**中文**（缅华网），四字段全中文，`text` 按原文照录（含原文缅文括注）；成稿 7 段 = 标题 + 文章导读 + 正文 5 段
- 版面说明：`编辑：缅华网`、`文章类型：缅甸新闻`、`发布于2026-08-10 18:17:48`、`共2497人阅读`、`缅华网 小玉报道` 署名行、`来源：NP新闻`、上一篇/下一篇、评论列表、最新导读、热门文章、页脚、`0 0` 分享计数**均未写入 `text`**
- 文章导读与正文首段逐字相同，按 2026-12-10 裁定**两者都完整保留**
- 时间处理（2 处）：`近日` 在导读与正文各出现 1 次，按 2026-12-10 裁定**均补**为 `近日（2026-08）`（按发表日 2026-08-10 推断年月）。`第51届克钦烈士节` 无年份可定，未括注；本篇正文**无其他绝对日期**
- 已圈事件词：`冲突`（标题“缅北冲突加剧”）、`战斗`（`日益在地面作战中借助人民防卫军（PDF）的力量展开行动`、`地面行动`）、`武装`（`该武装组织`、KIA、PDF 为武装主体）——均在 21 词表内
- **未圈的候选**：
  - `和谈`：`推动政治解决进程`——为政治解决主张，非谈判事件 → 未圈
  - `政变`、`停火`、`难民`：全文未涉及 → 未圈
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 征兵 / 强拉壮丁 | 从客车上强行拉人征兵 | **建议评估“征兵”**（本批第 3 次） |
  | 保护费 / 敲诈 | 收取保护费 | 建议评估 |
  | 政治解决 / 民族和解 | 政治方式解决、政治解决进程 | 建议评估 |
  | 烈士节 / 纪念仪式 | 第51届克钦烈士节纪念仪式 | 建议评估 |
  | 民意认同 / 自我审视 | 若未能获得民众的认同 | 非事件 |

- 边界判断说明：
  - `缅北` 按地点收录（标题用语，指缅甸北部）；`八莫镇` 与前面记录的 `八莫（Bhamo）` 同一地，本篇原文作“八莫镇”，按当篇写法保留；`克钦` 指克钦地区，与 `克钦邦` 并存未合并
  - 中文稿不回填拉丁原名，缅文括注不进入实体；`恩板腊`（KIO/KIA 主席，**“上将”军衔已去除**）
  - `克钦独立组织/克钦独立军（KIO/KIA）` 按“机构中文名（缩写）”收录，斜杠合写与记录 25、29 一致；`人民防卫军（PDF）` 为记录 25、29 已见机构
  - **本篇 `organizations` 仅 2 条**：原文只出现上述两个具名机构，`克钦当地居民`、`当地消息人士` 为泛称未立条
  - 记者 `小玉` 属署名，未立人名
  - **汉字待核**：`恩板腊`、`缅北`、`八莫镇`

---

### 记录 42 — 缅甸总统敏昂莱6日抵泰展开正式访问（缅华网）

- 语种：**中文**（缅华网），四字段全中文，`text` 按原文照录；成稿 7 段 = 标题 + 文章导读 + 正文 5 段
- 版面说明：`编辑：缅华网`、`文章类型：缅甸新闻`、`发布于2026-08-05 20:39:23`、`共2334人阅读`、`缅华网 小玉报道` 署名行、`来源：Popolar news journal`（原文拼写如此）、上一篇/下一篇、评论列表、最新导读、热门文章、页脚、`0 0` 分享计数**均未写入 `text`**
- 文章导读与正文首段逐字相同，按 2026-12-10 裁定**两者都完整保留**
- 时间处理（4 处）：`8月6日至7日` 在导读、正文各出现 1 次，按“同一日期每出现一次都补、区间两端各补”处理为 `8月6日（2026-08-06）至7日（2026-08-07）`。`2026年泰缅经济论坛` 已含年份，未加括注
- 已圈事件词：`贸易`、`投资`（`该论坛旨在促进两国经贸与投资往来`）——在 21 词表内，与记录 33、36、37 同一判法
- **需你确认（与记录 33/36/37 同一问题）**：`贸易`、`投资` 出现在论坛宗旨表述中，严格按“议题性不圈”可判为空事件。你裁定后我与前几篇一并改
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 国事访问 / 正式访问 | 对泰国进行正式访问、首次国事访问 | **建议评估“外交访问”**（本批第 4 次） |
  | 双边会谈 | 两国领导人将举行双边会谈 | 建议评估 |
  | 谅解备忘录签署 | 将签署谅解备忘录（MOU） | 建议评估“协议签署”（本批第 3 次） |
  | 援助物资移交 | 泰国对缅援助物资移交仪式 | 建议评估“援助”（本批第 4 次） |
  | 经济论坛 | 2026年泰缅经济论坛 | 建议评估 |
  | 安全合作 / 公共服务合作 | 安全合作、公共服务 | 建议评估 |

- 边界判断说明：
  - `泰国政府大楼` 按“建筑/场所保留”收入 `locations`（原文仅作“政府大楼”，依语境补“泰国”限定）
  - `泰国公共关系部`、`东盟（ASEAN）` 按机构收录；`泰国总理` 职衔不立条
  - **⚠️ 同一人三种中文写法**：本篇作 `阿努廷·参威拉军`，记录 10 作 `阿努廷·查恩维拉库尔`，记录 17 作 `阿努廷`（简称）。按“译写按当篇原文、不跨篇统一”各自保留，差异在此登记，**如需统一请指定基准**
  - 中文稿不回填拉丁原名；`敏昂莱`（本篇未带“吴”）、`阿努廷·参威拉军` 均只写汉字
  - 原文来源名 `Popolar news journal` 有拼写错误（应为 Popular），**照录未改**（未写入 `text`，仅在此备注）
  - 记者 `小玉` 属署名，未立人名
  - **汉字待核**：`阿努廷·参威拉军`、`泰国公共关系部`、`泰国政府大楼`

---

### 记录 43 — 佤邦联合军在内比都会谈中再次正式提出设邦诉求（缅华网）

- 语种：**中文**（缅华网），四字段全中文，`text` 按原文照录（含原文缅文括注）；成稿 10 段 = 标题 + 文章导读 + 正文 8 段
- 版面说明：`编辑：缅华网`、`文章类型：缅甸新闻`、`发布于2026-08-04 20:59:44`、`共2844人阅读`、`缅华网 小玉报道` 署名行、`来源：BBC新闻（缅甸）`、上一篇/下一篇、评论列表、最新导读、热门文章、页脚、`0 0` 分享计数**均未写入 `text`**
- **标题**：页面 `<title>` 作“佤邦**联军军**在内比都…”，正文标题（h1）作“佤邦**联合军**在内比都…”。按正文标题录入，页签错字在此登记
- 文章导读与正文首段逐字相同，按 2026-12-10 裁定**两者都完整保留**
- 时间处理（4 处）：`8月3日至4日` → `8月3日（2026-08-03）至4日（2026-08-04）`；`今日`（引语内）→ `今日（2026-08-04）`（按发表日）；`今年6月18日` → `（2026-06-18）`。`自2021年以来`、《2008年宪法》已含年份，未加括注
- 已圈事件词：`和谈`（`新一轮和平谈判`、`为期两天的和平会谈`、`和平会谈`，本篇主体）、`武装`（`佤邦联合军`、`佤联军`）——均在 21 词表内
- **未圈的候选**：
  - `冲突`：全文无交火/战斗表述，谈的是政治诉求 → 未圈
  - `政变`：`自2021年以来` 为时间背景 → 未圈
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 设邦诉求 / 邦级行政地位 | 设立邦级行政区域的诉求、与邦同级行政地位 | **建议评估“民族政治诉求”**（本篇主题） |
  | 网络诈骗 / 毒品犯罪 | 加大对毒品犯罪及网络诈骗等非法活动的打击力度 | **建议评估“电诈/毒品”**（`电诈` 已出现 4 次） |
  | 政治对话 / 和平进程 | 政治对话环境、现行和平进程框架 | 建议评估 |
  | 高级别会晤 | 第二次高级别会晤 | 建议评估“会见/会谈” |

- 边界判断说明：
  - **机构名与记录 40 一致、与记录 22/25 不同**：本篇作 `民族团结与和平建设协调委员会（NSPNC）`（主席为 `雅比`），记录 40 亦作此名，而记录 22、25 作 `民族团结与和平谈判委员会（NSPNC）`。**本篇缩写 NSPNC 与“建设协调”中文名同时出现**，说明二者实为同一机构；按“按原文写、不跨篇统一”保留，**如需统一请指定基准**
  - `佤邦联合党/佤邦联合军（UWSP/UWSA）` 斜杠合写按原文；后文单称 `佤邦联合党（UWSP）` 时与合写条为同一主体，未重复立条
  - `佤邦`、`邦桑` 按地点收录；`内比都` 已收录
  - 中文稿不回填拉丁原名：`雅比`（军衔“中将”已去除）、`吴赵国安`（敬称“吴”保留）、`鲍有祥`、`敏昂莱`、`敏奈`（军衔已去除）
  - **`鲍有祥之子` 未具名，未立条**；`佤邦联合军主席` 职衔不立条
  - 记者 `小玉` 属署名，未立人名
  - **汉字待核**：`吴赵国安`、`鲍有祥`、`邦桑`、`佤邦联合党/佤邦联合军`

---

### 记录 44 — ICRC：已与昂山素季举行闭门会晤（缅华网）

- 语种：**中文**（缅华网），四字段全中文，`text` 按原文照录；成稿 7 段 = 标题 + 文章导读 + 正文 5 段
- 版面说明：`编辑：缅华网`、`文章类型：缅甸新闻`、`发布于2026-08-03 18:07:38`、`共11394人阅读`、`缅华网 星辰报道` 署名行、`来源：十一新闻周刊`、上一篇/下一篇、评论列表、最新导读、热门文章、页脚、`0 0` 分享计数**均未写入 `text`**
- 文章导读与正文首段内容重复（导读以省略号 `……` 收尾，正文以句号收尾），按 2026-12-10 裁定**两者都完整保留，各自标点亦照录**
- 时间处理（3 处）：`8月3日`（导读、正文各 1 次）→ `（2026-08-03）`；`今年4月30日` → `（2026-04-30）`
- **`events` 为空（本篇第 8 条空事件记录）**：本篇主体是**国际组织对被剥夺自由人员的监狱探视**，21 词表中无对应项 → 不勉强套用
- **按“只圈直接事件”未圈的候选**：
  - `政变`：全文未提政变 → 未涉及
  - `和谈`：`民族和解` 为呼吁性表述，非谈判事件 → 未圈
  - `选举`、`制裁`、`冲突`：未涉及
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 监狱探视 / 被剥夺自由人员 | 探视被剥夺自由人员的标准程序、监狱探视工作 | **建议评估“在押人员探视”** |
  | 服刑 / 转监 | 由内比都监狱转至指定住所继续服刑 | 建议评估“司法处置” |
  | 判处监禁 / 赦免 | 被判处长期监禁、部分罪名其后获得赦免 | **建议评估“判决/赦免”** |
  | 呼吁释放 | 呼吁释放昂山素季 | 建议评估 |
  | 民族和解 | 推动民族和解 | 建议评估（本批第 2 次） |

- 边界判断说明：
  - `红十字国际委员会（ICRC）` 按“机构中文名（缩写）”收录，与本批记录 6、25 写法一致
  - `东盟（ASEAN）` 由“东盟缅甸问题特使”隐含收录；`菲律宾外交部` 由“菲律宾外长”职衔隐含收录（按前批先例）
  - `内比都` 由“内比都监狱”隐含收录；`内比都监狱` 为未具名单一设施，未另立条
  - 中文稿不回填拉丁原名；`昂山素季` 为通行译名，全文 4 次均指同一人，只立 1 条
  - 记者 `星辰` 属署名，未立人名（本篇署名为“星辰”，非惯常的“小玉”）
  - **汉字待核**：`星辰`（署名）、`菲律宾外交部`

---

### 记录 45 — 泰国呼吁缅甸合作打击藏匿毒品团伙 双方就禁毒协作达成初步共识（缅华网）

- 语种：**中文**（缅华网），四字段全中文，`text` 按原文照录（含原文缅文括注）；成稿 8 段 = 标题 + 文章导读 + 正文 6 段
- 版面说明：`编辑：缅华网`、`文章类型：缅甸新闻`、`发布于2026-07-27 22:50:04`、`共2164人阅读`、`缅华网 小玉报道` 署名行、`来源：BBC新闻（缅甸）`、上一篇/下一篇、评论列表、最新导读、热门文章、页脚、`0 0` 分享计数**均未写入 `text`**
- 文章导读与正文首段前半相同（正文续写“泰方于7月26日……发布官方新闻稿”），按 2026-12-10 裁定**两者都完整保留**
- 时间处理（3 处）：`7月25日`（导读、正文各 1 次）→ `（2026-07-25）`；`7月26日` → `（2026-07-26）`
- **`events` 为空（本篇第 9 条空事件记录）**：本篇主体是**跨境禁毒协作会谈与缉捕请求**，21 词表中无对应项 → 不勉强套用
- **按“只圈直接事件”未圈的候选**：
  - `冲突`、`战斗`：全文无武装冲突表述 → 未涉及
  - `制裁`、`投资`、`贸易`：未涉及
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 毒品犯罪 / 制毒化学品 | 通缉毒品犯罪团伙、毒品走私主犯、化学前体物质 | **建议评估“毒品/走私”**（本批第 5 次） |
  | 跨境缉捕 / 协助逮捕 | 协助逮捕并打击、追缉在缅甸藏匿的……主犯 | **建议评估“执法协作/缉捕”** |
  | 边境封锁 / 阻断非法运输 | 配合阻断通过泰缅边境非法运输制毒化学原料 | 建议评估 |
  | 执法能力建设 / 培训设备援助 | 提供专业培训支持、毒品检测设备 | 建议评估“援助”（本批第 5 次） |
  | 双边会谈 | 举行会谈、会晤 | 建议评估 |

- 边界判断说明：
  - `缅甸内政部` 由“内政部长”职衔隐含收录；`联邦顾问委员会` 为具名机构，按原文收录
  - **`泰国警方` 未立条**：原文为泛指（无“泰国警察总署”等正式名称），仅作为行为主体出现
  - 中文稿不回填拉丁原名，缅文括注不进入实体；`派本·坤差拉`（**“退役上将”军衔已去除**）、`纽温瑞`（中将已去除）、`敏杜`（少将已去除）、`缪敏泰`（警少将已去除）、`吴梭温`（敬称“吴”保留）
  - `泰缅边境` 按地点收录；`缅甸境内工厂` 为泛指未立条
  - **`纽温瑞中将` 与记录 30/34 的部委人名不同人**：本篇为内政部长，非计划财政部人员，注意勿混
  - 记者 `小玉` 属署名，未立人名
  - **汉字待核**：`派本·坤差拉`、`纽温瑞`、`敏杜`、`缪敏泰`、`吴梭温`、`联邦顾问委员会`

---

### 记录 46 — 中缅国防合作与边境稳定 吞昂上将北京之行谈了这些...（金凤凰 / mmgpmedia）

- 语种：**中文**（缅甸金凤凰，mmgpmedia），四字段全中文，`text` 按原文照录；成稿 7 段 = 标题 + 正文 6 段
- **本篇无独立加粗提要（deck）**：页面首段即以 `【缅甸金凤凰讯】` 内嵌署名标签开头，故 `text` 第 2 段即该段全文（**内嵌标签保留，未删除**——它不是独立的署名行，删掉会破坏句子起首）
- 版面说明：站内搜索框、面包屑（`> 首页 > 要闻`）、`分享到:`、返回顶部图标、文中配图（`![](...)` 图片标记）**均未写入 `text`**
- 时间处理（4 处）：`9月15日至17日` → `9月15日（2026-09-15）至17日（2026-09-17）`；`9月16日` → `（2026-09-16）`；`9月17日` → `（2026-09-17）`
- **`events` 为空（本篇第 10 条空事件记录）**：本篇主体是**国防合作访问与安全论坛**，21 词表中无对应项 → 不勉强套用
- **未圈的候选**：
  - `武装`：`中国人民解放军` 为参会/办会主体，非武装冲突报道对象 → 未圈
  - `冲突`、`战斗`、`和谈`：仅“边境地区的和平与稳定”议题性提及 → 未圈
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 国防合作 / 军事合作 | 国防领域合作事宜 | **建议评估“军事合作”**（本批第 3 次） |
  | 安全论坛 / 多边安全会议 | 第十三届北京香山论坛 | **建议评估“安全论坛”**（本篇主题） |
  | 仪仗队欢迎仪式 | 举行仪仗队欢迎仪式 | 建议评估 |
  | 军事技术企业考察 | 参观考察军事技术相关企业 | 建议评估 |
  | 边境和平稳定 | 两国边境地区的和平与稳定问题 | 建议评估 |
  | 双边非正式会晤 | 双边非正式会晤 | 建议评估 |

- 边界判断说明：
  - `北京香山论坛` 按**机构**收录（常年举办的制度化论坛平台）；如你认为论坛应归入 `events` 或另立类型，请示下
  - `北京国际会议中心`、`北京市军事博物馆` 按“建筑/场所保留”收入 `locations`
  - 军衔去职：`董军`（海军上将已去除）、`吞昂`（上将已去除）；`联邦部长` 为职衔不进入人名
  - `缅甸驻华大使馆` 按机构收录，`大使馆和武官处` 中“武官处”为内设部门未另立条
  - `北京` 与 `中国`、`缅甸` 均已单列；`100多个国家` 为泛指未展开
  - **本篇为本批首篇金凤凰（mmgpmedia）来源**，中英混排与印地无关；标题末尾 `...`（三个半角点）**照录未改**
  - **汉字待核**：`吞昂`、`董军`、`北京市军事博物馆`

---

### 记录 47 — 巩发党第四次全国代表大会落幕 吴钦益再次当选党主席（金凤凰 / mmgpmedia）

- 语种：**中文**（缅甸金凤凰，mmgpmedia），四字段全中文，`text` 按原文照录；成稿 6 段 = 标题 + 正文 5 段
- **本篇无独立加粗提要（deck）**：首段以 `【缅甸金凤凰讯】` 内嵌标签开头，该标签**保留**
- 版面说明：站内搜索框、面包屑（`> 首页 > 要闻`）、两张配图（`![](...)` 图片标记）、`分享到:`、返回顶部图标**均未写入 `text`**
- 时间处理（4 处）：`9月19日至20日` → `9月19日（2026-09-19）至20日（2026-09-20）`；`9月18日` → `（2026-09-18）`；`9月20日`（致辞日）→ `（2026-09-20）`。`2026年第七次中央委员会会议`、`2026年10月1日至12月31日` 已含年份，未加括注
- **`近期` 未括注**：`第四次全国代表大会近期完成党的领导层选举与确认工作`——按 2026-12-10 裁定“`近期` 等模糊时间词不括注、仅备注”处理
- 已圈事件词：`选举`（党代表大会领导层选举、46 名中央执委再次当选、副主席与书记选举）——在 21 词表内，为本篇主体
- **未圈的候选**：
  - `政变`、`冲突`、`抗议`、`制裁`：全文未涉及 → 未圈
  - `贸易`、`投资`：文中无 → 未涉及
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 党代会 / 全国代表大会 | 第四次全国代表大会 | 建议评估“政党会议” |
  | 中央委员会会议 | 2026年第七次中央委员会会议 | 建议评估 |
  | 五年计划 / 90天过渡计划 | 继续实施五年计划、为期90天的过渡计划 | 建议评估“政策规划” |
  | KPI 考核 / 评分制度 | 通过KPI……采用评分制度 | 非事件 |
  | 组织建设 | 就组织建设工作……进行讨论 | 建议评估 |

- 边界判断说明：
  - **机构缩写为中文简称**：`缅甸联邦巩固与发展党（巩发党）`——原文以“巩发党”作简称，非拉丁缩写，按原文保留；后文多次单称“巩发党”，与全称条为同一主体，未重复立条
  - `党中央执行委员会`、`中央委员会` 为该党内设机构，按原文为泛称式表述，**未单独立条**；如需收录请告知
  - 中文稿不回填拉丁原名；`吴钦益`、`吴妙亨`、`吴登埃`、`吴丁昂奇`、`吴昂梭` 均保留敬称“吴”
  - `缅甸` 由文末“更加发展的缅甸”收录；`内比都` 为会议举办地
  - **人名顺序按首次出现为准**（吴钦益→吴妙亨→吴登埃→吴丁昂奇→吴昂梭）
  - 标题“落幕”与正文“选举与确认工作”对应，未改动原文用词
  - **汉字待核**：`吴钦益`、`吴妙亨`、`吴登埃`、`吴丁昂奇`、`吴昂梭`、`巩发党`

---

### 记录 48 — 左手强军、右手和谈——总统吴敏昂莱百日咨文定调国防与和平（金凤凰 / mmgpmedia）

- 语种：**中文**（缅甸金凤凰，mmgpmedia），四字段全中文，`text` 按原文照录；成稿 7 段 = 标题 + 正文 6 段
- **本篇无独立加粗提要（deck）**：首段以 `【缅甸金凤凰讯】` 内嵌标签开头，该标签**保留**
- 版面说明：站内搜索框、面包屑、两张配图（`![](...)` 图片标记）、`分享到:`、返回顶部图标**均未写入 `text`**
- 时间处理（1 处）：`7月31日` → `（2026-07-31）`。`2024年2月10日`、《宪法》第340条、《2008年宪法》修正案均含年份或非日期，未加括注
- 已圈事件词：`和谈`（`已与13支民族武装组织举行会谈`、`继续与各武装组织保持积极对话与磋商`、`联邦和平会议`）、`武装`（13 支民族武装组织、各武装组织）——均在 21 词表内
- **需你确认**：
  - `停火`：全文出现 `《全国停火协议》（NCA）` 共 3 次，但均为**协议文件名称**引用，未报道停火事件本身 → 本篇**未圈**。若你按“字面出现即圈”，需补圈（此判法与记录 25、29 的“停火状态事实报道”不同，已在备注区分）
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 兵役法 / 征兵 | 《人民兵役法》、人民民兵战略 | **建议评估“征兵/兵役”**（本批第 4 次） |
  | 军队现代化建设 | 建设现代化标准军队、持续为军队提供资源 | 建议评估“军备建设” |
  | 警察部队建设 | 能力培训、高标准警察宿舍 | 建议评估 |
  | 宪法修正案 | 包含43项条款的《2008年宪法》修正案 | **建议评估“修宪”** |
  | 联邦和平会议 | 在联邦和平会议上讨论并签署的《联邦协议》 | 建议评估 |
  | 施政咨文 / 百日成果 | 执政百日国情咨文、百日成果 | 建议评估“施政报告” |

- 边界判断说明：
  - **本篇 `locations` 仅 1 条**（`缅甸`）：全篇为政策宣示，除国名外无具体地名
  - `民族团结与和平建设协调委员会（NSPNC）` 与记录 40、43 写法一致（记录 22、25 作“和平谈判委员会”）；**本篇用词与记录 43 相同，可佐证“建设协调”为原文常用写法**
  - `缅甸警察部队`、`联邦议会` 按机构收录；`区域治安警察`、`执法警察` 为警种分类，未立条
  - 中文稿不回填拉丁原名；`吴敏昂莱` 保留敬称“吴”
  - `《全国停火协议》（NCA）`、`《联邦协议》`、`《人民兵役法》`、《宪法》 均为**法规/协议文件**，未立为组织或地点；`NCA` 为拉丁缩写，按原文括注保留在 `text` 中，不进入实体
  - 标题中的破折号 `——` 照录
  - **汉字待核**：`吴敏昂莱`、`缅甸警察部队`

---

### 记录 49 — 缅印边境战略要道易手！国防军宣布控制卡莱-达武公路沿线两村庄（金凤凰 / mmgpmedia）

- 语种：**中文**（缅甸金凤凰，mmgpmedia），四字段全中文，`text` 按原文照录（原文自带英文括注，如 `卡莱-达武公路（Kale-Tamu Road）`）；成稿 4 段 = 标题 + 正文 3 段
- **本篇无独立加粗提要（deck）**：首段以 `【缅甸金凤凰讯】` 内嵌标签开头，该标签**保留**
- 版面说明：站内搜索框、面包屑、文中配图（`![](...)`）、`分享到:`、返回顶部图标**均未写入 `text`**
- 时间处理（3 处）：`7月27日` → `（2026-07-27）`；`6月7日` → `（2026-06-07）`；`7月26日` → `（2026-07-26）`
- 已圈事件词：`冲突`（`区域清剿行动`、`沿途占领了多座村庄`）、`战斗`（`战斗期间缴获部分武器弹药`）、`武装`（`武装组织方面有伤亡并已撤退`）——均在 21 词表内
- **未圈的候选，请你确认**：
  - `贸易`：`对缅印边境贸易具有重要战略意义的卡莱-达武公路`——**战略意义背景性提及**，非贸易事件 → 未圈
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 占领村庄 / 控制权易手 | 成功占领、成功夺取辛津新村及旧村 | **建议评估“占领”**（本批第 4 次） |
  | 清剿行动 / 军事行动 | 分多路展开区域清剿行动 | **建议评估“军事行动”**（本批第 2 次） |
  | 缴获武器弹药 | 战斗期间缴获部分武器弹药 | 建议评估 |
  | 伤亡 | 武装组织方面有伤亡 | **建议评估“伤亡”** |
  | 道路桥梁修复 | 对受损房屋及道路桥梁的修复援助 | 建议评估“灾后/战后重建” |

- 边界判断说明：
  - **`卡莱-达武公路（Kale-Tamu Road）` 按地点收录**——本批待裁决的“道路是否算地点”第 3 例（记录 16 首见、记录 35 第二例）。该公路为本篇**核心争夺对象**，若最终裁定“道路不算地点”，本篇 `locations` 需删该条并另作处理，**请一并裁决**
  - 村名 `辛津新村（Htin Zin New Village）`、`辛津旧村（Htin Zin Old Village）`、`仰林拜村（Yan Lin Phaing Village）` 及城镇 `达武（Tamu）`、`卡莱（Kale）` 均按“中文译名（原文）”收录（原文自带英文括注）
  - `缅印边境` 按地点收录；`印度` 由“缅印”推得收录
  - **本篇 `persons` 为空**：全篇无具名人物（军方、武装组织均为集体主体）
  - `缅甸国防军` 按机构收录；`武装组织` 为泛称未立条
  - **汉字待核**：`辛津新村`、`辛津旧村`、`仰林拜村`、`达武`、`卡莱`、`卡莱-达武公路`

---

### 记录 50 — 缅甸新政府首位到访国家元首，是他...（金凤凰 / mmgpmedia）

- 语种：**中文**（缅甸金凤凰，mmgpmedia），四字段全中文，`text` 按原文照录；成稿 6 段 = 标题 + 正文 5 段
- **本篇无独立加粗提要（deck）**：首段以 `【缅甸金凤凰讯】` 内嵌标签开头，该标签**保留**
- 版面说明：站内搜索框、面包屑、两张配图（`![](...)`）、`分享到:`、返回顶部图标**均未写入 `text`**
- 时间处理（1 处）：`7月2日` → `（2026-07-02）`。`《2026—2028年联合行动计划》` 已含年份，未加括注
- 已圈事件词：`贸易`、`投资`（`深化双边经贸合作和投资`）——在 21 词表内，与记录 33、36、37、42 同一判法
- **未圈的候选，请你确认**：
  - `选举`：`缅甸举行多党民主大选并当选总统`、`祝贺缅甸成功举行多党民主大选`——均为**对已完成选举的回顾性提及**，属背景 → 未圈
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 国事/工作访问 | 对缅甸进行工作访问、专程到访 | **建议评估“外交访问”**（本批第 5 次） |
  | 高层往来 / 双边会谈 | 第五次举行会谈、高层往来 | 建议评估 |
  | 联合行动计划 | 《2026—2028年联合行动计划》（Joint Action Plan） | 建议评估“合作文件签署” |
  | 人道主义援助 | 人道主义援助等领域合作 | 建议评估“援助”（本批第 6 次） |
  | 工业/农业/制药合作 | 加强工业、农业、制药……合作 | 建议评估 |

- 边界判断说明：
  - **`内比都机场` 未收录**：按既定口径“机场不算地点（民航）”处理（与记录 4、12 一致）
  - `内比都总统府`、`总统府会客厅` 按“建筑/场所保留”均收录（原文分述两处）
  - **⚠️ 同一人跨篇两种汉字写法**：本篇作 `吴秒吞乌`，记录 39 作 `吴妙吞乌`（原文缅文/拉丁同为 Mya Tun Oo / U Mya Tun Oo）。按“译写按当篇原文、不跨篇统一”各自保留，**如需统一请指定基准写法**
  - 领导人姓名按“中文音译（原文）”处理：`亚历山大·卢卡申科` 原文已给中文全名，未加括注（无英文括注）
  - `交通运输部`、`数字发展与通信部`、`外交部` 按原文部委名收录，未加“缅甸”前缀；`缅甸驻白俄罗斯大使馆`、`白俄罗斯驻缅甸大使馆` 由“大使”职衔隐含收录
  - **`印尼` 按地点收录**（原文简称，未展开为“印度尼西亚”）
  - 标题结尾 `...`（三个半角点）**照录未改**
  - **汉字待核**：`吴秒吞乌`、`吴哥哥觉`、`亚历山大·卢卡申科`、`数字发展与通信部`

---

### 记录 51 — MoFA Union Minister receives UNHCR Asia-Pacific director（GNLM / 环球新光报）

- 语种：**英文**（Global New Light of Myanmar），`text` 保留英文原文，四个实体字段一律中文；成稿 4 段 = 标题 + 正文 3 段
- 版面说明：顶部导航与二级菜单、`Subscribe`、站点 Logo、面包屑（`Home » …`）、发布日期行（`December 03, 2026`）、作者行（`Global New Light of Myanmar`）、**图片说明**（`The UNHCR Asia-Pacific Director calls on Union Minister U Tin Maung Swe yesterday.`，紧跟配图，属 caption）、`Share this post`、`Related Posts`、页脚**均未写入 `text`**
- **文末 `— MoFA` 为通讯社/部委署名标签，已剔除**（按既定口径“作者/通讯社署名行（如 — MNA/TTA）”处理，末段止于 `UNHCR.`）
- **本篇无加粗提要（deck）**，标题后直接为正文
- 时间处理（1 处）：`yesterday` → `yesterday (2026-12-02)`（按发表日 2026-12-03 倒推，半角括号）
- **`events` 为空（本篇第 11 条空事件记录）**：本篇主体是**外交会见与人道主义援助合作磋商**，21 词表中无对应项
- **按词表与“实际事实”要求未圈的候选**：
  - `难民`：全文出现 `United Nations High Commissioner for Refugees (UNHCR)`（机构名）与 `humanitarian assistance`，但**无难民大规模流离失所的事实报道**，仅机构职能 → 未圈（与记录 25、29 已圈 `难民` 的事实标准一致）
  - `和谈`、`冲突`、`制裁`、`投资`、`贸易`：未涉及
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 人道主义援助 | humanitarian assistance、provision of humanitarian assistance | **建议评估“援助”**（本批第 7 次） |
  | 谅解备忘录延期 | extension of the existing Memorandum of Understanding (MoUs) | **建议评估“协议签署/延期”**（本批第 4 次） |
  | 国际合作 / 联合国合作 | cooperation with international partners, including the United Nations | 建议评估 |
  | 外交会见 | received … calls on … | 建议评估“外交会谈”（本批第 5 次） |

- 边界判断说明：
  - 英文稿人名按 `中文音译（英文原名）`：`吴丁貌瑞（U Tin Maung Swe）`（**与记录 38 的“吴丁貌瑞”写法一致，跨篇已统一**）、`海京俊（Hai Kyung Jun）`（韩文名，音译待核）
  - `联合国难民署（UNHCR）` 按机构收录；`UNHCR Asia-Pacific Regional Bureau Office`（亚太区域局）为该机构内设单位，**未另立条**，仅在此登记
  - `缅甸外交部` 由 `Union Minister for Foreign Affairs` 与 `Ministry of Foreign Affairs` 收录；`relevant ministries` 为泛称未立条
  - `内比都`（Nay Pyi Taw）为会面地；`缅甸`由 `the Republic of the Union of Myanmar` 收录，按口径用人名通名“缅甸”，不写全称
  - 标题保留英文原样（`MoFA` 未展开）
  - **汉字待核**：`吴丁貌瑞`、`海京俊`、`联合国难民署`

---

### 记录 52 — Myanmar, Eurasian Economic Commission discuss trade（GNLM / 环球新光报）

- 语种：**英文**（Global New Light of Myanmar），`text` 保留英文原文，四个实体字段一律中文；成稿 4 段 = 标题 + 正文 3 段
- 版面说明：顶部导航与二级菜单、`Subscribe`、站点 Logo、面包屑、发布日期行（`November 12, 2026`）、作者行、**图片说明**（`Union Minister U Tun Ohn holds talks with Mr Daniiar Imanaliev, Member of the Board (Minister) …`，属 caption）、`Share this post`、`Related Posts`（4 条）**均未写入 `text`**
- **文末 `— MNA/KZL` 为通讯社署名标签，已剔除**，末段止于 `member states.`
- **本篇无加粗提要（deck）**
- 时间处理（1 处）：`yesterday evening` → `yesterday evening (2026-11-11)`（按发表日 2026-11-12 倒推，半角括号）
- 已圈事件词：`贸易`（discuss trade、promoting Myanmar's exports）、`投资`（attracting investment in the Dawei Special Economic Zone）——均在 21 词表内，与本批记录 33、36、37、42、50 同一判法
- **`Dawei Special Economic Zone`（土瓦经济特区）未收入 `locations`**：按既定口径“项目型名称（经济走廊/经济特区/深水港/水电站）不进 locations”；21 词表中亦无“经济特区”对应词（`经济走廊` 不适用）→ 该实体**在本篇不立条**，特此登记以免误判为遗漏
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 出口促进 | promoting Myanmar's exports of agricultural products | 建议评估“出口/贸易促进”（可并入 `贸易`） |
  | 经济特区 | Dawei Special Economic Zone | **建议评估“经济特区”** |
  | 税收征管数字化 | digital transformation of tax collection | 建议评估 |
  | 数字经济协定 | ASEAN Digital Economy Framework Agreement (DEFA) | 建议评估 |
  | 双边/多边会谈 | met a delegation led by … | 建议评估“外交会谈”（本批第 6 次） |

- 边界判断说明：
  - 英文稿人名按 `中文音译（英文原名）`：`吴吞翁（U Tun Ohn）`——**注意与记录 46 的 `吞昂`（Tun Aung）区分，非同人**；`达尼亚尔·伊曼纳利耶夫（Daniiar Imanaliyev）`（原文图片说明另拼作 `Imanaliev`，正文取 `Imanaliyev`，差异在此登记）
  - `缅甸商务部`（Ministry of Commerce）、`欧亚经济委员会`（Eurasian Economic Commission）、`欧亚经济联盟`（Eurasian Economic Union）、`东盟（ASEAN）` 按机构收录；原文未给拉丁缩写 EEC/EAEU，**未擅自添加**
  - 五国 `俄罗斯`、`白俄罗斯`、`吉尔吉斯斯坦`、`哈萨克斯坦`、`亚美尼亚` 按原文列举顺序收录
  - `Pawsan rice`（博山米）、`pulses`、`sesame`、`CMP products`、`marine products` 为商品类目，未立条
  - **汉字待核**：`吴吞翁`、`达尼亚尔·伊曼纳利耶夫`、`欧亚经济委员会`、`吉尔吉斯斯坦`、`亚美尼亚`

---

### 记录 53 — Myanmar, Indonesia Explore Stronger Economic & Investment Ties（GNLM / 环球新光报）

- 语种：**英文**（Global New Light of Myanmar），`text` 保留英文原文，四个实体字段一律中文；成稿 3 段 = 标题 + 正文 2 段
- 版面说明：顶部导航、`Subscribe`、站点 Logo、面包屑、发布日期行（`November 12, 2026`）、作者行、**图片说明**（`This photo shows Myanmar Ambassador to Thailand U Zaw Zaw Soe and Mr Santo Darmosumarto…`，属 caption）、`Share this post`、`Related Posts`（4 条）**均未写入 `text`**
- **文末 `— ASH/TH` 为通讯社署名标签，已剔除**，末段止于 `Myanmar-led process.`
- **本篇无加粗提要（deck）**
- 时间处理（1 处）：`on 8 November`（缺年份）→ `on 8 November (2026-11-08)`，半角括号
- 已圈事件词：`贸易`（expanding cooperation in trade、expanding trade）、`投资`（investment、expanding … investment）——均在 21 词表内，与本批记录 33、36、37、42、50、52 同一判法
- **未圈的候选，请你确认**：
  - `和谈`：`Myanmar's peace-building and national reconciliation processes`——为印尼对缅和平进程的**支持表态**，非谈判事件 → 未圈
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 东盟五点共识 | ASEAN Five-Point Statement | **建议评估“5PC/东盟共识”**（本批第 2 次，另见记录 29） |
  | 民族和解 / 和平建设 | peace-building and national reconciliation processes | 建议评估（本批第 3 次） |
  | 工作午餐 / 外交会见 | working luncheon、working meeting | 建议评估“外交会谈”（本批第 7 次） |
  | 缅甸主导进程 | Myanmar-owned, Myanmar-led process | 建议评估 |

- 边界判断说明：
  - **餐厅场所按“建筑/场所保留”收录**：`Yamazato餐厅（The Okura Prestige Bangkok）`——原文把餐厅名与所在酒店名连写，实体保留原结构未拆分为两条
  - `缅甸外交部`（`according to the Ministry of Foreign Affairs`）、`印度尼西亚外交部`、`东盟（ASEAN）` 按机构收录
  - 英文稿人名按 `中文音译（英文原名）`：`吴佐佐梭（U Zaw Zaw Soe）`（Ambassador of Myanmar to Thailand，敬称 U 译为“吴”）、`桑托·达尔莫苏马托（Santo Darmosumarto）`、`哈里·普拉博沃（Hari Prabowo）`
  - `ASEAN Five-Point Statement` 为**文件/共识名称**，未立条
  - `泰国`、`曼谷`、`印度尼西亚`、`缅甸` 按地点收录；`Republic of Indonesia` 按国名通名写 `印度尼西亚`
  - 标题中的 `&` 照录未改
  - **汉字待核**：`吴佐佐梭`、`桑托·达尔莫苏马托`、`哈里·普拉博沃`、`Yamazato餐厅`

---

### 记录 54 — MNPIFER Union Minister attends 11th Mekong-Lancang Cooperation Foreign Ministers’ Meeting（GNLM / 环球新光报）

- 语种：**英文**（Global New Light of Myanmar），`text` 保留英文原文，四个实体字段一律中文；成稿 7 段 = 标题 + 正文 6 段
- 版面说明：顶部导航、`Subscribe`、站点 Logo、面包屑、发布日期行（`November 06, 2026`）、作者行、**图片说明**（`Union Minister U Aung Kyaw Hoe joins a group commemorative photo session…`，属 caption）、`Share this post`、`Related Posts`（4 条）**均未写入 `text`**
- **文末 `— MNPIFER` 为部委署名标签，已剔除**，末段止于 `over US$40 million.`
- **本篇无加粗提要（deck）**
- 时间处理（**0 处**）：`4 November 2026`、`2016`、`2023-2027`、`2025` 均已含年份，按口径**不加括注、不改写**
- **`events` 为空（本篇第 12 条空事件记录）**：本篇主体是**多边外长会议与双边会见**，21 词表中无对应项
- **`投资` 未圈**：`National Planning, Investment and Foreign Economic Relations` 为**部委名称**内含“Investment”，非投资事件（同记录 34 判法）
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 区域合作机制 / 次区域合作 | Mekong-Lancang Cooperation、sub-regional cooperation mechanism | **建议评估“区域合作机制”**（本批第 3 次） |
  | 外长会议 / 多边会议 | 11th MLC Foreign Ministers’ Meeting | 建议评估“国际会议”（本批第 2 次） |
  | 专项基金项目 | MLC Special Fund、140 projects、over US$40 million | 建议评估“援助”（本批第 8 次） |
  | 领导人会议筹备 | preparation for the 5th MLC Leaders’ Meeting | 建议评估 |
  | 执法与地区安全合作 | law enforcement and regional security | 建议评估 |
  | 水资源管理 / 环境保护 | water resource management, environmental protection | 建议评估 |

- 边界判断说明：
  - **`吴昂觉霍（U Aung Kyaw Hoe）`**：英文稿给出了拉丁写法，音译取 `吴昂觉霍`，**与记录 30 的写法一致**（记录 34 中文稿作“吴昂觉浩”）。三篇指同一人，**统一基准仍待你定**
  - `黎怀忠（Le Hoai Trung）` 与记录 38 的越南外长写法一致，跨篇已统一
  - `澜沧江-湄公河合作（MLC）` 按合作机制收录为机构；`MLC Special Fund`（澜沧江-湄公河合作专项基金）为机制下设基金，未另立条
  - 五国外交部按“由职衔隐含收录”处理：`中国外交部`、`泰国外交部`、`柬埔寨外交与国际合作部`（原文全称含 International Cooperation）、`老挝外交部`、`越南外交部`；`缅甸国家计划、投资与对外经济关系部` 按原文全称
  - `中国共产党（CPC）` 按原文 `Communist Party of China (CPC)` 收录；`Political Bureau`（政治局）为内设机构未立条
  - 国名按通名：`泰国`（Kingdom of Thailand）、`柬埔寨`、`老挝`（Lao PDR）、`越南`（Socialist Republic of Vietnam）、`中国`
  - **汉字待核**：`吴昂觉霍`、`西哈萨·蓬格胶`（泰方姓名为自拟音译，务必核对）、`巴速坤`、`通沙万·丰威汉`、`澜沧江-湄公河合作`

---

### 记录 55 — Myanmar attends Intl SEZ Conference 2026（GNLM / 环球新光报）

- 语种：**英文**（Global New Light of Myanmar），`text` 保留英文原文，四个实体字段一律中文；成稿 4 段 = 标题 + 正文 3 段
- 版面说明：顶部导航、`Subscribe`、站点 Logo、面包屑、发布日期行（`October 24, 2026`）、作者行、**图片说明**（`Deputy Minister U Win Myint Khine leads the Myanmar delegation at the International Special Economic Zones Conference 2026 in Moscow.`，属 caption）、`Share this post`、`Related Posts`（4 条）**均未写入 `text`**
- **文末 `— MNA/MKKS` 为通讯社署名标签，已剔除**，末段止于 `conference participants.`
- **本篇无加粗提要（deck）**
- 时间处理（1 处）：`on 22 October`（缺年份）→ `on 22 October (2026-10-22)`
- 已圈事件词：`投资`（`presented investment opportunities in Myanmar's special economic zones`）——在 21 词表内
- **`经济特区` 未立为 `locations`**：按既定口径“项目型名称（经济走廊/经济特区/深水港/水电站）不进 locations”，且 21 词表无“经济特区”对应词（`经济走廊` 不适用）；本篇只提“special economic zones”泛称，未点名任何具体特区 → 该实体**不立条**，特此登记
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 经济特区招商推介 | presented investment opportunities in SEZs | 已并入 `投资` |
  | 国际会议 / 会议出席 | International Special Economic Zones Conference 2026、About 900 participants | 建议评估“国际会议”（本批第 3 次） |
  | 外资引进 | investors and private businesspeople from 58 cities | 建议评估“招商引资” |

- 边界判断说明：
  - `国际经济特区会议2026` 按**机构/机制**收录（与记录 46 的 `北京香山论坛` 同一处理方式）；如你认为会议不应归为 org，我按你的口径调整
  - `缅甸商务部` 由 `Deputy Minister for Commerce` 职衔隐含收录；`东盟（ASEAN）` 由 `both ASEAN member countries` 收录
  - 英文稿人名按 `中文音译（英文原名）`：`吴温敏凯（U Win Myint Khine）`
  - `俄罗斯`（Russian Federation）按国名通名收录；`58 cities`、`19 countries` 为泛指未展开
  - `柬埔寨` 按地点收录（原文仅作为参会国提及，未涉其他信息）
  - **汉字待核**：`吴温敏凯`、`国际经济特区会议2026`

---

### 记录 56 — NSPNC meets NSCN-K for national unity and peacebuilding（GNLM / 环球新光报）

- 语种：**英文**（Global New Light of Myanmar），`text` 保留英文原文，四个实体字段一律中文；成稿 8 段 = 标题 + 正文 7 段
- 版面说明：顶部导航、`Subscribe`、站点 Logo、面包屑、发布日期行（`October 23, 2026`）、作者行、**图片说明**（`The National Solidarity and Peacemaking Negotiation Committee (NSPNC) holds peace talks with the National Socialist Council of Nagaland-Khaplang (NSCN-K) (AM) underway.`，属 caption 且原句不完整）、`Share this post`、`Related Posts`（4 条）**均未写入 `text`**
- **文末 `— MNA/TH` 为通讯社署名标签，已剔除**，末段止于 `the meeting concluded.`
- **本篇无加粗提要（deck）**
- 时间处理（1 处）：`yesterday morning` → `yesterday morning (2026-10-22)`（按发表日 2026-10-23 倒推）。`2008 Constitution` 已含年份，未加括注
- 已圈事件词：`和谈`（peace talks、political dialogue、meeting 全篇主体）、`武装`（`systematic supervision of armed group members on the ground`）——均在 21 词表内
- **未圈的候选，请你确认**：
  - `停火`：`the NSCN-K had previously signed a bilateral ceasefire agreement`——为**既往事实的背景性提及**（该组织此前已签双边停火协议），非本篇报道的停火事件 → 未圈
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 和平谈判 / 政治对话 | peace talks、political dialogue、national unity and peacebuilding | 已并入 `和谈` |
  | 会谈纪要签署 | signed the official meeting record | **建议评估“会谈纪要签署”** |
  | 自治区扩编 / 设镇 | incorporate additional townships into the Naga Self-Administered Zone；upgrading of villages … to towns | 建议评估“行政区划调整”（本批第 2 次） |
  | 基础设施建设合作 | education, healthcare, and transport infrastructure、priority road sections | 建议评估（本批第 3 次） |
  | 教育医疗派学 | attend appropriate universities, colleges, and training institutes | 建议评估 |

- 边界判断说明：
  - **⚠️ 机构名关键佐证**：本篇英文原文为 `National Solidarity and Peacemaking **Negotiation** Committee (NSPNC)`，与记录 22、25 的中文写法“民族团结与和平**谈判**委员会”对应；而记录 40、43 的中文原文作“和平**建设协调**委员会”。**英文名支持“谈判委员会”为基准**，但按“按原文写、不跨篇统一”本篇仍照英文译作 `民族团结与和平谈判委员会（NSPNC）`，**统一基准仍待你拍板**
  - `那加兰社会主义委员会-卡普朗（NSCN-K）` 按原文 `National Socialist Council of Nagaland-Khaplang (NSCN-K)` 音译；原文括注 `(AM)` 为派系标识，实体中未单列，仅在此登记
  - `雅比（Yar Pyae）`、`敏奈（Min Naing）` 与记录 40、43 的中文写法一致（Chinese-name 记录作 `雅比`、`敏奈`，军衔“中将”已去除）；`吴安迈（U Ann Mai）` 敬称 U 译为“吴”
  - `格兰德阿玛拉酒店（Grand Amara Hotel）` 按“建筑/场所保留”收入 `locations`
  - `那加自治区`（Naga Self-Administered Zone）与记录 34 写法一致；`缅甸` 为隐含国名收录
  - `联邦议会`（Hluttaw）、`缅甸国防部`（Union Minister for Defence）按机构收录；`government departments`、`relevant ministries` 为泛称未立条
  - **汉字待核**：`那加兰社会主义委员会-卡普朗`、`吴安迈`、`雅比`、`敏奈`、`格兰德阿玛拉酒店`

---

### 记录 57 — Tatmadaw regains control of villages along key transport routes（GNLM / 环球新光报）

- 语种：**英文**（Global New Light of Myanmar），`text` 保留英文原文，四个实体字段一律中文；成稿 8 段 = 标题 + 正文 7 段
- 版面说明：顶部导航、`Subscribe`、站点 Logo、面包屑、发布日期行（`October 21, 2026`）、作者行、**图片说明**（`A documentary photo of the restoration of Meza Village.`，属 caption）、`Share this post`、`Related Posts`（4 条）**均未写入 `text`**
- **文末 `— 100/ST` 为发文单位/通讯社代号，已剔除**，末段止于 `with increased momentum.`
- **本篇无加粗提要（deck）**
- 时间处理（7 处）：`5 October`、`9 October`、`12 October`、`13 October`、`14 October`、`16 October`、`18 October` 均缺年份 → 逐处补 `(2026-10-05)`…`(2026-10-18)`；`6 May 2026` 已含年份，未加括注
- 已圈事件词：`冲突`（32 major and minor armed clashes 所对应的武装对抗）、`战斗`（`fought tenaciously`、`phased area security operations`、`32 major and minor armed clashes`）、`武装`（coalition armed insurgents、armed clashes 为报道对象）——均在 21 词表内
- **未圈的候选，请你确认**：
  - `贸易`：`enabled the swift and smooth movement of goods and trade within the region`——为**恢复通道后的结果性表述**，非贸易事件本身 → 未圈
- **路线名称未单独立条（重要口径）**：原文三处路线
  1. `Mandalay-Madaya-Thabeikkyin-Tagaung-Htigyaing-Katha-Indaw-Mawlu-Nantsiaung-Mohnyin-Mogaung–Myitkyina route`
  2. `Indaw-Wuntho-Kawlin route`
  3. `Indaw-Maugon-Kyauktan route`

  均为**城镇串联式长链**，按“**长链路名拆解为沿线城镇分别收录**、仅短式具名公路（如记录 49 的 `卡莱-达武公路（Kale-Tamu Road）`）才立路线条”处理，故本篇**不设路线实体**，沿线城镇逐一列入 `locations`。若你要求长链路名也立条，我按你的口径补
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 公路封锁 / 通道重开 | blocking vital transport links、fully securing and reopening … route | **建议评估“交通封锁/通道恢复”**（本批第 3 次） |
  | 强行摊派过路费 | extorted transit fees from travellers、extorted money from passing vehicles | 建议评估“勒索/征税” |
  | 强制征兵 | forcibly recruited residents into their ranks | **建议评估“征兵”**（本批第 5 次） |
  | 酷刑 / 任意拘押 | arbitrarily detained and tortured civilians | 建议评估“侵害人权” |
  | 恐怖主义定性 | acts of terrorism、terrorist groups NUG and CRPH | 建议评估（涉定性用语，建议单列） |
  | 战后重建 / 公共服务恢复 | rehabilitation work、restore public healthcare and education services | 建议评估 |

- 边界判断说明：
  - 地点条目较多（32 个）：`曼德勒`、`马达雅`、`德贝金`、`德贡`、`迪姜`、`杰沙`、`茵多`、`毛卢`、`南德`、`莫宁`、`莫冈`、`密支那` 为路线沿线城镇；`温托`、`高林`、`皎丹`、`毛贡` 为另两条路线节点；其余 15 个为**攻占村落**，均按“表外地名 = 音译 + 括注原文”处理
  - **`毛贡`（Indaw-Maugon 路线节点城镇）与 `毛贡村（Maugon）`（10 月 18 日收复村落）为两处不同实体**，汉字同名，特此说明以免误判为重复
  - **⚠️ 跨篇写法差异（同名异地/同地异名）**：
    - `杰沙（Katha）`：记录 35 中文稿作 `葛达`；本篇英文稿音译作 `杰沙`
    - `南德（Nantsiaung）`：记录 35 作 `南德（နန့်သဲ）`
    - `德贡（Tagaung）`：记录 35 作 `德贡迪吉（တကောင်းထီးချိုင့်）`（Tagaung Hti Chaint，另一地）
    - 均按“按当篇原文、不跨篇统一”各自保留
  - **6 May 2026 全线恢复与本批记录 35（9 月 5 日曼德勒－密支那公路解封）非同一事件**：前者为 5 月全线打通，后者为 9 月局部解封，时间与范围均不同，故独立立条
  - `人民防卫军（PDF）`、`民族团结政府（NUG）`、`联邦议会代表委员会（CRPH）` 按原文缩写收录；`缅甸国防军` 由 `Tatmadaw` 收录
  - **本篇 `persons` 为空**：全篇无具名人物（仅以机构/番号指称）
  - **汉字待核**：`德贝金`、`德贡`、`迪姜`、`杰沙`、`毛卢`、`南德`、`莫宁`、`莫冈`、`温托`、`高林`、`皎丹`、`毛贡`，以及 15 个村名音译

---

### 记录 58 — NSPNC, Political Parties Hold Peace Talks（GNLM / 环球新光报）

- 语种：**英文**（Global New Light of Myanmar），`text` 保留英文原文，四个实体字段一律中文；成稿 6 段 = 标题 + 正文 5 段
- 版面说明：顶部导航、`Subscribe`、站点 Logo、面包屑、发布日期行（`October 20, 2026`）、作者行、**图片说明**（`The National Solidarity and Peacemaking Negotiation Committee (NSPNC) and representatives of political parties meet in Nay Pyi Taw.`，属 caption）、`Share this post`、`Related Posts`（4 条）**均未写入 `text`**
- **文末 `— MNA/ST` 为通讯社署名标签，已剔除**，末段止于 `on 20 October (2026-10-20).`
- **本篇无加粗提要（deck）**
- 时间处理（1 处）：`on 20 October`（缺年份）→ `on 20 October (2026-10-20)`。`2008 Constitution` 已含年份，未加括注
- 已圈事件词：`和谈`（peace talks、discussions、dialogue 全篇主体）、`武装`（ethnic armed organizations、armed groups、signatory and non-signatory）——均在 21 词表内
- **未圈的候选，请你确认**：
  - `停火`：`Nationwide Ceasefire Agreement`（NCA）为**协议文件名**，非停火事件 → 未圈（与记录 48 同一问题，仍在待裁决清单内）
  - `选举`、`抗议`：未涉及
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 宪法修正 | 43 agreed points to amend the 2008 Constitution | **建议评估“修宪”**（本批第 3 次） |
  | 民主联邦制 | establishment of a democratic federal union | 建议评估（本批第 2 次） |
  | 国内流离失所者 | internally displaced populations、conflict-affected populations | 建议评估“IDP”（本批第 2 次） |
  | 安置/生计/交通问题 | resettlement, security, livelihoods, and transport challenges | 建议评估 |
  | 中间人角色 / 调解 | parties' intermediary role、external stakeholders capable of mediating talks | 建议评估“调解” |

- 边界判断说明：
  - **⚠️ 与记录 5 的关系**：记录 5（金凤凰，2026-12-04）报道的是 NSPNC 与**政党集群工作组**的**12 月 3 日第二天**会议；本篇为 **10 月 19—20 日**那一轮的首日会议，**时间、轮次均不同，非重复**，故独立立条
  - **⚠️ 人名跨篇差异**：`敏奈（Min Naing）`——记录 5 中文稿作 `敏乃`；记录 40、43、56 及本篇作 `敏奈`，按“按当篇原文、不跨篇统一”各自保留，**统一基准建议取“敏奈”**
  - **⚠️ 政党方代表不同**：本篇为 `昂妙乌（Dr Aung Myat Oo，working group leader）`，记录 5 为 `赛艾保`（政党集群工作组组长）；两轮会议代表不同，**未合并为同一人**
  - `民族团结与和平谈判委员会（NSPNC）`：本篇原文作 `National Solidarity and Peace-making Negotiation Committee`（带连字符），译名与记录 56 一致
  - `克耶邦`（Kayah）、`钦邦`（Chin）、`勃欧地区（Pa-O areas）` 按原文收录；`Pa-O areas` 原文未用行政区名，故照译“勃欧地区”并括注原文
  - `联邦议会（Pyidaungsu Hluttaw）` 按机构收录；`political parties`、`committee members` 为泛称未立条
  - 会议地点原文仅写 `in Nay Pyi Taw`，**未具体到场所**，故只收 `内比都`（记录 5 另给出“第20号办公室国家和解与和平中心”，本篇无此信息）
  - **汉字待核**：`雅比`、`敏奈`、`昂妙乌`、`勃欧地区`

---

### 记录 59 — NCA Talks to Convene Peace Conference, Official Meetings（GNLM / 环球新光报）

- 语种：**英文**（Global New Light of Myanmar），`text` 保留英文原文，四个实体字段一律中文；**成稿 37 段** = 标题 1 + 导读 1 + 正文引言 1 + 讲话正文 34（含 5 处呼语段 `Esteemed national brethren,`）
- **体裁**：总统吴敏昂莱在 NCA 签署 11 周年（2026-10-15）以视频致辞发表的**全文讲话稿**，全文照录未删节、未改写、未合并呼语段
- 版面说明：顶部导航、`Subscribe`、站点 Logo、面包屑、发布日期行（`October 16, 2026`）、作者行、**图片说明**（`President of the Republic of the Union of Myanmar U Min Aung Hlaing.`，属 caption）、`Share this post`、`Related Posts` **均未写入 `text`**
- **文末无通讯社署名标签**（全文以祝愿语结束），未作删除
- **导读（第 2 段）保留**：`A state is not the domain of a single ethnic group, but the common inheritance of all peoples who dwell within it.` 系标题下的**提要/引语式导语**，按“文章导读保留”处理
- 时间处理（**0 处**）：全文 6 处月份表述**均已带年份**——`15 October 2026`、`15 October 2015`、`13 February 2018`、`21 April 2026` 及发布日期，按口径**不加括注、不改写**
- **`Today`／`Today's`（2 处）未加括注，请你确认**：讲话开头 `Today is an auspicious day…`、`Today's NCA 11th anniversary…` 为**致词修辞性表述**，且同一段落内已明写 `falls on 15 October 2026` 与 `On 15 October 2015`，故未补 `(2026-10-15)`。若你要求“凡相对时间词一律补括注”，我改成 `Today (2026-10-15)`
- 已圈事件词：`和谈`（peace talks、dialogue、negotiations、`convene official meetings under the NCA and ultimately hold the Peace Conference`）、`停火`（`bilateral talks will continue to be conducted to consolidate the ceasefire`、NCA 停火协议本体）、`武装`（ethnic armed organizations、`People's Defence Force (PDF) groups`）——均在 21 词表内
- **未圈的候选，请你确认**：
  - `选举`：`the State has made efforts to hold elections in accordance with the people's wishes`——为**施政回顾中一笔带过**，非选举事件报道 → 未圈
  - `政变`、`冲突`：`internal armed conflicts` 为历史性泛指，非具体冲突事件 → 未圈
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 联邦制 / 民主联邦 | build a Union based on democracy and a federal system；Federalism is the division and exercise of … | **建议评估“联邦制”**（本批第 4 次） |
  | 宪法修正 | 43 points proposed for constitutional amendment | 建议评估“修宪”（本批第 4 次） |
  | 和平会议 / 正式会谈 | convene official meetings under the NCA and ultimately hold the Peace Conference | **建议评估“和平会议”**（与 `和谈` 是否分列请定） |
  | 联邦和平协定 | Parts I, II, and III of the Union Accord | 建议评估 |
  | 六项和平原则 | six peace principles | 建议评估 |
  | 公告发布 | Announcement 1/2026 … issued on 21 April 2026 | 建议评估 |
  | 民族和解 / 民族团结 | ethnic unity、national unity | 建议评估（本批第 4 次） |

- 边界判断说明：
  - **机构层级三分**：`民族团结与和平中央委员会`（National Solidarity and Peacemaking Central Committee）、`工作委员会`（Working Committee）、`谈判委员会`（Negotiation Committee）按原文三分为三条，未合并；原文均未给缩写，**未擅自添加 NSPCC 等缩写**
  - **10 家已签 NCA 的民地武按原文缩写逐条收录**：`克伦民族联盟（KNU）`、`民主克伦佛教军（DKBA）`、`克伦民族联盟/克伦民族解放军和平委员会（KNU/KNLA-PC）`、`钦民族阵线（CNF）`、`巴欧民族解放组织（PNLO）`、`全缅学生民主阵线（ABSDF）`、`若开解放党（ALP）`、`掸邦复兴委员会（RCSS）`、`拉祜民主联盟（LDU）`、`新孟邦党（NMSP）`
  - `联合国`、`欧盟` 按签署见证方收录为机构；`中国`、`印度`、`日本`、`泰国` 按国名收录为 `locations`（原文为见证国外交官）
  - `掸邦`（Shan State）、`克钦邦`（Kachin State）在论述民族人口结构处出现，按地点收录；`缅甸` 由 `our country`、`the Union` 隐含收录
  - `联邦议会（Pyidaungsu Hluttaw）`、`缅甸国防军`（Tatmadaw）、`人民防卫军（PDF）` 按机构收录
  - `Nationwide Ceasefire Agreement (NCA)` 为**协议文件名**，未立条（与记录 48、58 同一处理，待裁决中）
  - **汉字待核**：`巴欧民族解放组织`、`若开解放党`、`拉祜民主联盟`、`新孟邦党`、`民族团结与和平中央委员会`

---

### 记录 60 — NSPNC meets SNUC for national unity and peacebuilding（GNLM / 环球新光报）

- 语种：**英文**（Global New Light of Myanmar），`text` 保留英文原文，四个实体字段一律中文；成稿 12 段 = 标题 + 正文 11 段
- 版面说明：顶部导航、`Subscribe`、站点 Logo、面包屑、发布日期行（`October 10, 2026`）、作者行、**图片说明**（`The National Solidarity and Peacemaking Negotiation Committee (NSPNC) and the Shanni (Tai Leng, Tai Lai) National Unity Council (SNUC) meet in Nay Pyi Taw.`，属 caption）、`Share this post`、`Related Posts` **均未写入 `text`**
- **文末 `— MNA/TH` 为通讯社署名标签，已剔除**，末段止于 `a group photograph.`
- **本篇无加粗提要（deck）**
- 时间处理（1 处）：`yesterday morning` → `yesterday morning (2026-10-09)`（按发表日 2026-10-10 倒推）
- 已圈事件词：`和谈`（meeting、peace talks、fourth official round、discussions 全篇主体）、`武装`（`some armed groups pursued commercial interests`、`SNUC/SNA` 武装组织为报道对象）——均在 21 词表内
- **未圈的候选，请你确认**：
  - `停火`：`participation in Nationwide Ceasefire Agreement (NCA) ceremonies`——为**参会出席**表述，非停火事件 → 未圈
  - `贸易`：`socioeconomic development through formal trade and production activities`——为**议题清单中的一项**，非贸易事件 → 未圈（与记录 33、36、37、42、50 的“议题性”判法一致，仍在待裁决内）
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 和平合作承诺书签署 | signed the agreed “Commitment to Cooperate for Peace” | **建议评估“合作文件签署”**（本批第 5 次） |
  | 政治承认 / 民族认定 | official political recognition of the SNUC、designation of ethnicity on national identity cards | 建议评估“政治承认”（本批第 2 次） |
  | 军事协调 | military coordination | 建议评估 |
  | 提交议会程序 | procedures for submitting matters to Parliament | 建议评估 |
  | 基础设施援建 | projects to develop roads, bridges and other infrastructure in the Shanni region | 建议评估（本批第 4 次） |
  | 清除地方恐怖团体 | eliminate local terrorist groups | 建议评估（涉定性用语） |

- 边界判断说明：
  - **与记录 56 同模板但非重复**：记录 56 为 **10 月 22 日 NSPNC 会见 NSCN-K**（那加兰），本篇为 **10 月 9 日 NSPNC 会见 SNUC**（掸尼），对象、日期、地点（格兰德阿玛拉酒店 vs 湖景酒店）均不同 → 独立立条
  - `掸尼民族统一委员会（SNUC）`：原文作 `Shanni (Tai Leng, Tai Lai) National Unity Council`，族名括注 `Tai Leng, Tai Lai` **为族称异写、非缩写**，未写入实体，仅在此登记；`掸尼军（SNA）` 由 `SNUC/SNA` 收录为独立机构
  - **8 位人名按原文 `Sao Say ×` 敬称统一译为“召赛×”**：`召赛昆昂（Sao Say Khun Aung，主席）`、`召赛赛坎（Sao Say Sai Kam，第一副主席）`、`召赛赛图（Sao Say Sai Htoo，秘书）`、`召赛昂吞（Sao Say Aung Tun，中央委员）`、`召赛康森（Sao Say Kawng Seng，中央委员）`、`召赛万法（Sao Say Wam Hfa，联合秘书）`
  - `湖景酒店（Horizon Lake View Hotel）` 按“建筑/场所保留”收入 `locations`；`掸尼地区（Shanni region）` 为原文泛称，照译并括注原文
  - `雅比（Yar Pyae）`、`敏奈（Min Naing）` 与记录 40、43、56、58 写法一致
  - `联邦议会`（Parliament）按机构收录；`Constitution`、`NCA` 为**文件名**，未立条
  - **汉字待核**：`掸尼民族统一委员会`、`掸尼军`、`召赛昆昂`、`召赛赛坎`、`召赛赛图`、`召赛昂吞`、`召赛康森`、`召赛万法`、`掸尼地区`、`湖景酒店`

---

### 记录 61 — Malaysia begins sending home Myanmar refugees despite safety concerns（Nikkei Asia / Reuters）

- 语种：**英文**（Nikkei Asia，路透供稿），`text` 保留英文原文，四个实体字段一律中文；成稿 21 段 = 标题 1 + 提要 1 + 正文 19
- 版面说明：栏目标签 `MYANMAR CRISIS`、发布日期时间戳（`September 29, 2026 14:07 JST`）、**图片说明**（`Myanmar nationals to be repatriated from Malaysia sit inside a bus, at Lumut, Malaysia, on Sept. 29. © Reuters`，属 caption）、`READ NEXT`、`YOU MIGHT ALSO LIKE`、`LATEST ON MYANMAR CRISIS`、`SPONSORED CONTENT`、订阅与页脚全部区块**均未写入 `text`**
- **提要（第 2 段）保留**：`1,500 people to be deported in first phase of return`，按“文章导读保留”处理
- **文首电头 `LUMUT, Malaysia (Reuters) --` 保留**：为路透稿件正文起首的电头（非独立署名行），删去会破坏首句结构；如需剔除请说明
- 时间处理（5 处）：
  - `on Tuesday` ×3（首段、第 6 段、第 18 段）→ 各补 `(2026-09-29)`（已核对 2026-09-29 确为星期二，与图片说明 `Sept. 29` 一致）
  - `Aug. 27` → `Aug. 27 (2026-08-27)`
  - `in July` → `in July (2026-07)`
  - `2021 coup` 已含年份，未加括注
- **`this month`（2 处）、`this year`（1 处）未加括注，请你确认**：属**相对时段而非具体日期**，与“近日”规则不同类；如需一律补括注，我改为 `this month (2026-09)`／`this year (2026)`
- 已圈事件词：`难民`（repatriation/deportation of ~1,500 Myanmar refugees、193,000 refugees hosted、Rohingya refugees 全篇主体）——在 21 词表内
- **未圈的候选，请你确认**：
  - `政变`：`since a 2021 coup triggered a civil war`——为**背景性提及**，按“政变不圈（背景）”处理
  - `冲突`／`战斗`：`civil war`、`the military fighting armed groups across multiple frontlines`——均为**背景铺垫**，非本篇报道的直接冲突事件 → 未圈
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 遣返 / 驱逐出境 | deporting around 1,500 Myanmar nationals、repatriation program | **建议评估“遣返”**（与 `难民` 是否分列请定） |
  | 难民自愿返乡 | strictly voluntary、voluntary return of verified displaced persons | 建议评估 |
  | 强制征兵风险 | forced conscription into the military | 建议评估“征兵”（本批第 6 次） |
  | 仇恨言论 / 假信息 | wave of online hate speech and misinformation | 建议评估 |
  | 移民执法收紧 | tightened immigration enforcement | 建议评估 |
  | 外交访问邀约 | invite … for an official visit | 建议评估“外交访问”（本批第 6 次） |

- 边界判断说明：
  - **`卢穆特海军基地（Lumut naval base）` 收入 `locations`**：按“军事基地算地点”口径（与记录 4、12 的海军基地处理一致）；`卢穆特（Lumut）` 为同段出现的城镇，另立一条
  - `霹雳州（Perak）`、`吉隆坡（Kuala Lumpur）`、`马来西亚`、`缅甸` 按地点收录；`Chin community`（钦族社群）为族群表述，**未立为地点**，仅在此登记
  - 机构：`联合国（UN）`、`联合国难民署（UNHCR）`、`缅甸内政部`（home ministry）、`缅甸外交部`（foreign ministry）、`缅甸驻吉隆坡大使馆`；`human rights groups`、`civil society organizations`、`rights groups` 为泛称未立条
  - 英文稿人名按 `中文音译（英文原名）`：`安瓦尔·易卜拉欣（Anwar Ibrahim）`、`敏昂莱（Min Aung Hlaing）`（与记录 1 写法一致）、`詹姆斯·巴维·唐比（James Bawi Thang Bik）`
  - `Rohingya`（罗兴亚）为族群表述，未立条；`two Myanmar naval vessels`、`a hospital ship` 未具名，未立条
  - **汉字待核**：`卢穆特`、`霹雳州`、`詹姆斯·巴维·唐比`、`安瓦尔·易卜拉欣`

---

### 记录 62 — 缅甸总统敏昂莱今起对我国进行国事访问（人民网 / 人民日报）

- 语种：**中文**（人民网－人民日报），四字段全中文，按原文照录；成稿 4 段 = 标题 + 正文 3 段
- 版面说明：`人民网>>国际` 面包屑、`2026年06月15日05:55 | 来源：人民网－人民日报` 发布行、`收藏`、**图片说明**（`敏昂莱总统`）、`（新华社北京6月14日电）` **电头署名行**、`《 人民日报 》（ 2026年06月15日 03 版）` **出处行**、`(责编：牛镛、岳弘彬)`、客户端下载与页脚版权**均未写入 `text`**
- **本篇为人物简介式通稿**（国事访问公告 + 领导人简历），无加粗提要（deck）
- 时间处理（4 处）：
  - 标题 `今起` → `今起（2026-06-15）`（按发布日 2026-06-15 换算；相对时间词保留原词 + 括注）
  - `6月15日至19日` → `6月15日（2026-06-15）至19日（2026-06-19）`（**日期区间两端各补一括注**）
  - `8月任…` → `8月（2021-08）任…`（承前 `2021年2月`，缺年份故补 **年-月** 括注）
  - `1956年7月3日`、`1977年`、`2010年`、`2011年`、`2021年2月`、`2025年8月`、`2026年4月10日` 均已含年份，未加括注
- **`events` 为空（本篇第 13 条空事件记录）**：本篇为**国事访问公告与领导人履历**，21 词表中无对应项
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 国事访问 | 今起对我国进行国事访问、应国家主席习近平邀请 | **建议评估“外交访问”**（本批第 7 次） |
  | 领导人履历 | 简历段（出生、学历、任职沿革） | 属背景信息，建议不扩表 |

- 边界判断说明：
  - **称谓按当篇原文**：本篇中文稿作 `敏昂莱`（无“吴”敬称），故实体写作 `敏昂莱`，**未补“吴”**；与记录 1 英文稿的 `吴敏昂莱（U Min Aung Hlaing）` 并存（按“敬称按原文”口径各自保留）
  - `缅甸德林达依省土瓦市` 按行政层级拆为 `德林达依省`、`土瓦市` 两条，未合并
  - `缅甸国防军`、`缅甸国防军事学院`（原文简称“国防军事学院”，按语境补全为缅甸所属院校）、`缅甸国家管理委员会` 按机构收录
  - `习近平` 按原文 `国家主席习近平` 收录为人名，未加括注（中文稿无人名拉丁写法）
  - `法学学士学位`、`1子1女` 等履历细节不涉及实体，未圈
  - **汉字待核**：`德林达依省`、`土瓦市`、`缅甸国防军事学院`

---

### 记录 63 — Myanmar, Malaysia Seek Greater Investment and Economic Cooperation at Business Dialogue（GNLM / 环球新光报）

- 语种：**英文**（Global New Light of Myanmar），`text` 保留英文原文，四个实体字段一律中文；**成稿 43 段** = 标题 1 + 提要 1 + 正文 41（其中 2 处为过渡句，非小标题）
- 版面说明：顶部导航、`Subscribe`、站点 Logo、面包屑、发布日期行（`October 08, 2026`）、作者行、**两处图片说明**（`Myanmar President U Min Aung Hlaing speaks on the occasion of …`；正文中段 `This image captures the Myanmar-Malaysia High-Level Business Dialogue 2026 held in Kuala Lumpur, Malaysia, yesterday.`）、`Share this post`、`Related Posts` **均未写入 `text`**
- **文末 `— MNA/ST` 为通讯社署名标签，已剔除**，末段止于 `the businesspeople from both countries.`
- **提要（第 2 段）保留**：`Malaysian investors were urged to explore opportunities across agriculture, manufacturing, infrastructure, technology and other key sectors.`，按“文章导读保留”处理（与正文首段不重复）
- 时间处理（2 处）：`in Kuala Lumpur yesterday` → `yesterday (2026-10-07)`（按发表日 2026-10-08 倒推）；`through August this year` → `through August (2026-08) this year`
- **`last year`（1 处，涉双边贸易额 US$1.662 billion）未加括注，请你确认**：属**年份级相对指代**（非具体日期、非月份名），按“仅带月份/日名或明确的日期词才括注”的口径未处理；如需一律补为 `last year (2025)`，我同步回填记录 61 的 `this month`／`this year`
- 已圈事件词：`投资`（全篇主体：promoting investment、32 projects、invest in SEZs 等）、`贸易`（bilateral trade US$1.662 billion、进出口商品清单、trade-finance）——均在 21 词表内
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 商业对话 / 经贸论坛 | Myanmar-Malaysia High-Level Business Dialogue 2026 | **建议评估“经贸论坛/商务对话”**（本批第 3 次） |
  | 经济特区 | Thilawa, Dawei and Kyaukpyu special economic zones | 建议评估（与记录 52 同一问题） |
  | 合资 / B2B 合作 | joint ventures and business-to-business cooperation | 建议评估 |
  | 供应链 / 增值加工 | farm-to-market supply chain、value-added products | 建议评估 |
  | 中小企业合作 | Cooperation among micro, small and medium enterprises (MSMEs) | 建议评估 |
  | 侨汇 / 跨境支付 | remittance channels、cross-border payment and settlement | 建议评估 |
  | 数字经济 / 数据中心 | digital banking、semiconductor, artificial intelligence and data-centre sectors | 建议评估 |

- 边界判断说明：
  - **三个经济特区未立 `locations`**：`Thilawa / Dawei / Kyaukpyu` 在本篇均以 “special economic zones” 身份出现，按既定口径“项目型名称（经济特区/经济走廊/深水港/水电站）不进 locations”处理，**未立条**（与记录 52 的 `土瓦经济特区` 同一判法）；如你要求“特区所在城镇”按地名收录，我补 `迪洛瓦`、`土瓦`、`皎漂`
  - `德林达依省`（Taninthayi Region）按地点收录（棕榈油种植合作区）
  - `彬乌伦（PyinOoLwin）`：原文 `Yadanapon Cyber City near PyinOoLwin`，**特区/园区名不立条**，仅收所在地 `彬乌伦`
  - `吉隆坡洲际酒店（InterContinental Kuala Lumpur）` 按“建筑/场所保留”收入 `locations`
  - 机构：`缅甸联邦工商联合会（UMFCCI）`（Republic of the Union of Myanmar Federation of Chambers of Commerce and Industry）、`马来西亚全国工商会（NCCIM）`（National Chamber of Commerce and Industry of Malaysia）、`东盟（ASEAN）`；`government departments`、`chambers of commerce` 为泛称未立条
  - 英文稿人名：`吴敏昂莱（U Min Aung Hlaing）`（与记录 1 一致）、`吴埃温（U Aye Win，UMFCCI 主席）`、`诺沙赫林·哈米东（Norsyahrin Hamidon，NCCIM 主席）`
  - **汉字待核**：`德林达依省`、`彬乌伦`、`吉隆坡洲际酒店`、`缅甸联邦工商联合会`、`马来西亚全国工商会`、`吴埃温`、`诺沙赫林·哈米东`

---

### 记录 64 — 敏昂莱当选缅甸总统（人民网 / 新华社）

- 语种：**中文**（人民网转新华社通稿），四字段全中文，按原文照录；成稿 5 段 = 标题 + 正文 4 段
- 版面说明：`人民网>>国际` 面包屑、`2026年04月03日14:53 | 来源：新华社` 发布行、`收藏`、`(责编：赵梦莹、刘叶婷)`、客户端下载与页脚**均未写入 `text`**
- **记者署名已剔除**：首段原为 `新华社内比都4月3日电（记者张东强　黎广滔）缅甸联邦议会…`，按“排除记者署名”口径删去 `（记者张东强　黎广滔）`，**保留电头 `新华社内比都4月3日电`**（电头属正文起首，删去会破坏首句结构，与记录 62 处理一致）
- **本篇无加粗提要（deck）**
- 时间处理（2 处）：
  - `3日` → `3日（2026-04-03）`（按发布日倒推，文中 `4月3日` 电头为印证）
  - `3月31日` → `3月31日（2026-03-31）`
  - **电头内的 `4月3日` 未加括注**：电头属签发日期标记（类比发布行），不参与正文日期括注；如需一并括注请说明
- 已圈事件词：`选举`（`联邦议会总统选举团举行投票选举总统`、副总统选举程序）——在 21 词表内
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 总统选举团投票 | 由联邦议会议员组成的总统选举团对3名总统候选人进行投票选举 | 已并入 `选举` |
  | 议会表决 / 票数 | 584票中获429票 | 属 `选举` 细节，未单列 |
  | 副总统产生程序 | 3月31日 …选举为副总统 | 建议评估“人事任命”，或并入 `选举` |

- 边界判断说明：
  - `缅甸联邦议会`、`人民院`、`民族院` 按机构分列三条（原文反复出现，且分别对应不同议员团）；`军人议员团`、`民选议员团` 为院内组别，未立条
  - `缅甸国防军` 由 `曾担任缅甸国防军总司令` 收录；`总统选举团` 为临时机构，**未立条**
  - 人名 `敏昂莱`、`纽梭`、`南尼尼埃` 按原文照录，**未加敬称“吴”**（中文稿原文无敬称，与记录 62 口径一致）
  - `内比都` 由电头收录；`缅甸` 由 `缅甸联邦议会` 隐含收录
  - **汉字待核**：`纽梭`、`南尼尼埃`、`人民院`、`民族院`

---

### 记录 65 — 缅甸—中国投资和贸易促进会正式成立（人民网 / 国际频道）

- 语种：**中文**（人民网-国际频道），四字段全中文，按原文照录；成稿 4 段 = 标题 + 正文 3 段
- 版面说明：`人民网>>国际` 面包屑、`2026年02月01日15:36 | 来源：人民网-国际频道` 发布行、`收藏`、`(责编：崔译戈、刘慧)`、客户端下载与页脚**均未写入 `text`**
- **记者署名已剔除**：首段原为 `人民网仰光2月1日电 （记者谢佳君）1月31日…`，删去 `（记者谢佳君）`，**保留电头 `人民网仰光2月1日电`**（与记录 62、64 处理一致）
- **整段图片说明已剔除**：原文第 3 段 `1月31日，缅甸—中国投资和贸易促进会在仰光举办成立庆典仪式。图为仪式举行前，现场大屏幕播放缅甸代总统敏昂莱参观天津港的视频。人民网记者 谢佳君摄` 系**图片说明兼摄影署名**（含 `图为…摄`），按“排除图片说明”口径**整段未写入 `text`**；因此 `天津港`、`敏昂莱`（代总统）**本篇不成实体**，特此登记以免误判遗漏
- **本篇无加粗提要（deck）**
- 时间处理（1 处）：`1月31日` → `1月31日（2026-01-31）`；`2025年10月31日`（注册日）已含年份，未加括注；电头 `2月1日` 为签发日期标记，未加括注
- 已圈事件词：`投资`、`贸易`（会名即 `缅甸—中国投资和贸易促进会`，正文 `推动中缅投资经贸升级`、`双方经贸合作`）——均在 21 词表内
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 商会成立 / 揭牌 | 成立庆典仪式、正式注册 | **建议评估“商协会设立”** |
  | 经贸促进机构 | 促进会成为“催化剂”和“稳定器” | 建议评估 |
  | 命运共同体表述 | 共同谱写中缅命运共同体建设新篇章 | 属外交表述，建议不扩表 |

- 边界判断说明：
  - **`缅甸—中国投资和贸易促进会` 用原文的连接号形式**（`—`，非 `-`），与标题一致
  - `缅甸工商联`、`缅甸中华总商会`、`缅甸投资与对外经济关系部` 按机构收录；`中国驻缅甸大使馆` 由 `中国驻缅甸大使马珈` 职衔隐含收录
  - **⚠️ 跨篇同一人**：本篇作 `埃温`（缅甸工商联主席、促进会名誉主席），记录 63 作 `吴埃温（U Aye Win，UMFCCI 主席）`——同一人，按“敬称按当篇原文”各自保留（本篇中文稿无“吴”）
  - `仰光省` 与 `仰光` 分列两条（前者为行政区、后者为城市/仪式举办地）
  - 人名 `马珈`、`梭登`、`丹辛伦`、`林文猛` 按原文照录
  - **汉字待核**：`马珈`、`梭登`、`丹辛伦`、`埃温`、`林文猛`、`缅甸中华总商会`、`缅甸工商联`

---

### 记录 66 — 强震已致缅甸144人死亡　缅甸领导人呼吁国际援助（人民网 / 新华网）

- 语种：**中文**（人民网转新华网通稿），四字段全中文，按原文照录；成稿 4 段 = 标题 + 正文 3 段
- 版面说明：`人民网>>国际` 面包屑、`2025年03月28日23:58 | 来源：新华网` 发布行、`(责编：牛镛、岳弘彬)`、客户端下载与页脚**均未写入 `text`**
- **记者署名已剔除**：首段原为 `新华社仰光3月28日电（记者黎广滔　张东强）缅甸领导人敏昂莱…`，删去 `（记者黎广滔　张东强）`，**保留电头 `新华社仰光3月28日电`**（与记录 62、64、65 处理一致）
- **本篇无加粗提要（deck）**
- 标题中的**全角空格**（`144人死亡　缅甸领导人`）照录未改
- 时间处理（2 处）：`28日`（首段）→ `28日（2025-03-28）`；`当地时间28日中午12时50分许` → `28日（2025-03-28）`；电头 `3月28日` 为签发日期标记，未加括注
- **`当天`（1 处，首段 `缅甸中部当天发生的强烈地震`）未加括注**：为**回指同句已括注的日期**（28日），加注会造成同句重复；如需补为 `当天（2025-03-28）` 请说明
- **`events` 为空（本篇第 14 条空事件记录）——请你重点确认**：本篇主体为 **7.7 级地震灾害与救灾呼吁**，21 词表中**无“地震/自然灾害/救灾”对应词**（`爆炸` 不适用）
- **`organizations` 为空**：全篇仅出现“各国、各组织和民众”等泛称，无具名机构
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 地震 / 自然灾害 | 7.7级地震、震源深度10公里、建筑物损毁 | **强烈建议评估“地震/自然灾害”**（本批首次出现，灾害类新闻高频） |
  | 人员伤亡 | 144人死亡、732人受伤 | 建议评估“伤亡” |
  | 国际援助 / 救灾 | 呼吁各国、各组织和民众提供援助、救援正在进行中 | **建议评估“援助”**（本批第 9 次） |

- 边界判断说明：
  - `缅甸中部` 为方向性泛称（非行政区名、无专名），**未立为 `locations`**；`缅甸`、`仰光`（电头）收录
  - `敏昂莱` 按原文照录（中文稿作“缅甸领导人敏昂莱”，无“总统”头衔、无“吴”敬称），与记录 62、64 口径一致
  - `7.7级地震`、`震源深度10公里`、`12时50分许` 为灾情数据，不涉实体
  - **汉字待核**：无新增待核地名/人名（均为已确认写法）

---

### 记录 67 — MOB bank, Kayin CCI sign MoU（GNLM / 环球新光报）

- 语种：**英文**（Global New Light of Myanmar），`text` 保留英文原文，四个实体字段一律中文；成稿 5 段 = 标题 + 正文 4 段
- 版面说明：顶部导航、`Subscribe`、站点 Logo、面包屑、发布日期行（`October 04, 2026`）、作者行、**图片说明**（`The MoU signing event between Myanmar Oriental Bank Limited (MOB Bank) and the Kayin State Chambers of Commerce and Industry (Kayin CCI) in progress at Zwegabin Hall in Hpa-an.`，属 caption）、`Share this post`、`Related Posts` **均未写入 `text`**
- **文末 `— Saw Myo Min Thein (IPRD)/TH` 为记者署名 + 部门缩写 + 通讯社代号，已整体剔除**，末段止于 `between Kayin CCI and MOB Bank.`
- **本篇无加粗提要（deck）**
- 时间处理（1 处）：`on the morning of 3 October`（缺年份）→ `on the morning of 3 October (2026-10-03)`
- **`events` 为空（本篇第 15 条空事件记录）**：本篇为**银行与商会签署谅解备忘录、金融与中小企业扶持**，21 词表中无对应项
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 谅解备忘录签署 | signed a Memorandum of Understanding (MoU) | **建议评估“协议/备忘录签署”**（本批第 6 次） |
  | 中小企业扶持 | support entrepreneurs and MSMEs with financial assistance | 建议评估“中小企业” |
  | 金融服务 / 银行服务 | banking services、briefing on banking services | 建议评估“金融服务” |
  | 区域发展基金捐赠 | K5 million for regional development funds | 建议评估“捐赠”（本批第 2 次） |

- 边界判断说明：
  - `缅甸东方银行（MOB Bank）`：原文全称 `Myanmar Oriental Bank Limited`，Chinese 通译“缅甸东方银行”，缩写按原文 `MOB Bank` 保留在括注内
  - `克伦邦工商会（Kayin CCI）`、`伊洛瓦底省工商会（ARCCI）`（Ayeyawady Region Chambers of Commerce and Industry）按机构收录；`affiliated business associations` 为泛称未立条
  - `克伦邦计划、经济与财政部` 由 `Kayin State Minister for Planning, Economy and Finance` 职衔隐含收录
  - `帕安`（Hpa-an，克伦邦首府）、`克伦邦`、`伊洛瓦底省`、`缅甸` 按地点收录；`兹韦加宾礼堂（Zwegabin Hall）` 按“建筑/场所保留”收录（Zwegabin 为当地地名/山名，机构场所沿用地名音译）
  - 英文稿人名 `吴尼尼佐（U Nyi Nyi Zaw）`；`the chairmen of Kayin CCI and MOB Bank`、`an official from MOB Bank` 未具名，未立条
  - **汉字待核**：`克伦邦`、`帕安`、`兹韦加宾礼堂`、`缅甸东方银行`、`伊洛瓦底省工商会`、`吴尼尼佐`

---

### 记录 68 — 中缅泰联合开展清剿缅甸妙瓦底地区赌诈园区行动（人民网 / 人民日报）

- 语种：**中文**（人民网－人民日报，转新华社电），四字段全中文，按原文照录；成稿 5 段 = 标题 + 正文 4 段
- 版面说明：`人民网>>国际` 面包屑、`2025年12月26日06:22 | 来源：人民网－人民日报` 发布行、`《 人民日报 》（ 2025年12月26日 03 版）` **出处行**、`(责编：白宇、卫嘉)`、客户端下载与页脚**均未写入 `text`**
- **记者署名已剔除**：首段原为 `据新华社北京12月25日电  （记者熊丰）记者12月25日…`，删去 `（记者熊丰）`，**保留电头 `据新华社北京12月25日电`**（与记录 62、64、65、66 处理一致）
- **本篇无加粗提要（deck）**
- 时间处理（2 处）：
  - `记者12月25日…` → `12月25日（2025-12-25）`
  - **`近日` → `近日（2025-12）`**（按“近日标注年月”的裁决执行）
  - 电头 `12月25日` 为签发日期标记，未加括注
- **`今年年初`、`10月以来`、`今年以来`（各 1 处）未加括注，请你确认**：属**年份级/时段级相对指代**（`今年` = 2025 由发布日可推），按“仅带具体月日或 `近日/昨日` 类词才括注”的口径未处理；如需一律补，我改为 `今年年初（2025年初）`、`10月以来（2025-10起）`、`今年以来（2025年起）`
- **`events` 为空（本篇第 16 条空事件记录）**：本篇为**跨境执法清剿赌诈园区与电诈嫌疑人押解**，21 词表中无对应项
- **`persons` 为空**：`记者熊丰` 已随署名剔除，正文无其他具名个人（仅“公安部有关负责人”）
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 电信网络诈骗 / 赌诈园区 | 电信网络诈骗、赌诈园区、网赌电诈 | **建议评估“电诈/网赌”（本批第 5 次，强烈建议扩表）** |
  | 联合执法清剿 | 联合开展新一轮赌诈园区集中清剿行动 | **建议评估“执法行动”**（本批第 2 次） |
  | 押解 / 遣返嫌犯 | 952名…犯罪嫌疑人被押解回国 | 建议评估“遣返”（本批第 2 次） |
  | 园区拆除 | KK园区494栋…建筑物已被拆除 | 建议评估 |
  | 部级协调机制 | 中缅泰建立联合打击电信网络诈骗犯罪部级协调机制 | 建议评估“合作机制” |

- 边界判断说明：
  - **`KK园区`、`亚太新城` 收入 `locations`**：二者为原文点名的**具名场所**（赌诈园区），按“具名场所算地点”收录；如你认为“园区类项目名不进 locations”，我删去这两条并登记
  - `北京` 由电头收录；`缅甸`、`泰国`、`中国`、`妙瓦底`（缅泰边境城镇，多篇出现）按地点收录
  - `中国公安部` 由 `公安部` 收录（补全国别）；`公安机关` 为泛称未立条；**`新华社` 未立条**（仅出现在电头中）
  - `中缅泰三方`、`缅方` 为指代表述，未立条
  - 数据 `952名`、`7600余名`、`494栋` 为执法战果，不涉实体
  - **汉字待核**：`妙瓦底`、`KK园区`、`亚太新城`

---

### 记录 69 — Russia Delivers Sunflower Oil Aid to Myanmar via WFP（GNLM / 环球新光报）

- 语种：**英文**（Global New Light of Myanmar），`text` 保留英文原文，四个实体字段一律中文；成稿 5 段 = 标题 + 正文 4 段
- 版面说明：顶部导航、`Subscribe`、站点 Logo、面包屑、发布日期行（`October 02, 2026`）、作者行、`Share this post`、`Related Posts` **均未写入 `text`**；**本篇无配图说明（caption）**
- **文末 `— ASH/TH` 为通讯社署名标签，已剔除**，末段止于 `according to reports.`
- **本篇无加粗提要（deck）**
- 时间处理（1 处）：`in January of this year` → `in January of this year (2026-01)`（月份名 + 相对年份，按“带月份名即括注”口径补 **年-月**）
- **`events` 为空（本篇第 17 条空事件记录）**：本篇为**粮食援助交付与分发安排**，21 词表中无对应项
- **`persons` 为空**：全篇无具名个人（仅 `Embassy officials`、`local authorities` 等指称）
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 人道主义援助 | humanitarian aid、support and assist | **建议评估“援助”**（本批第 10 次，强烈建议扩表） |
  | 援助物资交付 | handed over more than 530 metric tonnes of sunflower oil | 建议评估“物资交付” |
  | 仓储与分发 | inspected WFP warehouses、plan routes and schedules for systematic distribution | 建议评估“物流分发” |

- 边界判断说明：
  - `俄罗斯驻缅甸大使馆`（Russian Embassy in Myanmar）由 `According to the Russian Embassy` 收录；`local authorities`、`relevant UN agencies` 为泛称未立条
  - `联合国世界粮食计划署（WFP）` 按原文全称 + 缩写收录（与记录 61 的 `联合国难民署（UNHCR）` 同一处理方式）
  - `仰光`（WFP 仓库所在地）、`缅甸`、`俄罗斯` 按地点收录
  - 数据 `530 metric tonnes`、`250 metric tonnes` 为援助量，不涉实体
  - **汉字待核**：`联合国世界粮食计划署`、`俄罗斯驻缅甸大使馆`

---

### 记录 70 — APTERR Tier 3 Rice handed over to AR（GNLM / 环球新光报）

- 语种：**英文**（Global New Light of Myanmar），`text` 保留英文原文，四个实体字段一律中文；成稿 8 段 = 标题 + 正文 7 段
- 版面说明：顶部导航、`Subscribe`、站点 Logo、面包屑、发布日期行（`October 01, 2026`）、作者行、**图片说明**（`South Korea and China donated rice for flood-affected communities in Ayeyawady Region presented to the chief minister.`，属 caption）、`Share this post`、`Related Posts` **均未写入 `text`**
- **文末 `— IPRD/KTZH` 为部门缩写 + 通讯社代号，已剔除**，末段止于 `in Ayeyawady Region.`
- **本篇无加粗提要（deck）**
- 时间处理（1 处）：`yesterday` → `yesterday (2026-09-30)`（按发表日 2026-10-01 倒推）；`APTERR Tier 3 Programme 2025`、`Intake 22` 为项目/期次编号，非日期，未括注
- **`events` 为空（本篇第 18 条空事件记录）**：本篇为**大米援助交接、水灾赈济与捐赠**，21 词表中无对应项
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 粮食援助 / 紧急大米储备 | APTERR Tier 3 Programme、emergency rice assistance | **建议评估“援助”**（本批第 11 次） |
  | 水灾 / 自然灾害 | flood-affected people、flood relief efforts、reduce the risk of flooding | **建议评估“洪灾/自然灾害”**（与记录 66 的地震同类，本批第 2 次） |
  | 赈灾捐赠 | donated K120 million and medicines, clothing and consumer goods | 建议评估“捐赠”（本批第 3 次） |
  | 排水清淤 | clearing of garbage and sediment from drainage channels | 建议评估 |

- 边界判断说明：
  - **`APTERR` 译名与缩写**：原文只说 `APTERR is a regional programme involving the 10 ASEAN member states and the Plus Three countries`，**未给出全称展开**；实体按通用译名写作 `东盟与中日韩大米紧急储备机制（APTERR）`，如你要求“只按原文、不补通用译名”，我改为 `APTERR（东盟+3大米紧急储备机制）`
  - `APTERR秘书处`、`东盟（ASEAN）`、`伊洛瓦底省政府`、`缅甸农业司（Department of Agriculture）`、`中国驻缅甸大使馆` 按机构收录；`Plus Three countries`、`regional government` 为泛称未立条
  - **捐赠方逐条收录**（原文点名）：`缅甸音乐协会（中央）`、`缅甸公路货运服务协会（MHFTSA）`、`国防服务学院第22期`、`金地集团（Golden Land Group）`、`皇家天空有限公司（Royal Sky Co Ltd）`、`达贡高尔夫城（Dagon Golf City）`、`达贡高尔夫俱乐部（Dagon Golf Club）`；`regional, state and township music associations` 为泛称未立条
  - 人名：`吴埃觉（U Aye Kyaw，伊洛瓦底省首席部长）`、`冲杰·甘乍那杰索（Dr Choomjet Karnjanakesorn）`（泰文名，音译待核）、`王贤忠（Wang Xianzhong）`、`吴貌貌觉（U Maung Maung Kyaw，达贡高尔夫俱乐部CEO）`、`哥布布（Ko Baw Baw，敬称 Ko 译“哥”）`、`吴波波泰（U Bo Bo Htet）`
  - `韩国`（Republic of Korea）、`中国`（People's Republic of China）按援赠国收录为 `locations`；`礼密那镇区（Laymyethna Township）`、`兴实达县（Hinthada District）`、`勃生`（Pathein）按表外地名“音译 + 括注原文”处理；`伊洛瓦底省`、`缅甸` 收录
  - **汉字待核**：`礼密那镇区`、`兴实达县`、`勃生`、`吴埃觉`、`冲杰·甘乍那杰索`、`王贤忠`、`吴貌貌觉`、`哥布布`、`吴波波泰`、`东盟与中日韩大米紧急储备机制`、`缅甸音乐协会`、`金地集团`、`皇家天空有限公司`、`达贡高尔夫城`

---

### 记录 71 — 停摆两年，电终归来——皎梅、昔卜9月复电（缅华网）

- 语种：**中文**（缅华网，注明来源 NP 新闻），四字段全中文，`text` 按原文照录；成稿 11 段 = 标题 1 + 文章导读 1 + 正文 9
- 版面说明：站点页眉（`今天是：` 日期栏、登录注册）、右侧栏新闻列表、面包屑（`您当前的位置： 首页 缅甸新闻 …`）、`编辑：`、`文章类型：缅甸新闻`、`发布于2026-09-09 02:11:34`、`共2547人阅读`、`文章导读` 标签本身、`缅华网  小玉报道` 署名行、`来源：NP新闻` 来源行、`上一篇/下一篇`、评论列表、`最新导读`、`热门文章`、页脚**均未写入 `text`**
- **文章导读（第 2 段）与正文首段（第 3 段）内容重复，两者均保留**（按“文章导读和重复的正文都保留”裁决）
- 时间处理（3 处）：
  - `近日内`（导读）→ `近日（2026-09）内`
  - `近日内`（正文首段）→ `近日（2026-09）内`
  - `9月第二周`（引语内，缺年份）→ `9月第二周（2026-09）`
  - `2026年9月第二周内`（第 4 段）已含年份，未加括注；`2025年11月起` 已含年份，未加括注
- **`events` 为空（本篇第 19 条空事件记录）**：本篇为**战后供电恢复工程进度报道**，21 词表中无对应项
- **未圈的候选，请你确认**：
  - `武装`／`冲突`：`“1027”军事行动期间`、`自“1027”第一波行动开始便完全断电`、`在德昂民族解放军（TNLA）控制期间`——均为**断电成因的背景交代**，非本篇报道的军事事件 → 未圈（与“背景性提及不圈”口径一致）
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 恢复供电 / 电力重建 | 复电、恢复电力供应、架设输电线路 | **建议评估“供电修复/基础设施重建”**（本批第 2 次） |
  | 基础设施破坏 / 盗窃 | 电线杆、输电线及变压器遭拆卸和盗取 | 建议评估“破坏基础设施” |
  | 战事导致停摆 | 因战事中断供电长达两年多 | 建议评估 |

- 边界判断说明：
  - **地名按“表外音译”，缅文括注不进实体**：`皎梅镇（ကျောက်မဲ）`、`昔卜镇（သီပေါ）` 在实体中写作 `皎梅镇`、`昔卜镇`（**缅文括注仅保留在 `text` 内**，符合“缅文括注不进实体”口径）
  - `掸邦北部`、`缅甸` 按地点收录；`瑞丽输电线`（输电线名称）、`南桑昂楠水电站`（水电站）按“项目/设施名不进 locations”未立条，仅在此登记
  - `甘普萨掸族大寺`（政府部门临时办公点）、`吉德圣礼堂` 按“具名场所算地点”收录
  - **地方政府机关未逐条立条**：`县消防局`、`县/镇移民与人口管理局`、`镇土地登记局`、`县计划办公室`、`镇综合行政管理局`、`镇会计处`、`镇区警察局`、`合作社管理局`、`公立医院`、`县/镇电力工程师办公室` 属同类基层机关罗列，按“同类泛称不逐条”处理；仅收录**具名金融机构** `缅甸农业发展银行`、`缅甸经济银行` 与 `德昂民族解放军（TNLA）`
  - **`persons` 为空**：`知情人士`、`一位皎梅镇居民` 均为匿名指称
  - **汉字待核**：`皎梅镇`、`昔卜镇`、`甘普萨掸族大寺`、`吉德圣礼堂`、`南桑昂楠水电站`、`缅甸农业发展银行`

---

### 记录 72 — 缅甸军方空袭安置流离失所者营地 致12死18伤（8world / 新加坡新传媒）

- 语种：**中文**（8world 东南亚频道，引《法新社》），四字段全中文，`text` 按原文照录；成稿 10 段 = 标题 1 + `摘要（In Brief）` 3 + 正文 6
- 版面说明：站点顶栏与栏目导航（`即时/REALTIME`、`东南亚/SOUTH-EAST ASIA` 等）、`发布: 14 Nov 2026 21:30` 发布行、`Set 8world as your preferred source on Google` 引导条、**图片说明**（`缅甸军方空袭西部若开邦一个安置内战流离失所民众的营地。（图：法新社）`）、`新功能` 提示条、`听新闻 1:07分钟`、`此音频由AI生成`、`收藏`、`Read More`、`相关标签`（`空袭/缅甸内战/Myanmar/air strike`）、订阅简报、视频精选、热门、头条、广告、页脚**均未写入 `text`**
- **`摘要（In Brief）` 三句全部保留**（第 2—4 段），按“文章导读保留”；摘要是正文的**压缩重述**，与正文重复但均保留
- **本篇无通讯社/记者署名行**（正文以《法新社》转述形式出现，无 `— xxx` 标签）
- 时间处理（1 处）：`昨天（13日）傍晚` → `昨天（2026-11-13）傍晚`——**原文自带 `（13日）` 括注但不含年份，按“日期须体现年月日”统一改写为完整 ISO 日期**
- `2021年军事政变` 已含年份，未加括注
- 已圈事件词：`空袭`（全篇主体，含伤亡与营地被炸）、`武装`（`少数民族武装组织若开军控制`、`缅甸军方` 对峙均为报道对象）——均在 21 词表内
- **未圈的候选，请你确认**：
  - `政变`：`缅甸自2021年发生军事政变以来`——背景性提及，按“政变不圈（背景）”处理
  - `冲突`：`冲突至今已造成超过10万人死亡`——ACLED 的**内战总量统计**，非本篇直接事件 → 未圈（与记录 61 判法一致）
  - `难民`：`安置内战流离失所民众的营地`——为**既有营地内遭袭**，非新的流离失所事件 → 未圈
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 流离失所者 / IDP 营地 | 安置内战流离失所民众的营地、已在营地生活四年 | **建议评估“IDP/流离失所”**（本批第 3 次） |
  | 军事封锁 | 持续受到缅甸军方封锁和空袭 | 建议评估 |
  | 伤亡统计 | 12死18伤、超过10万人死亡 | 建议评估“伤亡” |

- 边界判断说明：
  - **`榜纳均镇区` 按本篇原文写法保留**：本篇中文稿作“榜纳均”，记录 13 英文稿作 `邦纳均镇区（Ponnagyun Township）`——同一镇区、两种汉字写法，按“按当篇原文、不跨篇统一”各自保留，**建议统一基准（“邦纳均”与“榜纳均”二选一）**
  - `实兑`（若开邦首府）、`若开邦`、`缅甸` 按地点收录；`营地` 为未具名场所，**未立条**
  - 机构：`缅甸国防军`（由“缅甸军方”收录）、`若开军`（原文无拉丁缩写，**未加（AA）**）、`武装冲突地点与事件数据项目（ACLED）`；**`法新社` 未立条**（作为转载来源出现，与记录 65 未收 `新华社` 同一处理）；`当地救援组织` 为泛称未立条
  - **`persons` 为空**：全篇无具名个人（`一名五岁儿童`、`救援组织负责人`、`当地居民` 均为匿名）
  - **汉字待核**：`榜纳均镇区`、`实兑`、`若开军`、`武装冲突地点与事件数据项目`

---

### 记录 73 — Myanmar, Vietnam discuss boosting investment, tackling economic challenges（GNLM / 环球新光报）

- 语种：**英文**（Global New Light of Myanmar），`text` 保留英文原文，四个实体字段一律中文；成稿 4 段 = 标题 + 正文 3 段
- 版面说明：顶部导航、`Subscribe`、站点 Logo、面包屑、发布日期行（`October 01, 2026`）、作者行、**图片说明**（`UMFCCI President receives Vietnamese Ambassador Mr Nguyen Anh Duc.`，属 caption）、`Share this post`、`Related Posts` **均未写入 `text`**
- **文末 `— NN/KK` 为通讯社署名标签，已剔除**，末段止于 `Daw Nan Kalaya Win.`
- **本篇无加粗提要（deck）**
- 时间处理（2 处）：`on 29 September` → `(2026-09-29)`；`on 6 September` → `(2026-09-06)`（均缺年份）；`Vietnam Myanmar Business Forum 2026` 为活动名内含年份，未加括注
- 已圈事件词：`投资`（`increasing bilateral investment` 全篇主体）——在 21 词表内
- **未圈的候选，请你确认**：
  - `贸易`：`Vietnam Myanmar Business Forum`（商务论坛）为**活动名称**，正文未展开贸易额或贸易举措 → 未圈
  - `和谈`、`冲突`：未涉及
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 商务论坛 | Vietnam Myanmar Business Forum 2026 | **建议评估“经贸论坛”**（本批第 4 次） |
  | 商会会见 / 外交会见 | UMFCCI President received Vietnamese Ambassador | 建议评估“外交/商务会谈”（本批第 8 次） |
  | 经济挑战应对 | jointly addressing economic challenges | 建议评估 |
  | 研讨会筹备 | plans to organize a follow up seminar | 建议评估 |

- 边界判断说明：
  - `缅甸联邦工商联合会（UMFCCI）`：原文给全称 `Republic of the Union of Myanmar Federation of Chambers of Commerce and Industry (UMFCCI)`，译名与记录 63、65 一致（记录 65 中文稿作“缅甸工商联”，**同一机构两种汉译并存，建议统一为“缅甸联邦工商联合会”**）
  - `越南驻缅甸大使馆` 由 `Vietnamese Ambassador to Myanmar` 与 `Counsellor … from the Vietnamese Embassy` 隐含收录
  - **敬称按原文保留在括注内**：`吴埃温（U Aye Win，UMFCCI 主席）`（与记录 63 一致）、`杜钦钦努（Daw Khine Khine Nwe，秘书长）`、`吴妙丹（U Myo Thant，联合秘书）`、`吴耶敏貌（U Ye Myint Maung，联合秘书）`、`杜南卡拉雅温（Daw Nan Kalaya Win，联合秘书）`；`温西都（Dr Win Si Thu，副主席）`、`黎庭安（Le Dinh An，越南使馆参赞）`、`阮英德（Nguyen Anh Duc，越南驻缅大使）`
  - `河内`（Hanoi，论坛举办地）、`缅甸`、`越南` 按地点收录；`Melia Hotel` 为**论坛举办场所（事件发生地）**，按 2026-12-11 口径“作为新闻事件发生地的建筑/场所收入”，**已收入 `locations`：`美利亚酒店（Melia Hotel）`**
  - **汉字待核**：`阮英德`、`温西都`、`黎庭安`、`杜钦钦努`、`吴妙丹`、`吴耶敏貌`、`杜南卡拉雅温`

---

### 记录 74 — NSPNC meets NCA-S EAOs to discuss future peace processes（GNLM / 环球新光报）

- 语种：**英文**（Global New Light of Myanmar），`text` 保留英文原文，四个实体字段一律中文；成稿 7 段 = 标题 + 正文 6 段
- 版面说明：顶部导航、`Subscribe`、站点 Logo、面包屑、发布日期行（`September 30, 2026`）、作者行、**图片说明**（`Discussions between the National Solidarity and Peacemaking Negotiation Committee (NSPNC) and the NCA-signatory EAO negotiation team are underway in Yangon.`，属 caption）、`Share this post`、`Related Posts` **均未写入 `text`**
- **文末 `— MNA/TH` 为通讯社署名标签，已剔除**，末段止于 `according to reports.`
- **本篇无加粗提要（deck）**
- 时间处理（2 处）：`yesterday morning` → `yesterday morning (2026-09-29)`（按发表日 2026-09-30 倒推）；`on 30 September` → `(2026-09-30)`（缺年份）；`11th anniversary of the NCA` 为期数表述，非日期，未括注
- 已圈事件词：`和谈`（NSPNC 与 NCA-S EAOs 会谈、和平进程磋商）、`武装`（`ethnic armed organizations`、`EAOs are based` 为报道对象）——均在 21 词表内
- **未圈的候选，请你确认**：
  - `停火`：`Nationwide Ceasefire Agreement (NCA)` 作为**协议名与周年纪念**出现，非停火事件本身 → 未圈（沿用记录 48、58、59 对 NCA 文件名的判法）
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 和平进程 / 政治对话 | peace process、political talks、dialogue partners | **建议评估“和平进程”**（本批第 5 次） |
  | 建立互信措施 | confidence-building measures、build mutual trust | 建议评估 |
  | 研讨会 / 论坛 | hold a workshop、public discussions and forums | 建议评估（本批第 2 次） |
  | 协议签署 / 具体协议 | formulation of specific agreements | 建议评估“协议签署”（本批第 7 次） |
  | 民族武装组织参与 | bring non-signatory EAOs into the peace process | 已并入 `武装` |

- 边界判断说明：
  - `民族团结与和平谈判委员会（NSPNC）`：原文全称 `National Solidarity and Peacemaking Negotiation Committee`；**`NSPNC` 的中文基础名沿用记录 29 的“谈判”体系**（另有“建设协调委员会”译法待定，见说明文档 §2 待裁决项）
  - `民族团结与和平中心`（National Solidarity and Peacemaking Centre）为**会议举办场所**，按“作为新闻事件发生地的建筑/场所收入 `locations`”口径，**2026-12-11 已从 `organizations` 移入 `locations`**（原按机关处理，现按场所处理）
  - `全国停火协议签署组织（NCA-S EAOs）`、`掸邦复兴委员会（RCSS）` 按机构收录；`ethnic armed organizations` 为泛称未立条
  - 人名：`雅比（Lt-Gen Yar Pyae，NSPNC 主席）`——与记录 40 的 `雅比中将（ရာပြည့်）` 同一人，**英文稿按 `（Lt-Gen Yar Pyae）` 括注、中文稿按缅文括注**，各自保留；`敏奈（Lt-Gen Min Naing，NSPNC 秘书长）`——与记录 5 的 `敏乃` 汉字不一致（**待统一**）、与记录 29 `敏奈中将` 一致；`召赛能（Sao Sai Ngeng，RCSS 第一书记兼谈判组组长）`
  - `political parties representing the public`、`the public`、`regions and states` 为泛称未立条
  - **汉字待核**：`召赛能`、`民族团结与和平中心`、`全国停火协议签署组织`

---

### 记录 75 — 缅甸国防军宣布再次延长临时停火至月底（人民网 / 新华网）

- 语种：**中文**（人民网转新华网通稿），四字段全中文，按原文照录；成稿 5 段 = 标题 + 正文 4 段
- 版面说明：`人民网>>国际` 面包屑、`2025年05月06日14:41 | 来源：新华网` 发布行、`(责编：刘叶婷、张悦)`、客户端下载与页脚**均未写入 `text`**
- **记者署名已剔除**：首段原为 `新华社仰光5月6日电（记者张东强）缅甸国防军总司令部6日…`，删去 `（记者张东强）`，**保留电头**（与记录 62、64、65、66、68 处理一致）
- **本篇无加粗提要（deck）**
- 时间处理（6 处，均为缺年份日期）：
  - `6日（发布公告）` → `6日（2025-05-06）`
  - `自5月6日至31日` → `5月6日（2025-05-06）至31日（2025-05-31）`（**区间两端各括注**）
  - `4月2日至4月22日` → `4月2日（2025-04-02）至4月22日（2025-04-22）`
  - `延长至4月30日` → `4月30日（2025-04-30）`
  - 电头 `5月6日` 为签发日期标记，未加括注
- **`近年来`（末段 `近年来，缅甸各地武装组织和国防军之间经常发生战事与冲突`）未加括注**：按“仅 `近日` 标注年月”的裁决，`近年来` 属更宽泛的时段词，未处理；如需补为 `近年来（2022年以来）` 之类，请给定口径
- 已圈事件词：`停火`（全篇主体：再次延长临时停火、前后两次停火安排）、`武装`（`民族地方武装和其他武装组织` 为公告直接约束对象）——均在 21 词表内
- **未圈的候选，请你确认**：
  - `冲突`：末段 `经常发生战事与冲突` 属**背景概述**（非本篇直接事件）→ 未圈（与记录 61、72 判法一致）
  - `袭击`：`不得…袭击执行安全和执法工作的安全部队营地` 属**禁令条款中的假设行为**（否定/未发生）→ 未圈（沿用“否定性事件不圈”）
  - `地震`：`为迅速开展地震灾区重建` 为停火动因的背景提及，且词表无“地震”→ 未圈
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 停火延期公告 | 发布公告说…再次延长临时停火 | 已并入 `停火` |
  | 灾区重建 | 迅速开展地震灾区重建 | 建议评估“灾后重建”（本批第 2 次） |
  | 领地扩张 / 军事禁令 | 不得…进行任何领地扩张 | 建议评估 |

- 边界判断说明：
  - `缅甸国防军总司令部` 与 `缅甸国防军` **分列两条**（前者为发布公告的具体机关）；`安全部队`、`民族地方武装和其他武装组织` 为泛称未立条
  - **`persons` 为空**：`记者张东强` 已随署名剔除，正文无具名个人
  - `仰光` 由电头收录，`缅甸` 由正文收录
  - **汉字待核**：无新增待核项（均为既有写法）

---

### 记录 76 — 缅甸政府与TNLA在内比都签署六点共识，德昂军首次正式回应“百日和平计划”（缅华网）

- 语种：**中文**（缅华网，注明来源 `BBC新闻（缅甸）`），四字段全中文，`text` 按原文照录；成稿 10 段 = 标题 1 + 文章导读 1 + 正文 8
- 版面说明：站点页眉、右侧栏新闻列表、面包屑、`编辑：`、`文章类型：缅甸新闻`、`发布于2026-07-20 23:14:28`、`共2786人阅读`、`缅华网 小玉报道` 署名行、`来源：BBC新闻（缅甸）` 来源行、`上一篇/下一篇`、评论列表、`最新导读`、`热门文章`、页脚**均未写入 `text`**
- **文章导读与正文首段内容重复，两者均保留**（按“导读与重复正文都保留”裁决）
- 时间处理（4 处）：
  - `7月19日`（导读）→ `7月19日（2026-07-19）`
  - `7月19日`（正文首段）→ `7月19日（2026-07-19）`
  - `将于7月20日…` → `7月20日（2026-07-20）`
  - `但于19日晚间表示` → `19日晚间（2026-07-19）`
  - `当天`、`会谈当日` 为回指同段已括注日期，未重复括注；`2008年《宪法》`、`2024年10月最后一周` 已含年份，未加括注
- 已圈事件词：`和谈`（会谈、谈判、和平对话、六点共识）、`停火`（`落实既有停火承诺`、`2024年10月…达成临时停火协议`）、`武装`（`少数民族武装组织`、TNLA 作为武装组织参与谈判）——均在 21 词表内
- **未圈的候选，请你确认**：
  - `冲突`：全篇无交战描述 → 未圈
  - `政变`、`制裁`、`选举`：未涉及
- **词表外、按规则未圈，需技术侧确认是否扩表**：

  | 词表外概念 | 原文依据 | 建议（仅供参考） |
  |---|---|---|
  | 六点共识 / 会议纪要 | 签署六点共识、签署了会议纪要 | **建议评估“协议/共识签署”**（本批第 8 次） |
  | 和平计划 | “百日和平计划” | **建议评估“和平进程/和平计划”**（本批第 6 次） |
  | 民族自治 / 建邦诉求 | 设立“德昂邦”的诉求、德昂族自治区域 | **建议评估“民族自治诉求”**（本批第 2 次） |
  | 斡旋 / 调解 | 经中方斡旋 | 建议评估“斡旋调解” |

- 边界判断说明：
  - **缅文括注不进实体**：`达久嘉中将(တားဂျုတ်ဂျား)`、`雅毕中将（ရာပြည့်）`、`雷约乌（လွေးယေဦး）`、`南散镇区(နမ့်ဆန်)`、`曼东镇区（မန်တုံ）` 在实体中**只写汉字**，缅文仅保留在 `text` 内（与记录 71 口径一致）
  - **⚠️ `雅毕` 为第三种汉字写法**：本篇作 `雅毕中将`，记录 40 作 `雅比中将（ရာပြည့်）`、记录 74 作 `雅比（Lt-Gen Yar Pyae）`——同一人，`雅比` 与 `雅毕` **待统一**
  - `缅甸民族团结与和平建设协调委员会（NSPNC）`：本篇用“**建设协调**”体系，与记录 74（“谈判”）不同，**沿用待裁决口径，按当篇原文各自保留**
  - `德昂邦` 为**诉求中的拟设行政区**（尚未成立），**未收入 `locations`**，仅在此登记；`南散镇区`、`曼东镇区`（德昂族自治区域）按地点收录
  - `中国` 由 `经中方斡旋` 收录；`BBC` 作为消息来源**未立条**（与 `法新社`、`新华社` 同一处理）
  - `敏昂莱`（无敬称，原文作“敏昂莱总统”，中文稿不加“吴”）、`缅甸军方`→`缅甸国防军`
  - 《海根协议》为**文件名称**，未作为实体
  - **汉字待核**：`达久嘉`、`雅毕`、`雷约乌`、`南散镇区`、`曼东镇区`、`海根协议`

---

## 四、参考来源

1. [Myanmar, Laos Pledge to Uphold Border Peace, Stability](https://www.gnlm.com.mm/myanmar-laos-pledge-to-uphold-border-peace-stability/) — Global New Light of Myanmar（Myanmar News Agency, MNA），2026-12-09
2. [Myanmar deports 254 Chinese nationals involved in telecom fraud](https://www.gnlm.com.mm/myanmar-deports-254-chinese-nationals-involved-in-telecom-fraud/) — Global New Light of Myanmar（Myanmar News Agency, MNA），2026-12-09
3. [Myanmar participates in China-ASEAN Think Tank Forum 2026 in Nanning](https://www.gnlm.com.mm/myanmar-participates-in-china-asean-think-tank-forum-2026-in-nanning/) — Global New Light of Myanmar（GNLM），2026-12-06
4. [传“若开军”高层在邻国被捕 背后原因“很复杂”](http://www.mmgpmedia.com/static/content/RD/2026-12-07/1579543312782725120.html) — 缅甸金凤凰报（mmgpmedia），2026-12-07
5. [和谈再开 都谈了什么？](http://www.mmgpmedia.com/static/content/RD/2026-12-04/1578447201514950656.html) — 缅甸金凤凰报（mmgpmedia），2026-12-04
6. [吴敏昂莱总统率团抵达河内 二次访越行程开启](http://www.mmgpmedia.com/static/content/YW/2026-11-28/1576270601146994688.html) — 缅甸金凤凰报（mmgpmedia），2026-11-28
7. [缅甸与联合国难民署规划2027年人道主义援助合作](https://www.mhwmm.com/miandianxinwen/86968.html) — 缅华网（mhwmm），2026-11-13
8. [缅甸与白俄罗斯签署电力领域合作记录](https://www.mhwmm.com/miandianxinwen/86753.html) — 缅华网（mhwmm），2026-10-29
9. [Myanmar Regime Airstrikes Kill 32 Children Since Genocide Verdict](https://www.irrawaddy.com/news/burma/myanmar-regime-airstrikes-kill-32-children-since-genocide-verdict.html) — The Irrawaddy，2026-12-04
10. [吴敏昂莱主持第11届ACMECS峰会 缅甸完成轮值主席国任期交接](http://www.mmgpmedia.com/static/content/YW/2026-11-30/1576963646561587200.html) — 缅甸金凤凰报（mmgpmedia），2026-11-30
11. [东盟峰会维持缅甸参会限制 设条件开放回归路径](http://www.mmgpmedia.com/static/content/YW/2026-11-17/1572303336886112256.html) — 缅甸金凤凰报（mmgpmedia），2026-11-17
12. [China, Russia Rally Behind Myanmar Regime at UN Security Council](https://www.irrawaddy.com/news/myanmars-crisis-the-world/china-russia-rally-behind-myanmar-regime-at-un-security-council.html) — The Irrawaddy，2026-12-08
13. [Besieged Myanmar Military Claims Gains Near Rakhine Capital](https://www.irrawaddy.com/news/burma/besieged-myanmar-military-claims-gains-near-rakhine-capital.html) — The Irrawaddy，2026-12-02
14. [Myanmar Regime Rejects ‘Unfair’ Rohingya Genocide Ruling at ICJ](https://www.irrawaddy.com/news/burma/myanmar-regime-rejects-unfair-rohingya-genocide-ruling-at-icj.html) — AFP / The Irrawaddy，2026-11-20
15. [Myanmar Regime Routs Resistance HQ on Bago–Mon Border](https://www.irrawaddy.com/news/burma/myanmar-regime-routs-resistance-hq-on-bago-mon-border.html) — The Irrawaddy，2026-11-10
16. [Resistance Forces Inflict Heavy Losses on Regime Troops in Indaw](https://www.irrawaddy.com/news/war-against-the-junta/resistance-forces-inflict-heavy-losses-on-regime-troops-in-indaw.html) — The Irrawaddy，2026-10-28
17. [受战事影响缅泰边境通道关闭](http://www.mmgpmedia.com/static/content/YW/2026-11-02/1566857106932502528.html) — 缅甸金凤凰报（mmgpmedia），2026-11-02
18. [China Reopens Trade Through Border Crossings Controlled by Armed Groups](https://www.irrawaddy.com/news/burma/china-reopens-trade-through-border-crossings-controlled-by-armed-groups.html) — The Irrawaddy，2026-11-02
19. [Myanmar Regime Forces Beached in Battle for Sittwe](https://www.irrawaddy.com/news/war-against-the-junta/myanmar-regime-forces-beached-in-battle-for-sittwe.html) — The Irrawaddy，2026-10-13
20. [Ta’ang Rebels ‘Building New Bridge to China at Namhkam’](https://www.irrawaddy.com/news/burma/taang-rebels-building-new-bridge-to-china-at-namhkam.html) — The Irrawaddy，2026-10-06
21. [Battles Erupt in South Chin as Regime Launches Second Push for Rakhine Gateway](https://www.irrawaddy.com/news/burma/battles-erupt-in-south-chin-as-regime-launches-second-push-for-rakhine-gateway.html) — The Irrawaddy，2026-10-01
22. [Kokang’s MNDAA Joins Peace Talks with Myanmar Regime](https://www.irrawaddy.com/news/politics/kokangs-mndaa-joins-peace-talks-with-myanmar-regime.html) — The Irrawaddy，2026-09-28
23. [Myanmar Regime Seeks Military Cooperation in China, Belarus as Losses Mount](https://www.irrawaddy.com/news/burma/myanmar-regime-seeks-military-cooperation-in-china-belarus-as-losses-mount.html) — The Irrawaddy，2026-09-22
24. [KIA, Allies Repulse Regime Troops Trying to Reach Mansi](https://www.irrawaddy.com/news/war-against-the-junta/kia-allies-repulse-regime-troops-trying-to-reach-mansi.html) — The Irrawaddy，2026-09-15
25. [Kachin Rebels Rebuff Myanmar Regime’s Peace Talks Overture: Sources](https://www.irrawaddy.com/news/politics/kachin-rebels-rebuff-myanmar-regimes-peace-talks-overture-sources.html) — The Irrawaddy，2026-09-11
26. [Over 3,000 Garment Jobs Lost as H&M Supplier Teng Hui Exits Yangon](https://www.irrawaddy.com/news/burma/over-3000-garment-jobs-lost-as-hm-supplier-teng-hui-exits-yangon.html) — The Irrawaddy，2026-09-04
27. [Fighting Surges Along Irrawaddy River as Military Flotilla Approaches Kachin](https://www.irrawaddy.com/news/war-against-the-junta/fighting-surges-along-irrawaddy-river-as-military-flotilla-approaches-kachin.html) — The Irrawaddy，2026-08-25
28. [Myanmar Military Pushes Into KIA-Held Northern Shan as Fighting Escalates](https://www.irrawaddy.com/news/war-against-the-junta/myanmar-military-pushes-into-kia-held-northern-shan-as-fighting-escalates.html) — The Irrawaddy，2026-08-13
29. [Myanmar’s Democratic Alliance Pushes to Unify Scattered Resistance](https://www.irrawaddy.com/news/burma/myanmars-democratic-alliance-pushes-to-unify-scattered-resistance.html) — The Irrawaddy，2026-07-28
30. [中缅外长级会谈在北京举行 讨论经济走廊与打击电诈](https://www.mhwmm.com/miandianxinwen/86820.html) — 缅华网，2026-11-03
31. [缅孟边境贸易或将恢复 双方近期磋商](https://www.mhwmm.com/miandianxinwen/86617.html) — 缅华网，2026-10-19
32. [缅甸国家总统吴敏昂莱前往马来西亚国家进行正式访问](https://www.mhwmm.com/miandianxinwen/86497.html) — 缅华网，2026-10-10
33. [韩缅签署全面经济合作谅解备忘录](https://www.mhwmm.com/miandianxinwen/86132.html) — 缅华网，2026-09-18
34. [印缅签署5个快速见效项目谅解备忘录 印度承诺5年内提供最高200万美元援助](https://www.mhwmm.com/miandianxinwen/86057.html) — 缅华网，2026-09-13
35. [封锁数月后 曼德勒－密支那公路关键路段正式解封](https://www.mhwmm.com/miandianxinwen/85968.html) — 缅华网，2026-09-07
36. [缅甸财政部会见俄缅友好协会主席 共商双边经贸与支付合作](https://www.mhwmm.com/miandianxinwen/85893.html) — 缅华网，2026-09-02
37. [老挝驻缅大使拜会缅甸工商联合会 共推双边经贸合作落地](https://www.mhwmm.com/miandianxinwen/85848.html) — 缅华网，2026-08-29
38. [缅越定下10亿美元贸易新目标 着力破除通关与投资壁垒](https://www.mhwmm.com/miandianxinwen/85825.html) — 缅华网，2026-08-27
39. [缅甸投资委员会批准14个新投资项目将可创造3,300个就业岗位](https://www.mhwmm.com/miandianxinwen/85716.html) — 缅华网，2026-08-20
40. [敏昂莱总统会见勐拉军领导人 呼吁民族团结共同推进持久和平](https://www.mhwmm.com/miandianxinwen/85610.html) — 缅华网，2026-08-12
41. [缅北冲突加剧：KIO主席喊话政治解决](https://www.mhwmm.com/miandianxinwen/85587.html) — 缅华网，2026-08-10
42. [缅甸总统敏昂莱6日抵泰展开正式访问](https://www.mhwmm.com/miandianxinwen/85530.html) — 缅华网，2026-08-05
43. [佤邦联合军在内比都会谈中再次正式提出设邦诉求](https://www.mhwmm.com/miandianxinwen/85505.html) — 缅华网，2026-08-04
44. [ICRC：已与昂山素季举行闭门会晤](https://www.mhwmm.com/miandianxinwen/85477.html) — 缅华网，2026-08-03
45. [泰国呼吁缅甸合作打击藏匿毒品团伙 双方就禁毒协作达成初步共识](https://www.mhwmm.com/miandianxinwen/85389.html) — 缅华网，2026-07-27
46. [中缅国防合作与边境稳定 吞昂上将北京之行谈了这些...](http://www.mmgpmedia.com/static/content/YW/2026-09-21/1551644200989233152.html) — 缅甸金凤凰（mmgpmedia），2026-09-21
47. [巩发党第四次全国代表大会落幕 吴钦益再次当选党主席](http://www.mmgpmedia.com/static/content/YW/2026-09-21/1551639077881778176.html) — 缅甸金凤凰（mmgpmedia），2026-09-21
48. [左手强军、右手和谈——总统吴敏昂莱百日咨文定调国防与和平](http://www.mmgpmedia.com/static/content/YW/2026-07-31/1532792118102331392.html) — 缅甸金凤凰（mmgpmedia），2026-07-31
49. [缅印边境战略要道易手！国防军宣布控制卡莱-达武公路沿线两村庄](http://www.mmgpmedia.com/static/content/YW/2026-07-29/1532064060286308352.html) — 缅甸金凤凰（mmgpmedia），2026-07-29
50. [缅甸新政府首位到访国家元首，是他...](http://www.mmgpmedia.com/static/content/YW/2026-07-03/1522623603504451584.html) — 缅甸金凤凰（mmgpmedia），2026-07-03
51. [MoFA Union Minister receives UNHCR Asia-Pacific director](https://www.gnlm.com.mm/mofa-union-minister-receives-unhcr-asia-pacific-director/) — Global New Light of Myanmar，2026-12-03
52. [Myanmar, Eurasian Economic Commission discuss trade](https://www.gnlm.com.mm/myanmar-eurasian-economic-commission-discuss-trade/) — Global New Light of Myanmar，2026-11-12
53. [Myanmar, Indonesia Explore Stronger Economic & Investment Ties](https://www.gnlm.com.mm/myanmar-indonesia-explore-stronger-economic-investment-ties/) — Global New Light of Myanmar，2026-11-12
54. [MNPIFER Union Minister attends 11th Mekong-Lancang Cooperation Foreign Ministers’ Meeting](https://www.gnlm.com.mm/mnpifer-union-minister-attends-11th-mekong-lancang-cooperation-foreign-ministers-meeting/) — Global New Light of Myanmar，2026-11-06
55. [Myanmar attends Intl SEZ Conference 2026](https://www.gnlm.com.mm/myanmar-attends-intl-sez-conference-2026/) — Global New Light of Myanmar，2026-10-24
56. [NSPNC meets NSCN-K for national unity and peacebuilding](https://www.gnlm.com.mm/nspnc-meets-nscn-k-for-national-unity-and-peacebuilding/) — Global New Light of Myanmar，2026-10-23
57. [Tatmadaw regains control of villages along key transport routes](https://www.gnlm.com.mm/tatmadaw-regains-control-of-villages-along-key-transport-routes/) — Global New Light of Myanmar，2026-10-21
58. [NSPNC, Political Parties Hold Peace Talks](https://www.gnlm.com.mm/nspnc-political-parties-hold-peace-talks/) — Global New Light of Myanmar，2026-10-20
59. [NCA Talks to Convene Peace Conference, Official Meetings](https://www.gnlm.com.mm/nca-talks-to-convene-peace-conference-official-meetings/) — Global New Light of Myanmar，2026-10-16
60. [NSPNC meets SNUC for national unity and peacebuilding](https://www.gnlm.com.mm/nspnc-meets-snuc-for-national-unity-and-peacebuilding/) — Global New Light of Myanmar，2026-10-10
61. [Malaysia begins sending home Myanmar refugees despite safety concerns](https://asia.nikkei.com/spotlight/myanmar-crisis/malaysia-begins-sending-home-myanmar-refugees-despite-safety-concerns) — Nikkei Asia（路透供稿），2026-09-29
62. [缅甸总统敏昂莱今起对我国进行国事访问](https://world.people.com.cn/n1/2026/0615/c1002-40740079.html) — 人民网－人民日报，2026-06-15
63. [Myanmar, Malaysia Seek Greater Investment and Economic Cooperation at Business Dialogue](https://www.gnlm.com.mm/myanmar-malaysia-seek-greater-investment-and-economic-cooperation-at-business-dialogue/) — Global New Light of Myanmar，2026-10-08
64. [敏昂莱当选缅甸总统](https://world.people.com.cn/n1/2026/0403/c1002-40695001.html) — 人民网（新华社通稿），2026-04-03
65. [缅甸—中国投资和贸易促进会正式成立](https://world.people.com.cn/n1/2026/0201/c1002-40657266.html) — 人民网-国际频道，2026-02-01
66. [强震已致缅甸144人死亡　缅甸领导人呼吁国际援助](http://world.people.com.cn/n1/2025/0328/c1002-40449313.html) — 人民网（新华网通稿），2025-03-28
67. [MOB bank, Kayin CCI sign MoU](https://www.gnlm.com.mm/mob-bank-kayin-cci-sign-mou/) — Global New Light of Myanmar，2026-10-04
68. [中缅泰联合开展清剿缅甸妙瓦底地区赌诈园区行动](https://world.people.com.cn/n1/2025/1226/c1002-40632460.html) — 人民网－人民日报（新华社电），2025-12-26
69. [Russia Delivers Sunflower Oil Aid to Myanmar via WFP](https://www.gnlm.com.mm/russia-delivers-sunflower-oil-aid-to-myanmar-via-wfp/) — Global New Light of Myanmar，2026-10-02
70. [APTERR Tier 3 Rice handed over to AR](https://www.gnlm.com.mm/apterr-tier-3-rice-handed-over-to-ar/) — Global New Light of Myanmar，2026-10-01
71. [停摆两年，电终归来——皎梅、昔卜9月复电](https://www.mhwmm.com/miandianxinwen/85993.html) — 缅华网（来源：NP新闻），2026-09-09
72. [缅甸军方空袭安置流离失所者营地 致12死18伤](https://www.8world.com/southeast-asia/myanmar-airstrike-on-displaced-persons-camp-kills-12-3340631) — 8world（新加坡新传媒，引法新社），2026-11-14
73. [Myanmar, Vietnam discuss boosting investment, tackling economic challenges](https://www.gnlm.com.mm/myanmar-vietnam-discuss-boosting-investment-tackling-economic-challenges/) — Global New Light of Myanmar，2026-10-01
74. [NSPNC meets NCA-S EAOs to discuss future peace processes](https://www.gnlm.com.mm/nspnc-meets-nca-s-eaos-to-discuss-future-peace-processes/) — Global New Light of Myanmar，2026-09-30
75. [缅甸国防军宣布再次延长临时停火至月底](http://world.people.com.cn/n1/2025/0506/c1002-40474083.html) — 人民网（新华网通稿），2025-05-06
76. [缅甸政府与TNLA在内比都签署六点共识，德昂军首次正式回应“百日和平计划”](https://www.mhwmm.com/miandianxinwen/85288.html) — 缅华网（来源：BBC新闻缅甸），2026-07-20

---

## 五、交付说明（本轮收尾）

### 5.1 交付文件

| 文件 | 内容 |
|---|---|
| `ner标注_批次1.json` | **76 条**标注结果，UTF-8 **无 BOM**、**LF 换行**、2 空格缩进，可直接被评测脚本读取 |
| `ner标注_批次1_说明.md` | 本说明文档：§1 口径补充、§2 你的裁决（已定口径 + 仍待裁决）、§3 逐条备注（76 节）、§4 参考来源（76 条）、§5 交付说明、§6 口径确认与批量修正 |

### 5.2 规模统计

- 记录数：**76 条**（原定 60 条，按你要求续写至 76 条）
- 正文段落合计：**743 段**；字符合计：**136,811 字**
- 实体总量（去重后）：地点 **275** / 机构 **213** / 人名 **159**
- 事件标注次数：**149 次**，分布——武装 34、投资 18、贸易 17、空袭 13、战斗 13、和谈 12、袭击 10、难民 6、交火 6、冲突 6、停火 5、经济走廊 3、选举 3、港口 1、爆炸 1、制裁 1
- **未被使用的词表项**：`政变`、`抗议`、`暴动`、`管道`、`铁路`（`政变` 按“背景不圈”口径全批未用）

### 5.3 机检结果（全部通过）

| 检查项 | 结果 |
|---|---|
| JSON 可解析 | ✅ 76 条全部通过 |
| 顶层键 | ✅ 每条仅 `text`、`entities` |
| `entities` 键 | ✅ 每条恰为 `locations`、`organizations`、`persons`、`events` |
| 事件词表合法性 | ✅ 全部落在 21 词表内（0 例外） |
| 记录内重复实体 | ✅ 0 处 |
| 实体括号配对 / 前后空格 | ✅ 0 异常 |
| 编码与 BOM | ✅ UTF-8 无 BOM |
| 换行 | ✅ 全部 LF（0 处 CRLF） |
| `近日` 括注 | ✅ 全批无遗漏（均写作 `近日（YYYY-MM）`） |
| `昨天/昨日/今天/yesterday/today` 括注 | ✅ 除 **记录 59 的两处 `Today`** 待裁决外，均已括注 |
| 缅文括注进实体 | ✅ 0 处（缅文仅保留在 `text`） |

- **`events` 为空的记录共 19 条**：2、3、6、7、11、32、34、44、45、46、51、54、62、66、67、68、69、70、71 —— 均为“词表无对应事件词”的报道（论坛、备忘录签署、援助交付、灾害、供电修复等），已在各条备注中列明词表外概念。

### 5.4 已剔除的页面元素（全批统一）

面包屑 / 栏目名、发布日期行、作者与编辑行、**记者署名括注**（`（记者×××）`）、图片说明与摄影署名（`图为…摄`、caption 单句）、`收藏`、分享与订阅按钮、`Read More`、相关标签、上一篇/下一篇、评论、最新导读/热门文章、广告、`来源：××` 来源行、`《人民日报》（…版）` 出处行、`(责编：…)`、通讯社与部门尾标（`— MNA/TH`、`— IPRD/KTZH`、`— ASH/TH`、`— NN/KK`、`— Saw Myo Min Thein (IPRD)/TH` 等）、页脚版权；**保留**电头（`新华社×××电`、`人民网×××电`）、加粗提要/`文章导读`/`摘要（In Brief）`、以及与之重复的正文。

### 5.5 仍需你拍板的事项（按优先级）

1. **事件词表扩容**（影响面最大）：`援助`（11 次）、`外交访问`（7 次）、`协议/备忘录签署`（8 次）、`电诈/网赌`（5 次）、`地震/洪灾等自然灾害`（3 次）、`和平进程`（6 次）、`经贸论坛`（4 次）、`IDP/流离失所`（3 次）
2. **时间括注边界**：`近期`/`最近`/`日前`/`近年来`、`this month`/`this year`/`last year`、`Today`（记录 59 两处）是否需要补 ISO 括注
3. **人名统一基准**：`敏奈`/`敏乃`、`雅比`/`雅毕`、`吴昂觉霍`/`吴昂觉浩`、`吴妙吞乌`/`吴秒吞乌`、`埃温`/`吴埃温`
4. **机构译名统一**：`NSPNC`（“谈判委员会” vs “建设协调委员会”）、`缅甸联邦工商联合会` vs `缅甸工商联`、`APTERR`（是否可补通用译名）
5. **地名处理**：`邦纳均` / `榜纳均`；经济特区所在城镇（`迪洛瓦`/`土瓦`/`皎漂`）是否按地名收录；道路是否算地点（记录 16/35/49）；`KK园区`/`亚太新城` 是否保留在 `locations`
6. **基层机关是否逐条收录**：记录 71 的县/镇级机关、记录 55 的会议类机构、记录 46 的论坛名
7. **`德昂邦`（拟设行政区）等未成立实体**是否入 `locations`

以上各项一经确定，我可一次性批量回改 JSON 与说明文档。

---

## 六、口径确认与批量修正（2026-12-11）

本节汇总你最新确认的口径，以及据此对 JSON 与本文档所做的全部改动，便于复核。

### 6.1 你确认的五条口径

| # | 口径 | 落地执行 |
|---|---|---|
| 1 | **项目型名称不收入 `locations`，除非新闻事件发生地点在那里** | 经济特区（迪洛瓦/土瓦/皎漂）、经济走廊、深水港、水电站、机场、园区等仍按项目名处理不入 `locations`；仅当其本身是事发地时才收（如记录 52 之外的特区一律不立条） |
| 2 | **记录 2 的 `Myanmar-Thailand Friendship Bridge II` 不收入 `locations`**（系缅泰合作意向计划） | 复核记录 2：`locations` 为 `缅甸 / 中国 / 泰国 / 克伦邦`，**该桥原本未收录，无需删除**；本篇该桥仅作遣返通行路径提及，按你的裁决不入地点（已在记录 2 备注登记） |
| 3 | **作为新闻事件发生地的建筑/场所收入 `locations`，其他情况一律不收入** | 全批 28 处场所型 `locations` 逐一复核，均为事发地（会议/会谈/袭击/解封/交接现场）；本轮据此**补收 2 处、移回 1 处**：<br>· 记录 73 `美利亚酒店（Melia Hotel）`（论坛举办地）**补收**；<br>· 记录 74 `民族团结与和平中心`（会谈举办地）**由 `organizations` 移入 `locations`**；<br>· 记录 5 `国家和解与和平中心` 维持 `locations`（你已确认） |
| 4 | **原文日期缺年份一律括注** | 本轮补 **5 处电头**：记录 64 `新华社内比都4月3日（2026-04-03）电`、65 `人民网仰光2月1日（2026-02-01）电`、66 `新华社仰光3月28日（2025-03-28）电`、68 `据新华社北京12月25日（2025-12-25）电`、75 `新华社仰光5月6日（2025-05-06）电`；正文缺年份日期原已全部括注（记录 5、6 保留原文 `（12月3日）` 再补 ISO，记录 17、47 同） |
| 5 | **异体译名/异写保留原文，在备注中对比整理** | 已在各条备注逐处对比登记，主要清单见 §2.1 第 11 条：`加叻丹河`/`加拉丹河`、`雅比`/`耶比`/`雅毕`、`敏乃`/`敏奈`、`吴敏昂莱`（敬称按原文）、`NSPNC` 两套译法、`APTERR` 译名 |
| 6 | **“文章导读/加粗导语”与正文首段重复时，都保留** | 已执行：记录 40、71、76（缅华网导读与首段重复）、记录 63（英文提要）、记录 72（`摘要 In Brief` 与正文重复），两段并存未删 |

### 6.2 本轮 JSON 实际改动（共 7 处）

| 记录 | 改动 | 说明 |
|---|---|---|
| 64 | 电头补括注 | `4月3日` → `4月3日（2026-04-03）` |
| 65 | 电头补括注 | `2月1日` → `2月1日（2026-02-01）` |
| 66 | 电头补括注 | `3月28日` → `3月28日（2025-03-28）` |
| 68 | 电头补括注 | `12月25日` → `12月25日（2025-12-25）` |
| 73 | `locations` 补 1 条 | `美利亚酒店（Melia Hotel）` |
| 74 | `locations` +1、`organizations` −1 | `民族团结与和平中心` 改归地点 |
| 75 | 电头补括注 | `5月6日` → `5月6日（2025-05-06）` |

> 记录 2 与记录 5 **无需改动**：前者本未收录该桥，后者中心已在 `locations`。

### 6.3 未改动但已核的边界项

- **泛称会场不立条**：记录 70 `Meeting Hall 1 of the regional government`（无专名，仅方位描述）、记录 63 `regional government`（会场仅写“regional government”未具名）——按“非具名场所不收入”保持不立条
- **具名编号厅**：记录 39 `第5号会议厅`、记录 1 `总统府接待厅`、记录 40/50 `总统府会客厅`、记录 17 `泰缅友谊大桥`、记录 49 `卡莱-达武公路`、记录 35 `曼德勒－密支那公路`——均为直接事发地，保留
- **园区类**：记录 68 `KK园区`、`亚太新城`——清剿行动的发生地，保留
- **未成立实体**：记录 76 `德昂邦`（拟设行政区）仍不入 `locations`
- **词表外事件概念**：不受本次口径影响，仍见各条备注与 §2.4 第 1 条

### 6.4 复核结果

- JSON：**76 条**，UTF-8 无 BOM、纯 LF、2 空格缩进，机检（键名/词表/重复/括号）全部通过
- 缺年份日期：中文 **0 处遗漏**（仅剩区间第二端与原文自带括注两类，均已带 ISO 或在同一区间内）、英文 **0 处遗漏**
- 说明文档：§2 已改写为「你的裁决」分区（§2.1 实体与地点 / §2.2 时间 / §2.3 事件与文本 / §2.4 仍待裁决 / §2.5 工程设施逐案），并同步更新记录 17、73、74 备注