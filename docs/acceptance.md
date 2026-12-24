# 验收与交付状态

## 首页重构Spec验收（最新记录）
本节只验收首页信息架构、二级能力承接、只读展示及浏览器交互；下文旧测试数字为历史记录。未修改风险公式、原始数据、功能开关、团队署名或Spec本身，未部署共享业务库。全量回归466通过／16跳过（482 collected, 488.02s）；最后的首屏间距与地图状态条避让调整后再跑32项首页／地图／趋势浏览器专项，全部通过，重新生成真实多尺寸截图。

| Spec章节与要求 | 当前实现 | 证明方式与结果 |
|---|---|---|
| §1—2：四类首屏，不挂高级控件 | `dashboard.html`仅风险、数据、地图、三条事件；不加载AI／九指标／研究抽屉脚本 | `test_home_does_not_mount_advanced_controls`；真实浏览器只发快照、来源状态和地图GET |
| §3：四组顶部导航＋当前组二级导航 | `_nav.html`包含16个页面入口；根路由保留文本分析，品牌回全国首页 | 全页路由测试、`test_method_parameters_readonly_and_sidebar_navigation_history`；前进／后退保持菜单高亮 |
| §3：未启用／权限／参数只读 | `research.html`、`modelPermission`、`method_context`保留原有服务端权限；未授权生成禁用 | reader／analyst／admin夹具测试及共享守卫测试；不把夹具当真实PostgreSQL联调 |
| §4：桌面两行7∶5、手机单列 | `shell.css`12列布局、208／72px侧栏、菜单抽屉；真实边界纹理只在页眉右侧18% | 1440×900、1280×800测四卡底部在视口内；1279／1023／767断点和390手机无横溢 |
| §5.1：分数／日期／相邻同版变化 | `sameRiskBasis`校验算法、来源、有效权重和基准；无当前观测显示—，旧值灰显 | 缺日、算法／口径不一致、过期和低样本测试；异常截图保留质量说明 |
| §5.2：简化地图与边界说明 | `generate_home_map`只填色＋国界，不计算KDE；省名／烈度／样本提示，灰色缺测 | compact地图、键盘聚焦／Enter弹窗、无数据与底图降级测试；首页与地图修订相同 |
| §5.3：关键事件稳定排序与证据边界 | 同一快照按日期、规则烈度、ID选最多3条；按来源＋ID定位；转载不自动互证 | 排序／上限与`test_event_navigation_locates_exact_source_and_id`，不用历史参考库补位 |
| §5.4：日覆盖／有效权重／采集分别显示 | 来源接口公开在用总数；无运行记录不伪造成功；注明全局运行时间 | `test_source_manifest_counts_unrun_sources_without_faking_success`，零新增保持成功语义 |
| §6：按钮分级、费用可见 | 首页一主操作三文字详情；二级高级筛选／更多操作／模型设置默认收起 | DOM和浏览器测试；DeepSeek设置收起仍显示可能收费，生成结果显示实际模型／规则降级 |
| §7：所有旧模块有去向 | 指标／预警／诊断／日记录→指标页；AI→风险解读；位势／局部统计→空间；多模态→多源；历史→资料 | `verify_home_layout.py`逐页读取15个二级页面；既有地图／趋势／图谱／工作区／文献功能回归 |
| §8：固定全国30日、旧查询跳转、同修订只读 | 首页不继承筛选；旧查询进入明细；地图409拒绝混版；序号防旧响应覆盖 | 查询重定向、修订冲突／重读、响应乱序、模块失败互不清空测试 |
| §9：可读、标点、触达、键盘 | 雾白玉青；正文对比度至少4.5∶1；—占位；控制至少44px；弹窗焦点循环和返回 | 对比度测试、Tab循环、Esc及焦点恢复，真实PNG截图；地图缩放与弹窗控件验证 |
| §10：兼容实现、无空DOM绑定 | 旧路由／API保留，研究脚本按view加载本页能力；更新静态资源版本 | 页面零JavaScript异常、全量回归；算法／调度／环境配置无diff |
| §11—12：端到端验收 | 离线合成状态＋已保存真实观测分开核验 | 证据清单位于`logs/home-redesign/acceptance.json`；Spec SHA-256为`be69d0a3a9995f5d69c3acb1797e38f9b35d657bd6ac2e674e46ee6edcb9524a` |

