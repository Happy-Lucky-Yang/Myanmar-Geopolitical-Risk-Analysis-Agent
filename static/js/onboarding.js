/*!
 * 新手指引（分类别 · 每类只讲一次）
 *
 * 适用对象：演示账号 demo_tour_01 ~ demo_tour_03。
 * 触发规则：进入任一页面时，找出「本页存在、且尚未看过」的功能类别，逐个讲解。
 * 记忆规则：每类讲完或跳过后写入 localStorage，全站不再重复（「使用说明」页可重播）。
 *
 * 设计约束：
 * 1. 不新增任何依赖，纯原生 JS，随 _nav.html 注入到所有页面。
 * 2. 目标元素可能还没渲染（面板多为 fetch 后注入），因此带重试等待。
 * 3. 折叠面板需要先展开才能看到内容；展开状态在指引结束后恢复。
 * 4. 所有异常都吞掉，绝不影响业务功能。
 */
(() => {
  'use strict';

  const DEMO_USERS = ['demo_tour_01', 'demo_tour_02', 'demo_tour_03'];
  const KEY_SEEN = 'mmr-guide-seen:';
  const SS_PENDING = 'mmr-tour-pending';
  const SS_USER = 'mmr-tour-user';
  const Z_RING = 99998;
  const Z_CARD = 99999;

  /* ---------------- 登录页：只负责记住登录的演示账号 ---------------- */
  if (location.pathname === '/login') {
    const form = document.getElementById('login-form');
    if (!form) return;
    form.addEventListener('submit', () => {
      const input = document.getElementById('username');
      const name = input ? String(input.value || '').trim() : '';
      if (DEMO_USERS.indexOf(name) !== -1) {
        sessionStorage.setItem(SS_PENDING, name);
      } else {
        sessionStorage.removeItem(SS_PENDING);
        sessionStorage.removeItem(SS_USER);
      }
    });
    return;
  }

  /* ---------------- 分类别指引配置 ----------------
   * key     : 类别标识，同时作为「已看过」的存储键
   * label   : 类别名，出现在卡片顶部
   * paths   : 限定页面；不写表示全站
   * steps[] : sel 目标选择器 / title 标题 / body 说明 / reveal 需要先展开折叠面板
   */
  const CATEGORIES = [
    {
      key: 'nav',
      label: '导航与全局状态',
      steps: [
        {
          sel: '.nav-links',
          title: '一级菜单：五类功能',
          body: '把鼠标停在任一入口上，会展开它下面的二级页面。左边偏「看」——态势总览、时空分析；右边偏「做」——分析工作台、研究资料、帮助。'
        },
        {
          sel: '.nav-telemetry',
          title: '右上角的服务状态',
          body: '这里显示 Web 服务是否在线和 UTC 时间。灯变灰或时间停住，说明后端请求可能失败了，先别怀疑自己的操作。'
        }
      ]
    },
    {
      key: 'filters',
      label: '筛选条件',
      steps: [
        {
          sel: '.view-options-panel > summary',
          title: '这行字其实是折起来的筛选条',
          body: '「近30天 · 截至某日 · 缅甸全国 · 全部来源」不是静态标注，它就是当前生效的筛选条件。点一下会展开完整筛选面板。'
        },
        {
          sel: '.view-filters',
          title: '四个条件共同决定看到的数据',
          body: '时间窗口、截止业务日、区域代码、来源。改动后会自动重新读取；旁边那个「重新读取」是手动兜底，一般不用点。',
          reveal: true
        }
      ]
    },
    {
      key: 'filter-help',
      label: '口径与边界',
      steps: [
        {
          sel: '.filter-help > summary',
          title: '小加号里藏着口径说明',
          body: '点开这个「+」会解释 MMR、来源、时间窗口、数据域分别代表什么。指标数字看不懂时，先来这里对一下口径。'
        },
        {
          sel: '.filter-help-panel',
          title: '哪些能推断、哪些不能',
          body: '里面还有「查看各模块的含义与边界」，把六个模块各自的证据强度写清楚了。',
          reveal: true
        }
      ]
    },
    {
      key: 'risk-detail',
      label: '风险摘要的读法',
      paths: ['/dashboard'],
      steps: [
        {
          sel: '#home-risk-link',
          title: '首页只给摘要，细节在这里',
          body: '点「查看风险明细 →」进入指标页，能看到分项得分、时间序列和样本量。'
        },
        {
          sel: '#home-risk .home-note',
          title: '读数字前先读这一句',
          body: '风险指数不是发生概率；缺测也不代表低风险。这条几乎决定了所有结论的边界。'
        }
      ]
    },
    {
      key: 'map',
      label: '地图与图层',
      paths: ['/map'],
      steps: [
        {
          sel: '#layer-panel',
          title: '图层开关在这里',
          body: '这里能切换风险呈现方式（散点／填色／不渲染），叠加事件密度，开关行政界与国界。',
          reveal: true
        },
        {
          sel: '#map-container',
          title: '地图本身是可交互的',
          body: '拖动平移、滚轮缩放；点击某个省份会显示该省的样本与事件证据。灰色区域是无有效观测，不是零风险。'
        },
        {
          sel: '.map-toolbar .export-group',
          title: '导出跟随当前筛选',
          body: '导出的报告就是当前筛选条件下的快照；数据没加载成功时，链接会置灰不可点。',
          reveal: true
        }
      ]
    },
    {
      key: 'graph',
      label: '关系图谱',
      paths: ['/graph'],
      steps: [
        {
          sel: '#graph-view',
          title: '三种视图不是一回事',
          body: '「文章实体共现」来自正文中同时出现；「知识图谱种子」是演示域，只用来看结构；「国家行为体网络」是八个节点之间的有向关系。切换后会自动重绘。'
        },
        {
          sel: '#graph-chart',
          title: '信息藏在鼠标停留里',
          body: '把鼠标停在节点或连线上，会浮出关系卡：方向、事件类型、Goldstein 强度和事件数。不悬停的话，这些信息在图上完全看不见。'
        },
        {
          sel: 'aside details',
          title: '语义边界（必读）',
          body: '共现不等于合作或冲突；没有边也不证明现实中没有关系。这是图谱最容易被误读的地方。',
          reveal: true
        }
      ]
    },
    {
      key: 'more-actions',
      label: '更多操作与导出',
      steps: [
        {
          sel: '.more-actions > summary',
          title: '「更多操作」是折叠的',
          body: '重命名、删除会话、导出，都收在这里。它的标题右侧有一个向下的箭头，表示可以展开。'
        },
        {
          sel: '.more-actions .btn-group, .more-actions .export-group',
          title: '导出范围有边界',
          body: '个人工作区只导出你自己的会话；趋势与报告页导出的是当前筛选快照。',
          reveal: true
        }
      ]
    },
    {
      key: 'trend',
      label: '趋势与外推的边界',
      paths: ['/trend'],
      steps: [
        {
          sel: '#trend-chart',
          title: '灰块是缺测，不是零风险',
          body: '连续日历里没有观测的日子留空，不会用旧值或零值补齐。所以曲线断开、出现灰块，是采集缺口，不代表风险消失。'
        },
        {
          sel: '#forecast-area',
          title: '什么时候才给「预测」',
          body: '至少 14 个有效日、覆盖率 80% 以上才做外推；不满足就只显示历史，不给你一条编出来的线。'
        }
      ]
    },
    {
      key: 'spatial',
      label: '空间统计的读法',
      paths: ['/spatial'],
      steps: [
        {
          sel: '#autocorr-body',
          title: 'Moran’s I 只说明「有没有聚集」',
          body: '这是描述性空间相关：高值挨着高值就叫聚集。它不解释原因；样本不足时，也不能反过来认定「不存在聚集」。'
        },
        {
          sel: '#spatial-detail',
          title: '局部显著的边界',
          body: 'LISA 与 Gi* 给出局部热点的统计显著性，但显著性不能证明跨境传播的因果，只能当作下一步核查的线索。'
        }
      ]
    },
    {
      key: 'remote-sensing',
      label: '遥感影像',
      paths: ['/remote-sensing'],
      steps: [
        {
          sel: '#rs-month',
          title: '先选月份再渲染',
          body: '按月份读取 VIIRS 夜光影像。模块开关关闭时这里会显示「暂不可用」、按钮也是禁用的，那不是你的操作问题。'
        },
        {
          sel: '#rs-image-box',
          title: '亮像元不等于经济活动',
          body: '亮像元是夜间灯光强度，覆盖率是有效观测像元的占比。它只能当代理指标，不能直接当作人口或产出。'
        }
      ]
    }
  ];

  /* ---------------- 基础工具 ----------------
   * 「已看过」按账号区分：键形如 mmr-guide-seen:<username>:<category>。
   * 同一台电脑换第二个演示账号，仍然会从头看到指引。
   */
  let currentUser = null;
  const seen = key => {
    if (!currentUser) return true;   // 身份未确认时一律视为已看，避免误写记录
    try { return localStorage.getItem(KEY_SEEN + currentUser + ':' + key) === '1'; } catch (e) { return false; }
  };
  const markSeen = key => {
    if (!currentUser) return;
    try { localStorage.setItem(KEY_SEEN + currentUser + ':' + key, '1'); } catch (e) { /* 隐私模式下忽略 */ }
  };
  const clearSeen = () => {
    try {
      Object.keys(localStorage)
        .filter(k => k.indexOf(KEY_SEEN) === 0)
        .filter(k => {
          const rest = k.slice(KEY_SEEN.length);
          // 只清当前账号的键，以及旧版不带用户名的键
          return !currentUser || rest.indexOf(currentUser + ':') === 0 || rest.indexOf(':') === -1;
        })
        .forEach(k => localStorage.removeItem(k));
    } catch (e) { /* ignore */ }
  };

  /* 演示账号每次登录都重来一遍：只清这个账号的「已看」记录，
     不碰其他账号，也不碰非演示账号的浏览器数据。 */
  const resetSeenFor = user => {
    try {
      const prefix = KEY_SEEN + user + ':';
      Object.keys(localStorage)
        .filter(k => k.indexOf(prefix) === 0)
        .forEach(k => localStorage.removeItem(k));
    } catch (e) { /* ignore */ }
  };

  const onPath = path => (inPath, fallback) => {
    if (!inPath || !inPath.length) return true;
    return inPath.indexOf(path) !== -1;
  };

  /* 收集类别内真实存在的步骤；目标还没渲染时等待重试 */
  function collect(category) {
    const steps = [];
    category.steps.forEach(step => {
      const el = document.querySelector(step.sel);
      if (el) steps.push(Object.assign({}, step, { $el: el }));
    });
    return steps;
  }

  function waitFor(predicate, timeout, interval) {
    return new Promise(resolve => {
      const started = Date.now();
      (function tick() {
        let value = null;
        try { value = predicate(); } catch (e) { value = null; }
        if (value) return resolve(value);
        if (Date.now() - started >= timeout) return resolve(null);
        setTimeout(tick, interval || 150);
      })();
    });
  }

  /* 展开目标外面所有收起的折叠面板：只展开最近一层不够，
     像 / 页的筛选条整块装在 details.context-details 里，外层不展开就会
     高亮到「看不见的元素」，看起来就是高亮框错位。 */
  const openedPanels = [];
  function revealStep(step) {
    if (!step || !step.$el) return false;
    const chain = [];
    let node = step.$el.parentElement;
    while (node && node !== document.body) {
      if (node.tagName === 'DETAILS' && !node.open) chain.push(node);
      node = node.parentElement;
    }
    if (!chain.length) return false;
    chain.reverse().forEach(d => {           // 由外向内开，父级开了子级才有布局
      if (openedPanels.indexOf(d) === -1) openedPanels.push(d);
      d.open = true;
    });
    /* 「筛选说明」浮层展开时要做横向夹取，而 toggle 事件是异步的；
       这里同步调一次，保证紧接着的可见性判断拿到的是夹取后的坐标。 */
    if (typeof window.mmrClampFilterHelpPanels === 'function') {
      try { window.mmrClampFilterHelpPanels(); } catch (e) { /* 夹取失败不影响指引 */ }
    }
    return true;
  }

  /* 目标是否真的能被指给用户看：尺寸为 0、被 CSS 隐藏、或横向溢出屏幕的，
     高亮框只会看起来错位，这时宁可不讲这一步。纵向溢出由 ensureVisible 滚动解决。 */
  function stepIsVisible(el) {
    if (!el || !el.isConnected) return false;
    const r = el.getBoundingClientRect();
    if (r.width < 8 || r.height < 8) return false;
    if (r.left < -1 || r.right > window.innerWidth + 1) return false;
    if (typeof el.checkVisibility === 'function') {
      try {
        if (!el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true })) return false;
      } catch (e) { /* 老内核不支持参数，忽略 */ }
    }
    return true;
  }

  function restorePanels() {
    while (openedPanels.length) {
      const d = openedPanels.pop();
      if (d && d.isConnected) d.open = false;
    }
  }

  /* ---------------- 样式 ---------------- */
  const CSS = `
    .mmr-guide-ring{position:fixed;z-index:${Z_RING};pointer-events:none;border:2px solid #087e72;
      border-radius:10px;box-shadow:0 0 0 9999px rgba(8,22,28,.55);transition:all .18s ease;display:none}
    .mmr-guide-card{position:fixed;z-index:${Z_CARD};width:min(430px,calc(100vw - 32px));
      max-height:calc(100vh - 48px);overflow:auto;
      padding:18px 20px;background:#fff;color:#1e3438;border-radius:14px;
      box-shadow:0 16px 44px rgba(0,0,0,.32);font:15px/1.65 system-ui,-apple-system,"Microsoft YaHei",sans-serif}
    .mmr-guide-card[role="dialog"]:focus{outline:none}
    .mmr-guide-meta{display:flex;justify-content:space-between;align-items:center;gap:12px;
      font-size:12px;color:#536b70;letter-spacing:.02em}
    .mmr-guide-meta b{color:#087e72;font-weight:600}
    .mmr-guide-card h2{font-size:18px;line-height:1.4;margin:8px 0 6px;font-weight:650}
    .mmr-guide-card p{margin:0 0 14px}
    .mmr-guide-actions{display:flex;gap:8px;justify-content:flex-end;align-items:center}
    .mmr-guide-card button{min-height:38px;padding:6px 14px;border:1px solid #087e72;border-radius:8px;
      background:#fff;color:#075d55;font-size:14px;cursor:pointer}
    .mmr-guide-card button:hover{background:#f2f8f7}
    .mmr-guide-card button[data-act="next"]{background:#087e72;color:#fff}
    .mmr-guide-card button[data-act="next"]:hover{background:#076a60}
    .mmr-guide-card button[disabled]{opacity:.4;cursor:default}
    .mmr-guide-card button[data-act="skip"]{border-color:transparent;color:#536b70;margin-right:auto}
    .mmr-guide-card button[data-act="skip"]:hover{background:#f4f6f6}
    .mmr-guide-prompt{position:fixed;z-index:${Z_CARD};right:20px;bottom:20px;width:min(360px,calc(100vw - 32px));
      padding:16px 18px;background:#0f2b31;color:#eaf4f2;border-radius:12px;
      box-shadow:0 16px 40px rgba(0,0,0,.3);font:14px/1.6 system-ui,-apple-system,"Microsoft YaHei",sans-serif}
    .mmr-guide-prompt p{margin:0 0 12px}
    .mmr-guide-prompt .mmr-guide-actions button{border-color:#3f8d84;background:transparent;color:#d9efec}
    .mmr-guide-prompt .mmr-guide-actions button[data-act="go"]{background:#e9cf91;border-color:#e9cf91;color:#233c4a}
    /* 补齐「裸 details」缺失的展开箭头：只作用在未自带箭头的折叠块上 */
    details.mmr-caret > summary{list-style:none}
    details.mmr-caret > summary::-webkit-details-marker{display:none}
    details.mmr-caret > summary::after{content:'';display:inline-block;width:7px;height:7px;
      border-right:1.5px solid currentColor;border-bottom:1.5px solid currentColor;
      transform:rotate(45deg);margin:-3px 2px 0 8px;flex-shrink:0}
    details.mmr-caret[open] > summary::after{transform:rotate(225deg);margin-top:2px}
    @media (prefers-reduced-motion: reduce){.mmr-guide-ring{transition:none}}
  `;

  /* 给没有自带箭头的折叠块补箭头 */
  const CARET_OWNED = '.more-actions,.model-settings,.research-filter,.map-toolbar,' +
    '.guide-item,.catalog-filters,.filter-help,.research-drawer,.context-details,.evidence-workflow';
  function addCarets() {
    document.querySelectorAll('details').forEach(d => {
      if (!d.matches(CARET_OWNED)) d.classList.add('mmr-caret');
    });
  }

  /* 样式与指引是否触发无关：箭头要在所有页面都生效 */
  let styleEl = null;
  function injectStyles() {
    if (styleEl && styleEl.isConnected) return styleEl;
    styleEl = document.createElement('style');
    styleEl.textContent = CSS;
    document.head.append(styleEl);
    return styleEl;
  }

  /* ---------------- 指引运行器 ---------------- */
  let ui = null;
  function buildUI() {
    if (ui) return ui;
    const style = injectStyles();
    const ring = document.createElement('div');
    ring.className = 'mmr-guide-ring';
    const card = document.createElement('section');
    card.className = 'mmr-guide-card';
    card.setAttribute('role', 'dialog');
    card.setAttribute('aria-modal', 'false');
    card.setAttribute('aria-label', '新手功能指引');
    card.tabIndex = -1;
    card.innerHTML =
      '<div class="mmr-guide-meta"><b class="mmr-guide-cat"></b><span class="mmr-guide-step"></span></div>' +
      '<h2></h2><p></p>' +
      '<div class="mmr-guide-actions">' +
      '<button type="button" data-act="skip">跳过此类</button>' +
      '<button type="button" data-act="back">上一步</button>' +
      '<button type="button" data-act="next">下一步</button>' +
      '</div>';
    document.body.append(ring, card);
    ui = { ring, card, style };
    return ui;
  }

  /* 目标在视口外先滚进来，否则高亮框和卡片都会落到屏幕外 */
  function ensureVisible(el) {
    const r = el.getBoundingClientRect();
    if (r.top >= 8 && r.bottom <= window.innerHeight - 8) return;
    try { el.scrollIntoView({ block: 'center', inline: 'nearest' }); }
    catch (e) { el.scrollIntoView(); }
  }

  function place(step) {
    const { ring, card } = ui;
    const el = step.$el;
    if (!el || !el.isConnected) { ring.style.display = 'none'; return; }
    const r = el.getBoundingClientRect();
    const pad = 5;
    const hidden = r.width === 0 && r.height === 0;
    if (hidden) {
      ring.style.display = 'none';
    } else {
      ring.style.display = 'block';
      ring.style.left = (r.left - pad) + 'px';
      ring.style.top = (r.top - pad) + 'px';
      ring.style.width = (r.width + pad * 2) + 'px';
      ring.style.height = (r.height + pad * 2) + 'px';
    }

    /* 卡片优先放在目标下方；下方空间不足则放上方；目标比视口还高时贴左右边缘 */
    card.style.visibility = 'hidden';
    card.style.display = 'block';
    const cw = card.offsetWidth;
    const ch = card.offsetHeight;
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const gap = 14;
    const clampLeft = v => Math.max(12, Math.min(v, vw - cw - 12));
    const clampTop = v => (ch > vh - 48 ? 12 : Math.max(12, Math.min(v, vh - ch - 12)));

    let left;
    let top;
    const tall = !hidden && r.height > vh * 0.55;
    const rightRoom = vw - r.right - gap - 12;
    const leftRoom = r.left - gap - 12;

    if (tall && rightRoom >= cw) {
      /* 上、下都会被高目标压住，改贴右侧；这张卡片就不会遮住面板内容 */
      left = r.right + gap;
      top = clampTop(r.top + 8);
    } else if (tall && leftRoom >= cw) {
      left = r.left - gap - cw;
      top = clampTop(r.top + 8);
    } else if (hidden) {
      left = clampLeft((vw - cw) / 2);
      top = clampTop(vh - ch - 24);
    } else {
      left = clampLeft(r.left + r.width / 2 - cw / 2);
      if (r.bottom + gap + ch <= vh - 12) top = r.bottom + gap;
      else if (r.top - gap - ch >= 12) top = r.top - gap - ch;
      else top = vh - ch - 24;
      top = clampTop(top);
    }

    card.style.left = Math.round(left) + 'px';
    card.style.top = Math.round(top) + 'px';
    card.style.visibility = 'visible';
  }

  let active = null;      // 当前类别状态
  let queue = [];         // 本页待讲类别
  let onKey = null;
  let sizeObserver = null; // 目标尺寸变化时（面板异步注入）重新对齐

  function finishCategory(reason) {
    const state = active;
    active = null;
    if (!state) return;
    /* 目标本来就不可见（被裁剪或隐藏）不算「用户看过」，不写记录，下次再说 */
    if (reason !== 'unusable') markSeen(state.category.key);
    restorePanels();
    if (ui) {
      ui.ring.style.display = 'none';
      ui.card.style.display = 'none';
    }
    if (sizeObserver) { sizeObserver.disconnect(); sizeObserver = null; }
    if (onKey) { document.removeEventListener('keydown', onKey); onKey = null; }
    window.removeEventListener('resize', reposition);
    window.removeEventListener('scroll', reposition, true);
    if (queue.length) setTimeout(showPrompt, 220);
  }

  function reposition() {
    if (active && active.steps[active.index]) place(active.steps[active.index]);
  }

  /* 目标尺寸变化时重新对齐：筛选说明等面板是注入进来的，元素会被撑高 */
  function watchTarget(el) {
    if (typeof ResizeObserver !== 'function' || !el) return;
    if (!sizeObserver) sizeObserver = new ResizeObserver(() => reposition());
    sizeObserver.disconnect();
    sizeObserver.observe(el);
  }

  function render() {
    const { card } = ui;
    const state = active;
    const step = state.steps[state.index];
    /* 高亮前先把外层折叠面板展开，否则测到的是「看不见的元素」 */
    revealStep(step);
    if (!stepIsVisible(step.$el)) return skipUnusableStep();
    card.querySelector('.mmr-guide-cat').textContent = state.category.label;
    card.querySelector('.mmr-guide-step').textContent =
      '第 ' + (state.index + 1) + ' / ' + state.steps.length + ' 步';
    card.querySelector('h2').textContent = step.title;
    card.querySelector('p').textContent = step.body;
    const back = card.querySelector('[data-act="back"]');
    const next = card.querySelector('[data-act="next"]');
    back.disabled = state.index === 0;
    next.textContent = state.index === state.steps.length - 1 ? '完成' : '下一步';
    card.style.display = 'block';
    ensureVisible(step.$el);
    place(step);
    watchTarget(step.$el);
    /* 面板、图表可能是异步注入的：布局被撑高/挤压后再量一次，别留一个错位的框 */
    setTimeout(reposition, 250);
    setTimeout(reposition, 700);
    next.focus({ preventScroll: true });
  }

  /* 当前步骤的目标不可见（被裁剪 / 收敛成 0 尺寸）：跳到下一个可用步骤，
     全部不可见就静默结束，且不写「已看」——那是页面状态问题，不是用户的选择。 */
  function skipUnusableStep() {
    const state = active;
    if (!state) return;
    while (state.index < state.steps.length - 1) {
      state.index += 1;
      const next = state.steps[state.index];
      revealStep(next);
      if (stepIsVisible(next.$el)) return render();
    }
    finishCategory('unusable');
  }

  async function startCategory(category) {
    const raw = collect(category);
    if (!raw.length) return nextCategory();     // 无可用锚点不算「看过」，不写记录
    /* 图表、研究面板是懒加载的：先展开折叠祖先并等它长出尺寸，再决定哪几步可讲。
       这样「第 n / m 步」从一开始就准确，也不会高亮到 0 高度的空容器。 */
    await waitFor(() => {
      raw.forEach(revealStep);
      return raw.some(step => stepIsVisible(step.$el));
    }, 1200, 120);
    const steps = raw.filter(step => stepIsVisible(step.$el));
    if (!steps.length) { restorePanels(); return nextCategory(); }
    buildUI();
    active = { category, steps, index: 0 };
    if (!onKey) {
      onKey = e => {
        if (!active) return;
        if (e.key === 'Escape') { e.preventDefault(); finishCategory('skip'); }
        else if (e.key === 'ArrowRight' || e.key === 'Enter') { e.preventDefault(); advance(); }
        else if (e.key === 'ArrowLeft') { e.preventDefault(); retreat(); }
      };
      document.addEventListener('keydown', onKey);
      window.addEventListener('resize', reposition);
      window.addEventListener('scroll', reposition, true);
    }
    ui.card.querySelector('[data-act="next"]').onclick = advance;
    ui.card.querySelector('[data-act="back"]').onclick = retreat;
    ui.card.querySelector('[data-act="skip"]').onclick = () => finishCategory('skip');
    render();
  }

  function advance() {
    if (!active) return;
    const step = active.steps[active.index];
    if (active.index >= active.steps.length - 1) return finishCategory('done');
    active.index += 1;
    revealStep(active.steps[active.index]);
    render();
    requestAnimationFrame(reposition);
  }

  function retreat() {
    if (!active || active.index === 0) return;
    active.index -= 1;
    render();
    requestAnimationFrame(reposition);
  }

  /* 一类讲完，若同页还有别的类别，用一个小卡片询问，而不是连着弹 */
  function showPrompt() {
    if (!queue.length) return;
    const box = document.createElement('div');
    box.className = 'mmr-guide-prompt';
    box.innerHTML =
      '<p>本页还有 <b>' + queue.length + '</b> 类功能可以了解：' +
      queue.map(c => c.label).join('、') + '。</p>' +
      '<div class="mmr-guide-actions">' +
      '<button type="button" data-act="later">以后再说</button>' +
      '<button type="button" data-act="go">继续了解</button>' +
      '</div>';
    document.body.append(box);
    box.querySelector('[data-act="later"]').onclick = () => {
      queue.forEach(c => markSeen(c.key));   // 明确表示不看，别再打扰
      box.remove();
    };
    box.querySelector('[data-act="go"]').onclick = () => {
      box.remove();
      nextCategory();
    };
  }

  function nextCategory() {
    while (queue.length) {
      const category = queue.shift();
      if (seen(category.key)) continue;
      /* 本页没有锚点只说明「这页讲不了」，不等于用户看过，不能写已看记录 */
      if (!collect(category).length) continue;
      startCategory(category);
      return;
    }
  }

  /* ---------------- 演示账号判定 ---------------- */
  async function resolveDemoUser() {
    const known = sessionStorage.getItem(SS_USER);
    if (known && DEMO_USERS.indexOf(known) !== -1) return known;
    const pending = sessionStorage.getItem(SS_PENDING);
    if (pending && DEMO_USERS.indexOf(pending) !== -1) {
      sessionStorage.setItem(SS_USER, pending);
      return pending;
    }
    try {
      const response = await fetch('/api/session', { credentials: 'same-origin' });
      const payload = await response.json();
      const username = payload && payload.data && payload.data.user && payload.data.user.username;
      if (username && DEMO_USERS.indexOf(username) !== -1) {
        sessionStorage.setItem(SS_USER, username);
        return username;
      }
    } catch (e) { /* 未登录或接口不可用：静默退出 */ }
    return null;
  }

  /* ---------------- 「使用说明」页：重播入口 ---------------- */
  function mountReplay() {
    if (location.pathname !== '/guide') return;
    const main = document.querySelector('main');
    if (!main) return;
    const card = document.createElement('section');
    card.className = 'card';
    card.style.marginTop = '18px';
    card.innerHTML = '<h3>新手指引</h3>' +
      '<p class="muted-note" style="margin:8px 0 14px">演示账号每次登录都会重新讲一遍；同一类别在本次登录内只出现一次。也可以从这里立即重播。</p>' +
      '<button type="button" class="btn btn-secondary" id="mmr-guide-replay">重新播放全部指引</button>';
    main.append(card);
    card.querySelector('#mmr-guide-replay').onclick = () => {
      clearSeen();
      try { sessionStorage.removeItem(SS_PENDING); } catch (e) { /* ignore */ }
      location.href = '/dashboard';
    };
  }

  /* ---------------- 启动 ---------------- */
  async function boot() {
    injectStyles();
    addCarets();

    const user = await resolveDemoUser();
    if (!user) return;            // 非演示账号：不触发指引，也不渲染重播卡（避免空承诺）

    /* 每次登录都重新走一遍：登录成功后第一次进入页面时，清掉该账号的已看记录。
       只在带 pending 标记时清，所以同一会话内刷新页面不会重置、也不会反复打扰。 */
    const justLoggedIn = sessionStorage.getItem(SS_PENDING);
    if (justLoggedIn && justLoggedIn === user) {
      resetSeenFor(user);
      sessionStorage.removeItem(SS_PENDING);
    }

    currentUser = user;
    mountReplay();

    /* 「筛选说明」这类面板由 common.js 在 DOMContentLoaded 里动态注入，
       而本脚本是 defer，可能先于它执行。所以先按「未看 + 本页适用」取候选，
       等这些类别的锚点真正出现后再建队列，避免把「还没渲染」误判成「这页没有」。 */
    const pending = CATEGORIES.filter(cat => !seen(cat.key) && onPath(location.pathname)(cat.paths, true));
    if (!pending.length) return;
    await waitFor(() => pending.some(cat => collect(cat).length), 3000, 120);

    queue = pending.filter(cat => collect(cat).length);
    if (!queue.length) return;
    nextCategory();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => { boot().catch(() => {}); });
  } else {
    boot().catch(() => {});
  }
})();
