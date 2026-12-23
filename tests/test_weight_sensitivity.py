# -*- coding: utf-8 -*-
"""权重敏感性工具的契约测试。

钉的是"表有没有抄错、算的是不是同一套数、门槛判定有没有算反"，
不把研究结论（某个情景过不过 0.80）写死成断言——那是数据事实，会变。
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# 交付文档《缅甸地缘环境风险评价指标体系与权重确定方法》表1 的全局权重（保留三位）
DOC_GLOBAL = {'冲突频次': 0.162, '中缅关系': 0.138, '中美博弈': 0.133, '事件严重度': 0.120,
              '夜光变化': 0.110, '周边邻国关系': 0.102, '流离失所': 0.090,
              '西方与缅甸关系': 0.078, '国际制裁': 0.067}


def test_weight_table_is_self_consistent():
    from scripts.weight_sensitivity import check_table
    assert check_table() == [], '权重表自洽校验失败，说明代码里的表与交付文档不一致'


def test_baseline_matches_delivered_document():
    """代码算出的全局权重必须与交付文档表1 逐位对上（容差 0.0005）。"""
    from scripts.weight_sensitivity import global_weights
    base = global_weights((3, 1, 1))
    assert set(base) == set(DOC_GLOBAL)
    for k, v in DOC_GLOBAL.items():
        assert abs(base[k] - v) <= 0.0005, (k, base[k], v)
    assert abs(sum(base.values()) - 1.0) < 1e-3


def test_every_scenario_normalises_to_one():
    from scripts.weight_sensitivity import SCENARIOS, global_weights
    for ratio in SCENARIOS.values():
        w = global_weights(ratio)
        assert abs(sum(w.values()) - 1.0) < 1e-5, ratio


def test_perturbation_is_deterministic_and_bounded():
    from scripts.weight_sensitivity import perturbation
    a = perturbation(n_iter=400)
    b = perturbation(n_iter=400)
    assert a == b, '固定种子必须每次给出同一组数，否则写进材料的分位数无法复现'
    for key in ('spearman_min', 'spearman_p05', 'spearman_median'):
        assert 0.0 <= a[key] <= 1.0, key
    assert a['spearman_min'] <= a['spearman_p05'] <= a['spearman_median']
    assert a['n_effective'] > 0


def test_scenario_gates_agree_with_numbers():
    """判定字段必须由数字推出来，不能手写。"""
    from scripts.weight_sensitivity import scenario_comparison
    rows = scenario_comparison()
    assert len(rows) == 6
    for r in rows:
        rho = r['spearman_vs_baseline']
        assert r['meets_rank_gate'] == (rho is not None and rho >= 0.80), r['scenario']
        assert r['meets_top5_gate'] == (r['top5_overlap_vs_baseline'] >= 0.80), r['scenario']
        assert 0.0 <= r['top5_overlap_vs_baseline'] <= 1.0
    baseline = [r for r in rows if r['scenario'].startswith('基准')][0]
    assert baseline['spearman_vs_baseline'] == 1.0
    assert baseline['top5_overlap_vs_baseline'] == 1.0


def test_uncovered_items_are_declared_not_faked():
    """CR 与 CRITIC 复算不了这件事必须显式写在结果里，不能沉默。"""
    from scripts.weight_sensitivity import main  # noqa: F401
    import json
    path = ROOT / 'logs' / 'weight_sensitivity.json'
    if not path.exists():
        return
    doc = json.loads(path.read_text(encoding='utf-8'))
    assert any('CR ' in x or 'CRITIC' in x for x in doc['not_covered'])
    assert doc['table_check']['ok'] is True