复跑命令：
```powershell
.\venv312\Scripts\python.exe -m pytest -q -p no:cacheprovider
.\venv312\Scripts\python.exe scripts\verify_home_layout.py http://127.0.0.1:5001
```
- PNG：`homepage-1440.png`／`homepage-1280.png`／`homepage-390.png`、`mobile-menu.png`、`page-01.png`至`page-15.png`，均在`logs/home-redesign`；加载、低样本、缺测、过期、部分输入和模块失败截图在`states/`，图中明确标为合成夹具。
- 真实页面只读核验没有调用收费模型或爬虫；AI成功／规则降级通过拦截响应验证，不声称本轮供应商模型实测。
- 页眉SVG由本地GADM 4.1省界生成，沿用GADM学术／非商业许可和来源归属（https://gadm.org/license.html）；不是外购图片，不是风险图层，不能据此授权商业分发。字体沿用系统字体，无新外部依赖。
- 真实数据不足仍如实显示，不因页面重构把完整九指标、月度多源相关或云端多人能力标成已验收。15项数据库相关跳过仍为外部验收条件，不影响本Spec的未启用状态设计。

## 一键复跑

```bash
python -m pytest -q
python scripts/check_environment.py
python scripts/evaluate_acceptance.py --ner-gold data/static/ner_annotations/ner_gold_batch1.json
```

pytest 只使用 `DATA_ROOT` 临时目录、不存在的 `ENV_FILE` 与默认禁网夹具；`postgis` 标记的用例要求显式提供
专用 `*_test` 测试库，缺少时按 skip 处理，不能用 SQLite 顶替。浏览器用例复用已安装的 Edge，
页面与网络请求全部由 Playwright 拦截，不下载浏览器、不出网。`pytest.ini` 将采集范围限定为 `tests/`
（排除随项目分发的 `py312` 运行时与 `venv312`），本轮 `python -m pytest -q` 收集 **482 个用例**，
最新复跑 **466 通过、16 跳过、12 条警告（488.02秒）**。16项跳过均为未配置独立PostGIS测试实例，
其中2项为本轮新增多源面板事务/迁移测试；不能算集成通过。结果文件为 gitignored 的 `logs/risk4-final.xml`。
不再误采 `idlelib` / `site-packages` 第三方测试而报 collection error。

### 测试基线更新（2026-12-17，venv312 全量）

上面 482/466 是 12 月首页重构那一轮的记录，按原样保留不回写。本轮
`python -m pytest -q` 收集 **632 个用例**，**616 通过、16 跳过、20 条警告（326.49 秒）**。
16 项跳过仍为 15 项缺独立 PostGIS 测试库 + 1 项 Windows 符号链接限制，不能算集成通过。
本轮新增 17 项：`tests/test_viirs_compare.py` 夜光×冲突档案口径 7 项（含跨卫星分段）、
`tests/test_upgrade_round.py` 贸易数据溯源 2 项、`tests/test_data_contract.py` 零宽字符清洗 1 项、
`tests/test_product_browser.py` 遥感页 1024~1279 宽视口无横向滚动 1 项、
`tests/test_weight_sensitivity.py` 权重表自洽/扰动可复现/门槛判定 6 项。
同轮把 `test_product_browser.py` 里 4 处裸写的溢出断言迁到已有的
`assert_no_horizontal_overflow()` 有界等待 helper（阈值未变，仍会报出实际 sw/vw）。

### 测试基线更新（2026-12-24，venv312 全量 + 独立 PostGIS 测试库）

`python -m pytest -q` **667 通过、1 跳过、0 失败（767.24 秒）**。
本轮新增测试：逐日外部观测接线 6、系统自检 3、启动配置校验 8、流水线报告阶段 2、
报告研判契约 1、别名单篇形态门槛 1、事件库档案语义 1、预警夹具改用版本常量。

同轮落地（见 `docs/代码审计与升级记录_20261224.md`）：
- 正式日风险升 **risk-v2.1**：按业务日接入 GDELT 派生烈度（derived），覆盖 0.55→0.65；
  夜光/难民仍如实缺测；结果带 `external_inputs` 逐维质量/来源/节奏。
- 新增 `/api/system/selfcheck` 与仪表盘展示；非 demo 流水线产完整结构化 HTML 报告；
  启动配置校验；删 8 个死实现；纠正事件库"自动修剪"误导注释（实为档案不修剪）。

### 测试基线更新（2026-12-23，venv312 全量 + 独立 PostGIS 测试库）

