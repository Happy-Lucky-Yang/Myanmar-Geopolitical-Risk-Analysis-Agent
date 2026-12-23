# -*- coding: utf-8 -*-
"""系统自检：把"系统活着吗、数据新不新、哪些能力被什么挡住"一次说清。

面向演示与运维：老师或队友打开一个端点就能看到整体状态，而不必逐个页面点。
全部为只读、无网络调用；被挡能力逐条给出原因与解锁条件，不用"暂不可用"糊弄。
"""
import logging
from typing import Dict, List

logger = logging.getLogger(__name__)


def _data_freshness() -> Dict:
    from utils.config import get_data_paths
    import io
    import json
    from pathlib import Path

    out = {}
    try:
        paths = get_data_paths()
        daily = Path(paths['processed']) / 'daily_risk.jsonl'
        dates = []
        if daily.exists():
            with io.open(daily, encoding='utf-8') as fh:
                for line in fh:
                    if line.strip():
                        try:
                            dates.append(json.loads(line)['date'])
                        except (ValueError, KeyError):
                            continue
        out['daily_risk_days'] = len({d for d in dates if d})
        out['daily_risk_latest'] = max(dates) if dates else None
        store = Path(paths['processed']) / 'gdelt_event_store.json'
        if store.exists():
            payload = json.loads(store.read_text(encoding='utf-8'))
            out['gdelt_events'] = payload.get('event_count')
            out['gdelt_watermark'] = payload.get('watermark')
    except Exception as exc:  # noqa: BLE001
        logger.warning('[SelfCheck] 数据新鲜度读取失败: %s', exc)
        out['read_error'] = str(exc)
    try:
        from analyzer.knowledge_base import get_knowledge_base
        status = get_knowledge_base().status() or {}
        out['literature_records'] = status.get('record_count')
    except Exception as exc:  # noqa: BLE001
        out['literature_records'] = None
        out['literature_error'] = str(exc)
    try:
        from analyzer.viirs_indicators import get_series
        series = get_series('MMR')
        out['viirs_months'] = len(series.get('months') or [])
        out['viirs_status'] = series.get('status')
    except Exception as exc:  # noqa: BLE001
        out['viirs_months'] = None
        out['viirs_error'] = str(exc)
    return out


def _blocked_capabilities() -> List[Dict]:
    """被挡能力逐条给原因与解锁条件；都是当前真实状态，不猜测。

    开关状态统一经 flags() 读取（动态遍历），不写字面 enabled('x')：
    否则 test_wiring_hygiene 会把"仅用于上报"的读取误判成"已接线消费点"。
    """
    from utils.product_features import flags
    gates = flags()
    blocked = []
    if not gates.get('acled'):
        blocked.append({'capability': 'ACLED 冲突/死亡烈度',
                        'reason': '数据授权未到位（ENABLE_ACLED 未开）',
                        'unblock': '取得 ACLED 授权并置 ENABLE_ACLED=true'})
    if not gates.get('idmc'):
        blocked.append({'capability': 'IDMC 流离失所存量',
                        'reason': '数据授权未到位（ENABLE_IDMC 未开，且该开关尚未接线）',
                        'unblock': '取得 IDMC 授权、接线开关后再启用'})
    if not gates.get('ofac'):
        blocked.append({'capability': 'OFAC 法律措施',
                        'reason': '数据授权未到位（ENABLE_OFAC 未开）',
                        'unblock': '确认 OFAC 数据许可并置 ENABLE_OFAC=true'})
    blocked.append({'capability': 'VIIRS 夜光进入正式日风险',
                    'reason': '真实夜光序列为实验口径，正式接入待 D1–D5 口径审定',
                    'unblock': '团队完成口径审定后在评分器声明 observed 质量'})
    blocked.append({'capability': 'Neo4j 知识图谱',
                    'reason': 'config neo4j.enabled=false，观察视图改用实体共现网络',
                    'unblock': '部署 Neo4j 并置 enabled=true；demo 域可先看种子图谱'})
    return blocked


def run_selfcheck() -> Dict:
    from utils.product_features import flags, unwired
    deps = {}
    try:
        from scripts.check_environment import check_dependencies
        deps = check_dependencies()
    except Exception as exc:  # noqa: BLE001
        deps = {'error': str(exc)}
    freshness = _data_freshness()
    blocked = _blocked_capabilities()
    degraded = bool(freshness.get('read_error')) or not freshness.get('daily_risk_latest')
    return {
        'overall': 'degraded' if degraded else 'ok',
        'dependencies': deps,
        'data_freshness': freshness,
        'feature_gates': flags(),
        'unwired': unwired(),
        'blocked_capabilities': blocked,
        'note': '自检为只读、无网络调用；被挡能力的原因与解锁条件为当前真实状态。',
    }
