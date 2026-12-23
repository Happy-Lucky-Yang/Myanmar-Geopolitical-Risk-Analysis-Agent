# -*- coding: utf-8 -*-
"""权重可复算：把理论交付件里的权重表搬进代码，做一致性校验、±20% 扰动与六情景对照。

为什么需要这个脚本：《缅甸地缘环境风险评价指标体系与权重确定方法》和中期汇报都写了
"权重可复算、两万次扰动、CRITIC 交叉校验"，但仓库里此前**没有任何代码能重算这些数**——
评委只要问一句"扰动检验的脚本在哪"，我们答不上来。本脚本补上这一段。

覆盖范围（不含的部分写清楚，不假装做过）：
- 覆盖：权重表自洽校验（层内和=1、全局=要素×层内、合计=1）、±20% 相对扰动下的
  排序稳定性（Spearman 与前五重合，20000 次固定种子）、要素层比值六情景对照。
- **不覆盖 CR 一致性比率**：CR 需要原始判断矩阵，交付文档只给了推导后的比值权重，
  没有给矩阵本体，凭现有数字反推矩阵属于编造。要复算 CR 请理论侧把判断矩阵交出来。
- **不覆盖 CRITIC 客观权重重算**：CRITIC 需要"指标×观测"矩阵，而系统里
  daily_risk 只有 conflict_frequency 与 sentiment_avg 两项有值（535 个业务日），
  其余七项当日无落盘值，凑不出九列矩阵。理论文档报的 ρ=0.5429 是在他们自己的
  数据快照上算的，用不同输入去"复现"只会得出一个冒充它的错数。

用法：
    python scripts/weight_sensitivity.py                # 打印并写 logs/weight_sensitivity.json
    python scripts/weight_sensitivity.py --out <目录>   # 另存 md 摘要
"""
import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding='utf-8')

SOURCE = ('《缅甸地缘环境风险评价指标体系与权重确定方法》表1/表2'
          '（团队交付件，2026-10 中期版本）')

# 要素层比值 3:1:1 → 归一后 0.60 / 0.20 / 0.20
ELEMENT_LAYER = {'地缘关系': 0.60, '地理环境': 0.20, '地缘结构': 0.20}

# 指标 → (所属要素, 层内权重)。层内权重按"相邻两级各差一档"由权力等级论推导。
INDICATORS = [
    ('冲突频次', '地缘关系', 0.27),
    ('中缅关系', '地缘关系', 0.23),
    ('事件严重度', '地缘关系', 0.20),
    ('周边邻国关系', '地缘关系', 0.17),
    ('西方与缅甸关系', '地缘关系', 0.13),
    ('夜光变化', '地理环境', 0.55),
    ('流离失所', '地理环境', 0.45),
    ('中美博弈', '地缘结构', 0.667),
    ('国际制裁', '地缘结构', 0.333),
]

# 要素层比值情景：基准之外五组，用来回答"结论是否只在这一组比值下成立"
SCENARIOS = {
    '基准 3:1:1': (3, 1, 1),
    '等权 1:1:1': (1, 1, 1),
    '关系更重 4:1:1': (4, 1, 1),
    '本底加厚 3:2:1': (3, 2, 1),
    '格局加厚 3:1:2': (3, 1, 2),
    '关系减半 2:1:1': (2, 1, 1),
}

TOP_N = 5


def global_weights(element_ratio, within_map=None):
    """要素比值 → 归一化要素权重 → 全局权重（逐层相乘）。"""
    total = sum(element_ratio)
    elems = dict(zip(ELEMENT_LAYER.keys(), [r / total for r in element_ratio]))
    within = within_map or {n: w for n, _, w in INDICATORS}
    out = {}
    for name, element, _ in INDICATORS:
        out[name] = round(elems[element] * within[name], 6)
    return out