`python -m pytest -q` 收集 **646 个用例**，**645 通过、1 跳过、0 失败（819.27 秒）**。
本轮起了一个**专用 PostGIS 测试容器**（postgis/postgis:16-3.5，独立端口 55432、
独立 `mmr_geo_test` 库，不碰生产 compose），原先跳过的 **15 项 PostGIS 集成测试全部通过**；
仅剩 1 项 Windows 符号链接限制跳过。测试库连接需显式提供
`POSTGIS_TEST_URL` + `POSTGIS_TEST_CONFIRM`，未提供时仍按 skip 处理、不算集成通过。

> 12-24 补充：变量写了但实例连不上（Docker 未启动、端口没监听）以前会报 **error**，
> 在没起容器的机器上看起来像系统坏了。现在这类环境缺失也按 skip 处理（并缓存一次结论，
> 避免 15 个用例各自等满连接超时）；但库名不以 `_test` 结尾或 `POSTGIS_TEST_CONFIRM`
> 不一致仍算配置错误 → fail，不被放宽。12-24 在容器关闭的条件下全量复跑：
> **655 通过 / 16 跳过 / 0 失败（795.78 秒）**，其中 15 项为 PostGIS 集成跳过。

### 测试基线更新（2026-12-18，venv312 全量）

`python -m pytest -q` 收集 **645 个用例**，**629 通过、16 跳过、20 条警告（435.11 秒）**。
跳过构成不变。本轮再新增 13 项：`tests/test_indicator_discriminant.py` 区分效度 4 项、
`tests/test_geocoder_levels.py` 同名跨层级不判歧义 4 项、`tests/test_wiring_hygiene.py`
接线卫生 4 项、`tests/test_entity_alias.py` 英文地名纠正实际依赖别名表 1 项。
同日实测指标区分效度 conflict_frequency vs sentiment_avg = Pearson -0.2566（n=270），
低于 0.80 高重叠警戒线；另三项指标（event_severity / nightlight_change / refugee_change）
逐日值全为 0，属覆盖缺口而非效度问题。

全站 GET 端点巡检（取 Flask url_map，不手写路径）：56 个 GET 端点全部响应正常，
仅 `/api/workspace/{briefings/latest,conversations,preferences}` 返回 503——
这是 `ENABLE_WORKSPACE` 默认关闭且无共享库时的设计行为，不是故障。
`/api/bilateral` 结构层已读到 `bilateral-trade-v2`；`/api/map/news_points?days=120`
为 300 点（L1 187 / L2 113），与 2026-12-16 的县级精度改造结果一致。

## 本轮多源升级验收
- `tests/test_risk_multisource.py`：ACLED类型/去重/死亡缺测、λ与μ未审定阻断、SE时段均值、OFAC按法律措施去重、SDN只核对当前对象、IDMC存量与流量分离、VIIRS同源同比、月年不补点、固定基准手算、来源版本冲突、受控OAuth刷新、主机/重定向/限流、CLI默认预演和目标确认。
- 租约回归验证reserve复用开始/提交前守卫及普通Web事务；来源事件候选不自动合并、同稿不算独立出处、输入版本变化使确认失效。
- `tests/test_product_browser.py`：隐藏导出及旧href清理，新面板默认折叠、GET只读、缺项不合成和1440/1024/390宽度无页面横向溢出。地图/趋势/仪表盘等既有浏览器回归通过。
- `tests/test_risk_postgis.py`：迁移、同源版本并发幂等、不可变面板及失租写入测试已写入，但本机没有独立测试库，这2项明确跳过。
- 未验收实际ACLED账户、真实IDMC文件、VIIRS原始/分区数据、完整OFAC法律措施历史、审定系数及基准。OFAC当前适配保留人工核验门槛，不以当前名单数量或抓取日期冒充新增措施。
- 正式旧日风险、risk-v3实验计算保持原口径；新增risk-v4月年度独立。新功能默认关闭，未改Dockerfile/Compose/deploy、未执行业务库迁移或历史重算。
- 此次测试数量包含旧基线，不与前次375/343等历史数字相加；通过结构/数学测试也不等于真实风险预测或事件真伪准确率。

