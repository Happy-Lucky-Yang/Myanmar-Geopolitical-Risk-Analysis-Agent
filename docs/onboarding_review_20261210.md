# 新手引导我看了一下（2026-12-10）

老高：

我用演示账号在 `https://www.myanmargeo.com` 上把引导从头到尾走了一遍，每个界面都截了图，也顺手登录对比了几个账号。先说结论：非常牛逼，每条都在讲口径和边界——"共现不等于合作或冲突""灰色区域是无有效观测，不是零风险""知识图谱种子是演示域"，这几句我对着代码逐条核过，八节点行为体网络、五类一级菜单、状态灯只代表 Web 连通，全都对得上，没有把没上线的东西说成已经上线。

问题都在触发和记忆的逻辑上，不在文案上。下面按我觉得的轻重排一下，都是能改的小改动。

## 一个得先处理的事：代码没进仓库

线上 `/login` 和 `/dashboard` 都注入了 `static/js/onboarding.js?v=tour-2`（22,179 字节），但仓库里 `templates/`、`static/` 下 `git grep onboarding` 是零命中，`_nav.html`、`login.html` 的改动估计也是直接在部署机上改的。

我猜是赶着上线没来得及回传。不过这样有两个麻烦：一是没法评审、也没法进 `tests/test_product_browser.py` 那套浏览器测试；二是从 main 部署会直接把这份引导覆盖掉**。

引导里引用了 12 个 DOM 选择器（`.view-options-panel`、`.filter-help-panel`、`#home-risk-link`、`#layer-panel`、`.more-actions` 这些），我逐个查过，现在在仓库里都真实存在，很好。但前端一改它们就会静默失效，所以回传的时候能不能顺手加一条契约测试：断言每个 `sel` 在它配的 `paths` 页面上至少命中一次。

## 主要问题：有三类讲解实际上永远不会出现

我登录后落在 `/dashboard`，走下来的过程是这样：

1. 「导航与全局状态」两步讲完，右下角弹出询问卡，写的是"**本页还有 4 类功能可以了解：筛选条件、口径与边界、风险摘要的读法、更多操作与导出**"。
2. 我点"继续了解"，结果直接跳到「风险摘要的读法」。**"筛选条件"和"口径与边界"没出现，也没任何提示。**
3. 讲完风险摘要，询问卡说"本页还有 1 类：更多操作与导出"，我点下去，卡片消失了，**这类也没讲**。
4. 后面我去 `/map`、`/trend`、`/workspace`——这三页其实是有 `.view-options-panel`、`.filter-help`、`.more-actions` 的——**但这三类再也没弹出来过**，因为 `localStorage` 里已经写上了 `mmr-guide-seen:filters`、`mmr-guide-seen:filter-help`、`mmr-guide-seen:more-actions`。

原因在 `onboarding.js` 两处，逻辑本身没毛病，就是个边界情况没区分开：

```js
// L483-492 nextCategory()：目标不存在 → markSeen 后跳过
if (!steps.length) { markSeen(category.key); continue; }
// L545 boot()：queue 只按 paths 过滤，没按"本页到底有没有这个元素"过滤
queue = CATEGORIES.filter(cat => !seen(cat.key) && onPath(location.pathname)(cat.paths, true));
```

"这页没有这个元素"和"用户已经看过讲解"是两件事，现在被记成了同一件。询问卡那边也是同一个来源——`showPrompt()`（L461-481）直接用了没过滤的 `queue.length` 和 labels，所以才会说 4 类、实际只有 1 类能讲。

改起来我觉得就两行：

```js
// 队列只留本页真有锚点的类别，计数和文案自然跟着对
queue = CATEGORIES.filter(c => !seen(c.key) && onPath(location.pathname)(c.paths, true) && collect(c).length);
// 无锚点时不要 markSeen，跳过就行
if (!steps.length) return nextCategory();
```

如果你确实想保留"目标不存在就当不适用"的语义，那把键改成 `mmr-guide-seen:<path>:<key>`，让"每类只讲一次"从全站收敛成"每页每类一次"，效果也一样。

## 换账号就失效，以及那个点了没反应的按钮

`DEMO_USERS` 是硬编码的三个用户名（L17），`boot()` 在 L536 用它做闸门——这个设计我理解，正式用户不该被引导打扰。但有两个副作用：

- `mountReplay()` 在 L533，**排在闸门判定之前**，所以 `/guide` 上那张"新手指引 / 重新播放全部指引"卡片对所有账号都会渲染。我拿 `team02` 点了一下，它跳到 `/dashboard`，然后什么都没发生。这个按钮对非演示账号是个明确的空承诺，容易让人觉得"是不是我操作错了"。
- `KEY_SEEN` 是 `'mmr-guide-seen:'`（L18），不带用户名，存在浏览器 `localStorage` 里。**同一台电脑换第二个演示账号，就完全不会再触发引导。** 如果评审时几位老师共用一台机器依次登 `demo_tour_01/02/03`，只有第一位有体验。

两个小改：`mountReplay()` 挪到 `isDemoSession()` 之后（或者干脆对所有账号都放开，用 `seen` 标记区分谁还没看过，这样正式用户也能受益）；键名加个用户名前缀 `KEY_SEEN + username + ':' + key`。另外触发条件如果以后要加账号，改成服务端下发个标记（`/api/session` 里带 `show_tour`，或按 `role == 'reader'` 判）会比改前端省事。