def check_table():
    """权重表自洽校验。任何一条不过都是交付文档本身有抄录错误。"""
    problems = []
    for element in ELEMENT_LAYER:
        s = round(sum(w for n, e, w in INDICATORS if e == element), 6)
        if abs(s - 1.0) > 1e-6:
            problems.append('%s 层内权重之和 = %s，不等于 1' % (element, s))
    if abs(sum(ELEMENT_LAYER.values()) - 1.0) > 1e-9:
        problems.append('要素层权重之和 = %s，不等于 1' % sum(ELEMENT_LAYER.values()))
    baseline = global_weights((3, 1, 1))
    if abs(sum(baseline.values()) - 1.0) > 1e-3:
        problems.append('全局权重合计 = %s，不等于 1（四舍五入容差 0.001）' % sum(baseline.values()))
    for name, element, within in INDICATORS:
        expect = round(ELEMENT_LAYER[element] * within, 3)
        if abs(baseline[name] - expect) > 0.0006:
            problems.append('%s 全局权重 %s ≠ 要素 %s × 层内 %s = %s'
                            % (name, baseline[name], ELEMENT_LAYER[element], within, expect))
    return problems


def spearman(a, b):
    """Spearman 直接复用 geo_potential 的实现（它内部已做并列平均秩，不再造一份）。"""
    from analyzer.geo_potential import spearman_rho
    return spearman_rho(list(a), list(b))


def top_overlap(a, b, n=TOP_N):
    ka = {k for k, _ in sorted(a.items(), key=lambda x: -x[1])[:n]}
    kb = {k for k, _ in sorted(b.items(), key=lambda x: -x[1])[:n]}
    return len(ka & kb) / n


def perturbation(rel=0.20, n_iter=20000, seed='weight-perturb'):
    """对全局权重施加 ±rel 的相对扰动并归一，统计排序是否翻掉。

    固定 seed：同一份权重每次给出同一组分位数，写进材料能被别人复算。
    """
    from analyzer.geo_potential import spearman_rho
    base = global_weights((3, 1, 1))
    names = list(base)
    vals = [base[k] for k in names]
    rng = random.Random(seed)
    rhos, overlaps = [], []
    for _ in range(n_iter):
        noisy = [v * (1 + rng.uniform(-rel, rel)) for v in vals]
        s = sum(noisy)
        if s <= 0:
            continue
        noisy = [x / s for x in noisy]
        r = spearman_rho(vals, noisy)
        if r is None:
            continue
        rhos.append(r)
        d = dict(zip(names, noisy))
        overlaps.append(top_overlap(base, d))
    if not rhos:
        return {'n_effective': 0}
    rhos.sort()
    overlaps.sort()

    def q(seq, p):
        return round(seq[min(len(seq) - 1, int(p * len(seq)))], 4)

    return {
        'relative_perturbation': rel,
        'iterations': n_iter,
        'n_effective': len(rhos),
        'seed': seed,
        'spearman_min': round(rhos[0], 4),
        'spearman_p05': q(rhos, 0.05),
        'spearman_median': q(rhos, 0.50),
        'spearman_mean': round(sum(rhos) / len(rhos), 4),
        'top5_overlap_min': round(overlaps[0], 4),
        'top5_overlap_p05': q(overlaps, 0.05),
        'top5_overlap_median': q(overlaps, 0.50),
        'rank_flipped_rate': round(sum(1 for r in rhos if r < 1.0) / len(rhos), 4),
        'note': ('扰动作用于全局权重向量本身（±20% 相对噪声后重新归一），'
                 '衡量的是"权重排序会不会翻"，与交付文档里针对判断矩阵的 CR 检验不是同一件事。'),
    }