## 本轮产品功能验收
- 文献中心与说明：`test_product_features.py` 验证分页无重叠、检索筛选、公开字段白名单、DOI与开放全文区别、危险链接拒绝及默认关闭状态。
- 新闻源：离线测试验证真实发布日期、缺日期待核验、专题入口去重、20篇上限、跨站重定向拒绝与限流退避。浏览器只读核验 UN News 一篇真实报道的正文选择器、两个日期字段及 robots；未采集生产数据。
- AI：验证自动触发覆盖门槛、混版／过期／权重不一致拒绝、引用和数值约束、上下文上限、最多一次格式修复、超时及无证据降级。同稿转载按正文标识去重。输出仍需人工核验，结构校验不等于事实正确率。
- 工作区：HTTP桩测试验证未登录、CSRF、reader角色、伪造身份、管理员越权及导出no-store；不把桩测试当成真实数据库隔离证明。
- 真实离线浏览器：新页面分页、详情、空态、失败、响应乱序和390px布局；工作区评价／撤回、切换账号清除历史与用户信息。旧地图、趋势、综合态势等既有浏览器回归通过。
- `0004_workspace` 增量迁移、预算／幂等、后台权限复核与删除清理已编写；真实数据库与worker联跑待下节所列环境确认。功能开关默认关闭，未执行共享上线。
- 正式风险仍为 **risk-v2**，**risk-v3 为独立实验代理**。本轮不修改指标体系，不重算真实历史；终稿差异详见 `docs/upgrade_v3.md` 对标矩阵。

## 已完成并有自动化保护

- 时间与数据契约：Asia/Yangon 连续日历窗口、真实 0 与缺测 null 分离、`live / existing / manual / demo /
  legacy` 数据域、缺日不补零、覆盖率与算法版本随查询返回。
- 缺陷修复：地图瓦降级顺序、图例区分“低风险 / 无数据 / 估算”、请求序号只让最新响应生效、
  年度观测在缺失月度时仍可展示原值与版本；LLM 主链与链式共用配置校验、超时、降级；缓存键包含
  提供商、模型、提示词与 schema 版本，失败不缓存；`app.py` 与 `pipeline.py` 分离正式日指标、
  用户分析和 demo。
- 存储：SQLAlchemy 2 + psycopg 3 + Alembic；文件后端保持本地默认；PostgreSQL 失败绝不悄悄回写 JSON；
  `import_data.py` 默认 dry-run，`apply` 需要 `IMPORT_DATABASE_URL` 与精确库名确认，逐批次事务与
  `import_items` 幂等；`read_frozen` 检测文件读取期间变动，风险记录保留原 `analysis_runs` 与首次
  `file_mtime`；`verify_directory` 比对 payload 与 typed 字段，0 与 0.0 不再伪冲突，旧观测类型化字段
  仍为 legacy 时拒绝冒充升级。
- 运维：`scripts/database_ops.py` 四个动作默认预演，apply 需要 `DATABASE_TOOL_URL` 与 `--confirm-database`；
  产物只能写入授权根目录下全新单层目录，拒绝链接与越界；`pg_dump` 与摘要共享 `pg_export_snapshot`；
  备份清单校验 SHA-256；恢复仅面向以 `_test` 结尾且 public 无非扩展业务对象的隔离库；主进程继承到
  `PGHOSTADDR / PGSERVICE / PGOPTIONS` 时直接拒绝；子进程错误仅上报异常类型，不泄露连接串。
- 多人任务：数据库 `JobQueue` 行锁领取、`clock_timestamp` 心跳、租约令牌隔离；`write_transaction`
  开始与提交前双重检查；worker 失租时既不 `queue.finish` 也不写业务；重试命中同一 `job_id`
  直接返回首次 `analysis_runs` 快照，避免 `jobs.result` 与 `analysis_runs` 漂移；采集器 postgres
  模式不推进文件去重清单、不覆盖共享缓存、`source_runs` 健康通过数据库共享；日志与告警只写异常
  类型，不写入用户私密文本或供应商回显。
- 前端四页保留兼容路由，新增统一时间/区域/来源筛选；综合态势首屏显示真实事件、样本量、来源与
  定位方法；对话页分为“结论摘要—证据—不确定性—技术详情”。
- risk-v3 九指标代理与智能计算四模块（既有算法断言，不代表正式日系列已贯通或终稿全部对齐）：`geo_indicators` 派生指标带
  `observed/derived/missing` 质量标记、缺测不补零（`tests/test_geo_indicators.py`）；地缘位势战略中心权重
  3:2:1 归一、权重和为 1（`tests/test_geo_potential.py`）；空间权重矩阵行标准化、全局 Moran's I 逆序不变、
  LISA 四分类、Getis-Ord Gi* 冷热点（`tests/test_spatial_multimodal.py`）；Shapley 三恒等式（ΣC=1 / ΣwΔZ=ΔR /
  Σφ=R）、归因文本禁因果动词、risk-v3 端到端（`tests/test_diagnostic_contracts.py`）；行为体网络 8 节点/
  边权区间/无自环/模块度区间（`tests/test_actor_network.py`）。
