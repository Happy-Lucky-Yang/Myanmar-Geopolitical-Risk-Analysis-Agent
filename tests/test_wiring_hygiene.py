# -*- coding: utf-8 -*-
"""接线卫生回归：防止"清单里写着、代码里没人读"这类静默失效再次出现。

覆盖三件事：
1. UNWIRED 声明必须与源码实况一致——开关接线了就得从名单里删掉，
   否则状态接口会谎报"还没接线"；反过来加了开关不接线也会被拦下。
2. config.yaml 的 cache_days 真的被两个爬虫读到（此前写了没人读，改它没效果）。
3. /api/product/status 的 data 仍是原来的扁平结构，unwired 是新增字段。
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# 只排除随项目分发的运行时与生成物；data/ 是项目自己的包（risk_sources.py 里有消费点），不能跳
SKIP_DIRS = {'venv312', 'py312', 'node_modules', '.git', '__pycache__', 'logs'}


def _enabled_callers():
    """扫源码，返回每个开关名的消费点数量（排除开关模块自身）。"""
    counts = {}
    for path in ROOT.rglob('*.py'):
        if SKIP_DIRS & set(path.parts):
            continue
        if path.name == 'product_features.py':
            continue
        try:
            text = path.read_text(encoding='utf-8', errors='ignore')
        except OSError:
            continue
        for name in re.findall(r"enabled\(\s*['\"]([a-z_]+)['\"]", text):
            counts[name] = counts.get(name, 0) + 1
    return counts


def test_unwired_declaration_matches_reality():
    from utils.product_features import UNWIRED, names

    callers = _enabled_callers()
    for name in names():
        wired = callers.get(name, 0) > 0
        assert wired == (name not in UNWIRED), (
            '开关 %s 实际消费点=%d，但 UNWIRED 名单说它%s；请同步更新'
            % (name, callers.get(name, 0), '未接线' if name in UNWIRED else '已接线'))


def test_every_declared_switch_is_listed():
    from utils.product_features import flags, names, unwired

    f = flags()
    assert set(f) == set(names())
    assert set(unwired()) <= set(names())
    assert all(v for v in unwired().values()), '未接线开关必须写清原因，不能只列名字'


def test_cache_days_config_is_actually_read():
    """两个爬虫的缓存有效期必须来自 config，且默认值等于原先的硬编码。"""
    from data.nightlight_crawler import NightlightCrawler, _CACHE_TTL as NL_TTL
    from data.economic_crawler import EconomicCrawler, _CACHE_TTL as EC_TTL

    nl = NightlightCrawler.__new__(NightlightCrawler)
    ec = EconomicCrawler.__new__(EconomicCrawler)

    # 配置缺失时退回原硬编码值，行为不变
    nl._cfg, ec._cfg = {}, {}
    assert nl._cache_ttl() == NL_TTL and ec._cache_ttl() == EC_TTL

    # 配置写了就生效——以前改这两个数字没有任何反应
    nl._cfg = {'nightlight': {'cache_days': 3}}
    ec._cfg = {'economic': {'cache_days': 10}}
    assert nl._cache_ttl() == 3 * 86400
    assert ec._cache_ttl() == 10 * 86400

    # 脏值不能让缓存永久有效或永久失效
    nl._cfg = {'nightlight': {'cache_days': 'abc'}}
    assert nl._cache_ttl() == NL_TTL


def test_product_status_shape_is_backward_compatible():
    """data 仍是 {开关: bool} 扁平结构，unwired 只作为新增字段出现。"""
    from product_api import bp  # noqa: F401
    from app import app

    client = app.test_client()
    body = client.get('/api/product/status').get_json()
    assert body['success'] is True
    assert all(isinstance(v, bool) for v in body['data'].values())
    assert isinstance(body['unwired'], dict)
    assert set(body['unwired']) <= set(body['data'])