def scenario_comparison():
    """六情景全局权重与基准的秩相关、前五重合，按路线图门槛给判定。"""
    base = global_weights((3, 1, 1))
    rows = []
    for label, ratio in SCENARIOS.items():
        w = global_weights(ratio)
        rho = spearman([base[k] for k in w], [w[k] for k in w])
        rows.append({'scenario': label, 'ratio': ':'.join(str(x) for x in ratio),
                     'weights': {k: round(v, 4) for k, v in sorted(w.items(), key=lambda x: -x[1])},
                     'spearman_vs_baseline': None if rho is None else round(rho, 4),
                     'top5_overlap_vs_baseline': round(top_overlap(base, w), 4),
                     'meets_rank_gate': bool(rho is not None and rho >= 0.80),
                     'meets_top5_gate': bool(top_overlap(base, w) >= 0.80)})
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', default='logs', help='结果落盘目录（默认 logs/，已 gitignore）')
    args = ap.parse_args()

    problems = check_table()
    result = {
        'version': 'weight-sensitivity-v1',
        'source': SOURCE,
        'table_check': {'ok': not problems, 'problems': problems},
        'baseline_weights': {k: round(v, 4) for k, v in
                             sorted(global_weights((3, 1, 1)).items(), key=lambda x: -x[1])},
        'perturbation': perturbation(),
        'scenarios': scenario_comparison(),
        'gates': {'spearman_threshold': 0.80, 'top5_overlap_threshold': 0.80,
                  'note': '门槛取自 docs/upgrade_roadmap_202612.md P1-1.3'},
        'not_covered': ['CR 一致性比率（缺原始判断矩阵）',
                        'CRITIC 客观权重重算（系统内仅 2 项指标有落盘序列，凑不出九列矩阵）'],
    }
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / 'weight_sensitivity.json').write_text(
        json.dumps(result, ensure_ascii=False, indent=1), encoding='utf-8')

    p = result['perturbation']
    lines = ['# 权重敏感性复算（2026-12-17）', '',
             '权重来源：%s' % SOURCE, '',
             '## 权重表自洽校验', '',
             ('全部通过：层内和=1、全局=要素×层内、合计=1.000。' if not problems
              else '发现问题：\n' + '\n'.join('- ' + x for x in problems)), '',
             '## ±20%% 扰动 %d 次（固定种子）' % p.get('iterations', 0), '',
             '| 指标 | 值 |', '|---|---|',
             '| Spearman 最小值 | %s |' % p.get('spearman_min'),
             '| Spearman 5%% 分位 | %s |' % p.get('spearman_p05'),
             '| Spearman 中位数 | %s |' % p.get('spearman_median'),
             '| 前五重合 最小值 | %s |' % p.get('top5_overlap_min'),
             '| 前五重合 5%% 分位 | %s |' % p.get('top5_overlap_p05'),
             '| 排序发生过变化的比例 | %s |' % p.get('rank_flipped_rate'),
             '', p['note'], '',
             '## 要素层比值六情景', '',
             '| 情景 | 比值 | Spearman | 前五重合 | 过 0.80 门槛 |', '|---|---|---|---|---|']
    for r in result['scenarios']:
        lines.append('| %s | %s | %s | %s | %s |' % (
            r['scenario'], r['ratio'], r['spearman_vs_baseline'],
            r['top5_overlap_vs_baseline'],
            '是' if (r['meets_rank_gate'] and r['meets_top5_gate']) else '否'))
    lines += ['', '## 没有覆盖的部分', '']
    lines += ['- ' + x for x in result['not_covered']]
    (out_dir / 'weight_sensitivity.md').write_text('\n'.join(lines), encoding='utf-8')

    print('表校验：%s' % ('通过' if not problems else problems))
    print('扰动 %s 次：Spearman min=%s p05=%s median=%s；前五重合 min=%s'
          % (p.get('iterations'), p.get('spearman_min'), p.get('spearman_p05'),
             p.get('spearman_median'), p.get('top5_overlap_min')))
    for r in result['scenarios']:
        print('  %-14s 比值 %-6s Spearman=%-8s 前五重合=%s'
              % (r['scenario'], r['ratio'], r['spearman_vs_baseline'],
                 r['top5_overlap_vs_baseline']))
    print('输出：%s' % (out_dir / 'weight_sensitivity.md'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