- 文献知识库一期（`tests/test_knowledge_base.py`，18 用例）：stdlib 解析 xlsx 带 DTD/实体防护（拒绝
  `<!DOCTYPE`/`<!ENTITY`）、19 列规范化、脏主题清洗、主题→四模块/九指标映射、字段加权检索与 facet 过滤、
  源表缺失优雅降级、4 个 `/api/knowledge_base/*` 端点。源表属团队私密资料**不入库**，派生索引缓存落
  gitignored 的 `DATA_ROOT/knowledge_base`；路径经 `.env` 的 `KB_SOURCE_XLSX` 提供，不写死进开源 `config.yaml`。

## 已重跑的真实基线（不代表效果通过）

- NER 批次 1 共 60 条中文金标准（无 `event_group_id`）：词典回退后端下
  micro-F1 = 0.494（P = 0.770 / R = 0.363，TP 255 / FP 76 / FN 447），
  按实体类型 F1：locations 0.571、organizations 0.242、persons 0.286、events 0.757；
  报告 `evaluation_version = nlp-eval-v2`，`status = not_accepted`。
- 本轮词典按“通用领域地名表（邻国 / 主要城市 / 常见机构 / 历史领导人）”扩充：仅纳入任何缅甸地缘
  系统都应具备的通用地理常识，未抄入金标准的复合标签（带斜杠/括号的机构全称）或文章专属人名，
  persons 精确率保持 1.000（无人名过拟合）。相较扩充前基线 micro-F1 0.427（P 0.780 / R 0.293）,
  召回率提升 0.070、F1 提升 0.067。扩充后批次 1 已属“被词典参考过的校准基线”，只能用于回归对比,
  不再代表独立泛化效果；正式 ≥70% 验收仍需未参与调参、含 ≥5 个人工事件组且 ≥50 条不同正文的
  batch2 独立留出集。召回上限取决于统计 NER 后端。本轮经用户批准已实证比较三种中文后端：
  ① LAC/paddle 在 py3.12+Windows 不可行（LAC 仅 2.1.2、需 paddle2 的 `fluid`；paddle 2.6.2 无 cp312 Win 轮子致 `libpaddle.pyd` 缺失；paddle 3.0 有 cp312 轮子但删除 `fluid`）；
  ② 通用 jieba 词性标注 micro-F1 0.421（P 0.416，过度标注），仅作词典零命中兜底亦净增 34 FP / 0 TP（整体降到 0.478）；
  ③ 领域 gazetteer 词典 0.494（P 0.770）最优。据此定 gazetteer 为默认中文回退终点，jieba 降级为 `NERExtractor(jieba_fallback=True)` 显式 opt-in。
  正式 ≥70% 召回仍需兼容环境（py3.10/Linux）恢复 LAC 或接入云端中文 NER。
- **与上一口径不可直接对比（2026-12-11 重测）**：上述 0.494 是「60 条纯中文金标准」的分；
  队友重做的批次1 实际为 **76 条（38 中文稿 + 38 英文稿）**，且比对覆盖四个实体字段。
  同一份 76 条在当前代码上的实测阶梯（`logs/_b1_reeval.txt`，走真实代码路径）：
  接入中英别名归一与英文事件词表 15→21 前 **0.1493** → **0.3090**；
  再无监督角色词典与比对层形式修正（排版撇号、前导冠词）**0.3200**；
  剔除别名表的标注正文污染后回落至 **0.3164**（groups 205→186，那 0.0036 原本就是水分）；
  再加中文运行时构词规则（机构后缀 + 吴/杜人名）到 **0.3396**；
  英文侧形式治理（仅剥结尾所有格、别名表声明字段反向纠正 spaCy 类别错配、
  单字通用词过滤）到 **0.3525**（TP 391→405，属真命中而非删预测）；
  将已人工核查的 gazetteer 译名注入 NER（不再依赖手抄小表）到 **0.3546**。
  分项：中文稿 0.5839（P 0.715 / R 0.494）、英文稿 0.2381；按字段 events 0.707、
  locations 0.344、organizations 0.262、persons 0.234。
  两个数字差异来自**样本范围与匹配口径不同**，不是性能回归。批次1 已被用于上述词典与词表校准，
  正式定位为**校准集**（封存见 `scripts/seal_holdout.py`），不得再充当泛化证据。
  调优已主动收手：校准集仅 76 条，继续调参就是过拟合；en 侧天花板受限于
  中文↔拉丁转写资源缺失（已实测证伪“挖更多括注对”这条路，见 `logs/_alias_coverage.txt`）。
  同理拒绝对 tp=0 的抽取桶做删除：`organizations/other`、`locations/has_lowercase` 等桶
  里装的是正确抽取，删了只会抬高精确率而使系统变哑。
