# -*- coding: utf-8 -*-
"""按业务日派生可进入正式评分的外部观测（risk-v2 五维中当前唯一可补的一维）。

背景（2026-12-23 审计发现）：pipeline 里 `_collect_external_metrics` 算了 GDELT/夜光/经济
三项外部指标却**从未被调用**，评分器也没收到 external_data，于是正式日风险长期只有
冲突+情感两维（indicator_coverage≈0.55）。

本模块只补**已经过团队登记、无需额外授权**的那一维：
  - event_severity：GDELT 事件 CAMEO 烈度权重均值（代理口径，已在偏离登记中说明
    "非死亡人数口径"），按业务日逐日派生，quality="derived"。
明确**不**补的两维（保持如实缺测，不越权）：
  - nightlight_change：VIIRS 真实夜光尚待 D1–D5 口径审定（见 viirs_indicators 模块注释）；
  - refugee_change：IDMC 授权未到位。
两者继续以 missing 呈现，评分器按缺测再归一，不用代理冒充。
"""
from collections import defaultdict
from typing import Dict, Iterable, Optional

from analyzer.geo_indicators import conflict_and_severity
from utils.data_contract import finite_number

QUALITY = "derived"
SOURCE_NOTE = ("GDELT 事件 CAMEO 烈度权重均值（代理，非死亡人数口径）；"
               "当日无冲突事件时为缺测，不以 0 冒充")


def group_events_by_day(events: Iterable[Dict]) -> Dict[str, list]:
    """把 GDELT 事件按业务日（YYYY-MM-DD）分组；日期非法的事件跳过。"""
    by_day = defaultdict(list)
    for ev in events or []:
        d = str(ev.get("date") or "")
        if len(d) == 8 and d.isdigit():
            by_day["%s-%s-%s" % (d[:4], d[4:6], d[6:])].append(ev)
    return dict(by_day)


def gdelt_severity_by_day(events: Iterable[Dict]) -> Dict[str, Optional[float]]:
    """逐日事件严重度 [0,1]；当日无冲突事件返回 None（缺测）。"""
    out = {}
    for day, evs in group_events_by_day(events).items():
        _, sev, _n_conflict, _n_classified = conflict_and_severity(evs)
        out[day] = sev if finite_number(sev) else None
    return out


def external_for_day(severity_by_day: Dict[str, Optional[float]], day: str) -> Optional[Dict]:
    """构造评分器接受的 external_data；无可用观测时返回 None（保持缺测）。"""
    sev = (severity_by_day or {}).get(day)
    if not finite_number(sev):
        return None
    return {"event_severity": {"value": float(sev), "quality": QUALITY,
                               "source": SOURCE_NOTE, "cadence": "daily"}}