## 一个显示上的小问题

`/map` 第一步"图层开关在这里"：高亮框是 601×586 @(643,106)，卡片落在 x=729 y=580 高 196，正好压住高亮区的下边缘，**"省级行政界""国界"两个复选框被盖住了**（截图 `logs/_tour_map_00.png`）。

`place()`（L348-373）现在是"下方 → 上方 → 贴底"三级，没考虑目标本身特别高、卡片怎么放都会落在目标内部的情况。加个分支就行：目标高度超过视口一半时，卡片贴到左右边缘去；或者让高亮框只框 `#layer-panel` 的 summary，别框整个面板。

## 覆盖面

七个类别里带 `paths` 的只有三个（`/dashboard`、`/map`、`/graph`），其余四类是全站通用。所以 `/trend`、`/spatial`、`/remote-sensing`、`/workspace`、`/literature`、`/analysis/risk`、`/research/*` 都没有专属讲解。

我有点犹豫要不要提这个——因为按 12-09 那次说的口径，最容易被误读的恰恰是前三个：趋势页的"至少 14 个有效日且 80% 覆盖才外推"、空间统计的"显著性不能证明跨境传播因果"、遥感页现在开关是关的会显示"暂不可用"。如果只补三页，我建议就补这三个，文案可以直接抄 `templates/guide.html` 里现成的 `meaning / method / boundary` 三元组，省得两边口径漂。

## 文案里只有一句我想跟你确认

"四个条件……改动后会自动重新读取，**不需要另点确认按钮**"——这句本身没错，但 `/map`、`/graph`、`/research` 页上那个「重新读取」按钮做得挺显眼的（`map.html` L20、`graph.html` L24、`research.html` L16），用户看到按钮又会犹豫"是不是不点就不刷新"。要不要在后面补半句"旁边那个是手动兜底，一般不用点"。其他文案我没挑出毛病。

## 顺带看到的线上情况（不全是引导的事）

- `/api/product/status` 实测 11 项开关全是 `false`，`/api/literature` 和 `/api/workspace/conversations` 都返回 503（提示要 `ENABLE_LITERATURE` / `ENABLE_WORKSPACE`），页面近乎空白，但导航里"文献中心""个人工作区"的入口照常露着。要么开开关，要么照 `risk_panels.js` 的做法先读 status 再决定渲不渲染入口。顺带说一句，引导里"更多操作与导出"指的 `.more-actions` 只在 `/workspace`（现在 503）和 `/trend` 上有，会把人带到打不开的页面。
- 首页现在是"截止日无有效风险观测"，日风险观测 6/30 个业务日，有效指标权重 55.0%，采集成功 2/8 个来源，`/dashboard/data` 里有 `Irrawaddy 列表页请求失败`。这是服务器直连境外源受限的已知问题，不是你的锅，但演示前得把业务日补到截止日，不然主指标是个破折号。
- 账号这边跟之前说的有点对不上：`team02` 实际角色是 `analyst` 不是管理员；`mmr_admin` 我用带问号和不带问号两种写法都登不进去，你确认下这个账号建了没、是不是 active；`demo_tour_01` 角色也是 `analyst`，也就是演示账号能触发分析、共享、预警确认这些写操作，外部人员用的话建议降到 `reader`。
- 入口方面：`https://www.myanmargeo.com` 是正式 CA 证书（不带 `-k` 也 200），http 和裸域名都正确强跳，很好。但 `https://124.221.193.250` 在我这台机器上 TLS 握手直接失败，对外别发这个 IP 地址。

## 我这边做的事

- 根目录那个 `mmr-tour-accounts-20261207.json`（3 组明文口令，之前既没被 git 跟踪也没被忽略）我移到 `private/accounts/` 了，`private/` 是被忽略的，根目录不留副本。顺手在 `.gitignore` 加了 `*accounts*.json`、`*credentials*.json` 之类兜底，免得下次又落回根目录。
- 所有取证截图和 JSON 留在 `logs/`（也被忽略）：`_online_tour.json`、`_tour_probe.txt`、`_online_check.json`、`_tour_dash_*.png`、`_tour_map_*.png`、`_tour_graph_*.png`，你要看哪一步直接翻。
- 本文不含任何口令，可以放心提交；本轮改动我都没提交 git。

## 如果按顺序改，我建议

1. 先把 `onboarding.js` 和两个模板的改动回传入库，配一条选择器契约测试；
2. 队列加 `collect(cat).length` 过滤、去掉无锚点时的 `markSeen`（这一步收益最大）；
3. `mountReplay()` 挪到闸门之后，`KEY_SEEN` 加用户名前缀；
4. `place()` 加"目标过大时卡片贴边"分支；
5. 补 `trend` / `spatial` / `remote-sensing` 三类；
6. 和部署那边确认 `ENABLE_LITERATURE` / `ENABLE_WORKSPACE` 到底开不开，不开就把入口藏掉。

前三条改完，引导的完成度就很高了。有哪个判断你觉得不对，直接忽略。