- 情感 `tests/fixtures/sentiment_gold.json` 30 条中英基线：一致率 0.700，`status = baseline_only`，
  仅证明固定夹具未回归，不声明真实改善。
- `scripts/evaluate_acceptance.py` 默认 `--ner-split baseline`，只有具备人工事件分组、留出至少 50 条不同正文且没有运行错误时才会给出 `holdout_measured`；报告包含数据、代码、包版本、后端与分区指纹，控制台省略失败正文；输出文件禁止覆盖，只允许写入全新路径。
- 爬虫验收当天将 `config.yaml` 的 `storage.format` 设为 `csv`，确认 CSV 中至少 20 条有效新闻且字段齐全；默认 JSON 仅用于日常缓存。清洗结果中标题与正文不得同时为空，日期统一为 `YYYY-MM-DD`。

## 仍待外部条件验收

- 个人工作区：需部署负责人提供 `POSTGIS_TEST_URL`（库名以 `_test` 结尾）并设置匹配的 `POSTGIS_TEST_CONFIRM`；每次测试独立schema。验收迁移、A/B所有权、并发幂等、每日额度、删除后不能绕过额度、自动冷却及停用账号任务复核。当前4项工作区集成测试明确跳过。
- 真实模型与公共自动报告：未调用收费模型或启动生产worker；模型配置、队列执行、额度及证据质量须在获准环境联调。
- 真实 PostGIS 16 + 3.5：空间索引 / `ST_IsValid` / GiST、并发 `claim` 与租约恢复、导入中断续跑、
  每日备份与 14 份保留策略、隔离库恢复、角色与共享读写。测试实例由运维提供，SQLite 不可替代。
- 中英别名归一与留出集 NER 效果比较：需要至少 5 个人工事件组和未参与词典调参的独立留出。
  进尺（2026-12-11）：批次2 候选包已含 52 个事件组（含 4 个多文档组）、56 条不同正文，
  并按哈希登记为留出池；但**候选包本身无标注（entities 全空），划分仍会报错**，
  必须等返标后重跑 `seal_holdout.py seal` 才能得到真实留出集。
- Neo4j 知识图谱在线查询：`neo4j` 驱动 5.21 与 JDK 17（Microsoft OpenJDK 17.0.12）已就绪，种子 dry-run 与“禁用即优雅降级”已验证（34 实体 / 36 关系，未连接时 `/api/kg/*` 安全返回空、不伪造回填）；但本评测环境 `dist.neo4j.org` 返回 403 且无 docker，服务端二进制无法获取，真实图查询需在可下载网络或 Neo4j Desktop 下按 README 第 5.B 节激活后验证（此为环境限制，非代码缺陷）。
- 采集“无新文章 ≠ 失败”的显式健康语义、`source_runs` 与真实调度联跑。
- 10 并发查询压测：需真实部署环境记录耗时、失败率与硬件条件。
- Compose 构建、Gunicorn Web、独立 worker、Linux 部署与共享权限上线。
- 文件归档：可再生产物与散乱重复副本已清理、团队权威资料已移入仓库外私密目录（私密资料不入库）；其余过期文件归档需按类别再次确认后移动。
- 私密目录盘点：仓库只保存必要夹具与派生产物，详细清单留在授权目录，不复制到仓库。

## 变更与回退

- 现有工作树包含前几轮修复与用户改动，全部保留；不 `reset`、`stash`、覆盖回退或自动提交。
- 数据库默认 `storage.backend = file`；`postgres` 模式失败时抛错，不写文件。
- 未确认前不导入真实私密数据、不切主库、不安装系统软件、不启动真实调度器、不删除或移动业务资料。
- 归档脚本、Shapefile 整套、活动运行目录与增量水位在归档核验前不得凭文件名判定为无用。
