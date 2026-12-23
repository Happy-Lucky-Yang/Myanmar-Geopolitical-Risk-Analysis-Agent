# -*- coding: utf-8 -*-
"""逐日外部观测接线（risk-v2.1）的契约测试。

锁住三件事：
1. GDELT 派生烈度能进正式评分（coverage 0.55 → 0.65），且标明 derived 与来源；
2. 未声明质量的外部值（裸 float / quality=proxy）一律被拒，保持缺测；
3. 夜光与难民不被擅自补进（待 D1–D5 审定 / IDMC 授权），仍为 missing。
"""
from analyzer.daily_external import external_for_day, gdelt_severity_by_day, group_events_by_day
from analyzer.risk_scorer import get_risk_scorer

CONFLICT = {"date": "20261222", "root_code": "19", "quad_class": "4", "event_code": "193"}
PEACEFUL = {"date": "20261222", "root_code": "04", "quad_class": "1", "event_code": "042"}
NEWS = [{"content": "冲突 空袭 袭击", "sentiment_score": 0.2, "content_hash": "h1"}]


def test_group_events_by_day_skips_bad_dates():
    grouped = group_events_by_day([CONFLICT, {"date": "bad"}, {"date": None}, PEACEFUL])
    assert set(grouped) == {"2026-12-22"}
    assert len(grouped["2026-12-22"]) == 2


def test_severity_is_none_without_conflict_events():
    sev = gdelt_severity_by_day([PEACEFUL])
    assert sev["2026-12-22"] is None
    assert external_for_day(sev, "2026-12-22") is None


def test_severity_present_for_conflict_day():
    sev = gdelt_severity_by_day([CONFLICT])
    assert sev["2026-12-22"] is not None and 0 <= sev["2026-12-22"] <= 1
    ext = external_for_day(sev, "2026-12-22")
    assert ext["event_severity"]["quality"] == "derived"
    assert ext["event_severity"]["source"]


def test_derived_severity_raises_coverage_to_three_dims():
    scorer = get_risk_scorer()
    base = scorer.compute_daily_risk(NEWS)
    sev = gdelt_severity_by_day([CONFLICT])
    with_ext = scorer.compute_daily_risk(NEWS, external_data=external_for_day(sev, "2026-12-22"))
    assert base["indicator_coverage"] == 0.55
    assert with_ext["indicator_coverage"] == 0.65
    assert "event_severity" in with_ext["weights_used"]
    assert with_ext["external_inputs"]["event_severity"]["quality"] == "derived"
    assert with_ext["algorithm_version"] == "risk-v2.1"


def test_undeclared_or_proxy_external_is_rejected():
    scorer = get_risk_scorer()
    for bad in ({"event_severity": 0.8},                       # 裸 float
                {"event_severity": {"value": 0.8}},            # 未声明质量
                {"event_severity": {"value": 0.8, "quality": "proxy"}},   # 非正式质量
                {"event_severity": {"value": None, "quality": "observed"}}):  # 非有限值
        r = scorer.compute_daily_risk(NEWS, external_data=bad)
        assert r["indicator_coverage"] == 0.55, bad
        assert r["external_inputs"]["event_severity"]["quality"] == "missing"


def test_nightlight_and_refugee_stay_missing_unless_declared():
    scorer = get_risk_scorer()
    r = scorer.compute_daily_risk(NEWS, external_data=external_for_day(
        gdelt_severity_by_day([CONFLICT]), "2026-12-22"))
    assert r["external_inputs"]["nightlight_change"]["quality"] == "missing"
    assert r["external_inputs"]["refugee_change"]["quality"] == "missing"
    assert r["raw_indicators"]["nightlight_change"] is None
    assert r["raw_indicators"]["refugee_change"] is None
