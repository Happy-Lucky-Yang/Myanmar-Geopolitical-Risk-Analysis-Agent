"""新增产品能力显式开关；不改变部署或现有数据源配置。"""
import os

# 清单里声明、但代码中还没有 enabled() 消费点的开关。
# 这类"空开关"是已知陷阱：置 true 也不会改变任何行为，且不报错。
# 与其让它继续隐身，不如显式登记并在 /api/product/status 里如实报出去；
# tests/test_product_features.py 会回查源码，一旦接线就要求从这里删掉。
UNWIRED = {
    'viirs': '遥感页与 /api/viirs/* 目前始终可用，不受该开关控制',
    'idmc': 'IDMC 数据源适配已实现，但尚未接入 enabled() 门控',
}


def enabled(name):
    # .env 仅在首次 load_config() 时加载；开关可能先于它被查询，这里主动确保已加载
    from utils.config import _load_env_file
    _load_env_file()
    return os.environ.get('ENABLE_' + name.upper(), 'false').lower() == 'true'


def names():
    return ('literature', 'workspace', 'risk_briefing', 'auto_briefing', 'un_news',
            'risk_panels', 'acled', 'ofac', 'idmc', 'viirs', 'evidence_weighting')


def flags():
    return {name: enabled(name) for name in names()}


def unwired():
    """返回 {开关名: 原因}，供状态接口区分"未启用"与"尚未接线"。"""
    return dict(UNWIRED)
