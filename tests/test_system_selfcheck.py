# -*- coding: utf-8 -*-
"""系统自检契约：只读、无网络、被挡能力必须给原因与解锁条件。"""
from analyzer.system_selfcheck import run_selfcheck


def test_selfcheck_reports_freshness_and_blocked_with_reasons():
    data = run_selfcheck()
    assert data['overall'] in {'ok', 'degraded'}
    fresh = data['data_freshness']
    # 结构契约：新鲜度字段必须在（测试环境数据目录为空时值为 None 是合法的）
    for key in ('daily_risk_days', 'daily_risk_latest', 'viirs_months'):
        assert key in fresh
    # 一致性契约：读不到日风险就必须报 degraded，不得假装 ok
    if not fresh.get('daily_risk_latest'):
        assert data['overall'] == 'degraded'
    else:
        assert isinstance(fresh['daily_risk_days'], int)
    # 被挡能力逐条给原因与解锁条件，不允许只说"暂不可用"
    assert data['blocked_capabilities']
    for item in data['blocked_capabilities']:
        assert item['capability'] and item['reason'] and item['unblock']


def test_selfcheck_never_claims_unauthorized_sources_are_live():
    data = run_selfcheck()
    names = [b['capability'] for b in data['blocked_capabilities']]
    # ACLED/IDMC/OFAC 授权未到位时必须出现在被挡清单里
    assert any('ACLED' in n for n in names)
    assert any('IDMC' in n for n in names)
    assert any('OFAC' in n for n in names)


def test_selfcheck_exposes_feature_gates_and_unwired():
    data = run_selfcheck()
    assert isinstance(data['feature_gates'], dict)
    assert 'viirs' in data['unwired'] and 'idmc' in data['unwired']
