# -*- coding: utf-8 -*-
"""政策监测类别归一、按周聚合，以及 /api/bilateral 政策层与前端呈现的契约。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_classify_recovers_intended_categories():
    from utils.policy_watch import classify_policy

    assert classify_policy('US imposes new sanctions on Myanmar junta firms') == 'sanction'
    assert classify_policy('缅甸被列入实体清单，出口管制升级') == 'sanction'
    assert classify_policy('China-Myanmar economic corridor investment forum opens') == 'economy'
    assert classify_policy('中缅油气管道项目签署新一轮贷款协议') == 'economy'
    assert classify_policy('Myanmar ambassador presents credentials in Beijing') == 'diplomacy'
    assert classify_policy('国务资政会见红十字国际委员会代表') == 'diplomacy'
    assert classify_policy('Weather forecast for Yangon tomorrow') == 'other'


def test_short_english_words_need_word_boundaries():
    """子串误命中会把普通表态错分成经济/外交：said≠aid、fun≠UN、stalk≠talks"""
    from utils.policy_watch import classify_policy

    assert classify_policy('Iran said the report was baseless') != 'economy'
    assert classify_policy('A fun rundown of the season') != 'diplomacy'
    assert classify_policy('Analysts stalk the market for signs') != 'diplomacy'


def test_sanction_outranks_other_categories_in_one_title():
    """一句多题时以制裁为先——制裁强度是回测锚点的核心信号"""
    from utils.policy_watch import classify_policy

    assert classify_policy('US sanctions target Myanmar trade firms and investment ties') == 'sanction'


def test_week_start_snaps_to_monday():
    from utils.policy_watch import week_start

    assert week_start('2026-12-11') == '2026-12-07'      # 周五 -> 本周一
    assert week_start('2026-12-07') == '2026-12-07'      # 周一自身
    assert week_start('2026-12-13') == '2026-12-07'      # 周日仍属上一周
    assert week_start('not-a-date') is None
    assert week_start('') is None


def test_summarize_groups_weekly_and_isolates_undated():
    from utils.policy_watch import summarize_policy

    items = [
        {'date': '2026-12-11', 'title': 'US sanctions Myanmar officials'},
        {'date': '2026-12-09', 'title': 'Myanmar seeks foreign investment'},
        {'date': '2026-11-20', 'title': 'ASEAN envoy visits Naypyitaw'},
        {'date': '', 'title': 'Undated commentary piece here'},
    ]
    out = summarize_policy(items)
    assert out['by_category']['sanction'] == 1
    assert out['by_category']['economy'] == 1
    assert out['by_category']['diplomacy'] == 1
    assert out['by_category']['other'] == 1
    assert out['undated'] == 1, '无日期条目应计入类别但不进周序列'
    weeks = [w['week'] for w in out['weekly']]
    assert weeks == sorted(weeks, reverse=True), '周序列应新周在前'
    assert out['weekly'][0] == {'week': '2026-12-07', 'total': 2, 'sanction': 1,
                                'economy': 1, 'diplomacy': 0, 'other': 0}
    assert '2026-11-16' in weeks


def test_summarize_is_empty_safe():
    from utils.policy_watch import summarize_policy

    out = summarize_policy([])
    assert out['weekly'] == [] and out['undated'] == 0
    assert set(out['by_category']) == {'sanction', 'economy', 'diplomacy', 'other'}


def test_bilateral_endpoint_exposes_policy_summary():
    import app

    data = app.app.test_client().get('/api/bilateral?days=30').get_json()['data']
    pol = data['policy']
    for key in ('count', 'items', 'by_category', 'weekly', 'category_names'):
        assert key in pol, key
    for row in pol['items']:
        assert row['category'] in ('sanction', 'economy', 'diplomacy', 'other')
    # 旧字段必须还在，别把已上线的卡片读法打断
    assert 'dynamic' in data and 'structure' in data
    assert 'note' in data


def test_policy_timeline_renders_without_new_chart_instance():
    """红线：新增图表要么带 resize 监听，要么不新建实例；这里走 CSS，须有窄视口防溢出"""
    js = (ROOT / 'static' / 'js' / 'dashboard.js').read_text(encoding='utf-8')
    assert 'function renderPolicyTimeline' in js
    assert 'renderPolicyTimeline(pol)' in js
    assert 'overflow-x:auto' in js, '周柱区在窄视口需横向滚动而不是撑破卡片'
    assert 'flex-wrap:wrap' in js, '图例需换行'
    assert 'escapeHtml' in js
    # 该函数内部不得新建 ECharts 实例（否则必须补 resize 监听）
    body = js.split('function renderPolicyTimeline')[1].split('\nasync function loadBilateral')[0]
    assert 'echarts.init' not in body


def test_bilateral_card_lives_where_js_looks():
    """卡片容器在 research 页（升级计划里习惯称「indicators 页」，实际文件是 research.html）"""
    html = (ROOT / 'templates' / 'research.html').read_text(encoding='utf-8')
    assert 'bilateral-body' in html
    js = (ROOT / 'static' / 'js' / 'dashboard.js').read_text(encoding='utf-8')
    assert "getElementById('bilateral-body')" in js
