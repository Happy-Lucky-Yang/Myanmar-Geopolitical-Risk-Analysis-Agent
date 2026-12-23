"""
data.nightlight_crawler - World Bank 年度电力背景代理（不是VIIRS遥感）

通过wbgapi读取World Bank年度电力可及性与传输损耗原值。
nightlight_change仅为历史兼容的电力背景代理标度，不是近期夜光变化率。
新面板只接受明确年度代理原值；真实VIIRS月亮度由独立导入契约处理。
过期缓存/网络失败不返回0.5默认观测，年度数据不展开为月度点。
"""
import os
import json
import logging
import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

# ============================================================
# 常量
# ============================================================
def _get_cache_file() -> str:
    """通过路径中枢解析缓存；配置失败不偷偷回写项目目录。"""
    from utils.config import get_data_paths
    return os.path.join(get_data_paths()["raw"], "nightlight_cache.json")

# 缅甸 World Bank 国家代码
MYANMAR_COUNTRY_CODE = "MMR"

# 缓存有效期 (秒) -- 月度数据, 7天刷新一次即可
# 默认值，实际以 config.yaml 的 nightlight.cache_days 为准（见 _cache_ttl）
_CACHE_TTL = 7 * 24 * 3600

# 缅甸平均纬度/经度 (用于 NOAA 查询)
MYANMAR_LAT = 19.7633
MYANMAR_LON = 96.0785


class NightlightCrawler:
    """夜间灯光遥感数据爬取与分析"""

    def __init__(self, config: Dict = None):
        from utils.config import load_config
        self._cfg = config or load_config()
        self._lock = threading.Lock()
        self._cache_file = _get_cache_file()
        self._cache = self._load_cache()

    # ============================================================
    # 公共接口
    # ============================================================

    def get_nightlight_change(self) -> Optional[float]:
        """
        获取夜间灯光变化指标 (0-1 归一化)

        返回值含义:
          - 接近 1.0: 夜光显著增强 (正面信号)
          - 接近 0.0: 夜光显著减弱 (负面信号, 可能冲突/灾难)
          - 约 0.5: 无明显变化
        """
        with self._lock:
            # 检查缓存有效性
            if self._is_cache_valid():
                return self._cache.get("nightlight_change")

        # 尝试从 World Bank API 获取
        result = self._fetch_worldbank_nightlight()
        if result is not None:
            self._update_cache(result)
            return result["nightlight_change"]

        # 兜底: 返回缓存中的旧值或默认值
        logger.warning("[Nightlight] 年度电力代理不可用，不返回默认观测")
        return None

    def get_monthly_series(self, months: int = 12) -> List[Dict]:
        """
        获取最近 N 个月的夜光月度序列

        返回: [{"month": "2026-01", "value": 0.42}, ...]
        """
        with self._lock:
            # 年度数据不展开为虚构月度点，旧缓存也不作为真实遥感读取。
            return []

    def force_refresh(self) -> Dict:
        """强制刷新数据"""
        result = self._fetch_worldbank_nightlight()
        if result:
            self._update_cache(result)
        return result or {"nightlight_change": None, "quality": "missing", "status": "unavailable"}

    # ============================================================
    # World Bank 数据获取
    # ============================================================

    def _fetch_worldbank_nightlight(self) -> Optional[Dict]:
        """
        从 World Bank API 获取缅甸夜间灯光数据

        使用指标: EG.ELC.LOSS.ZS (电力传输损耗, 间接反映)
        或使用 Light Every Night 数据集
        """
        try:
            import wbgapi as wb

            # 尝试获取缅甸的电力相关指标作为夜光代理
            # EG.ELC.ACCS.ZS = 电力覆盖率
            # EG.ELC.LOSS.ZS = 电力传输损耗率
            indicators = [
                ("EG.ELC.ACCS.ZS", "electricity_access"),
                ("EG.ELC.LOSS.ZS", "transmission_loss"),
            ]

            latest_values = {}
            for code, name in indicators:
                try:
                    data = wb.data.DataFrame(code, MYANMAR_COUNTRY_CODE,
                                             mrv=5, skipBlanks=True)
                    if data is not None and not data.empty:
                        # 取最近的值
                        row = data.loc[MYANMAR_COUNTRY_CODE]
                        for col in sorted(data.columns, key=lambda c: int(str(c).replace('YR', '').strip()), reverse=True):
                            val = row[col]
                            if val is not None and not (isinstance(val, float) and
                                                        (val != val)):  # NaN check
                                year = int(str(col).replace("YR", "").replace(" ", ""))
                                latest_values[name] = {
                                    "value": float(val),
                                    "year": year
                                }
                                break
                except Exception as e:
                    logger.debug(f"[Nightlight] WB指标 {code} 不可用: {e}")

            if not latest_values:
                logger.info("[Nightlight] World Bank 无可用夜光代理数据")
                try:
                    from data.source_health import get_source_health_tracker
                    get_source_health_tracker().record(
                        "World Bank 夜光代理", False, error="无可用数据")
                except Exception:
                    pass
                return None

            # 计算 nightlight_change
            # 基于电力覆盖率变化推断: 覆盖率上升→夜光增强
            nl_change = None  # 缺少电力原值不推断“无变化”

            if "electricity_access" in latest_values:
                ea = latest_values["electricity_access"]
                # 缅甸电力覆盖率约 60-70%, 归一化到 0-1
                # 覆盖率越高→经济越活跃→正面信号
                access_pct = ea["value"] / 100.0
                # 映射: 0%→0.1, 50%→0.5, 100%→0.9
                nl_change = max(0.05, min(0.95, 0.1 + 0.8 * access_pct))

            if "transmission_loss" in latest_values:
                tl = latest_values["transmission_loss"]
                # 传输损耗高→基础设施差→负面信号
                # 典型范围: 5%(优秀) - 25%(差)
                loss_factor = max(0.0, min(1.0, (25 - tl["value"]) / 20.0))
                # 融合: 70% 电力覆盖率 + 30% 传输损耗
                nl_change = 0.7 * nl_change + 0.3 * loss_factor if nl_change is not None else loss_factor

            # 构建月度序列 (年度数据按12个月展开)
            monthly_series = self._build_monthly_series(latest_values)

            result = {
                "quality": "proxy", "status": "available", "frequency": "annual",
                "annual_observations": [{"year": v['year'], "indicator": k, "value": v['value'],
                    "unit": "%", "source": "worldbank", "quality": "proxy"} for k, v in latest_values.items()],
                "nightlight_change": round(nl_change, 4),
                "source": "worldbank",
                "indicators_used": list(latest_values.keys()),
                "raw_values": {k: v["value"] for k, v in latest_values.items()},
                "data_year": max(v["year"] for v in latest_values.values()),
                "monthly_series": monthly_series,
                "fetched_at": datetime.now().isoformat(),
                "data_quality": "估算"  # 遵循可信度标记规范
            }

            logger.info(f"[Nightlight] WB数据: nl_change={nl_change:.4f}, "
                        f"指标={list(latest_values.keys())}")
            try:
                from data.source_health import get_source_health_tracker
                get_source_health_tracker().record(
                    "World Bank 夜光代理", True, len(latest_values))
            except Exception:
                pass
            return result

        except ImportError:
            logger.warning("[Nightlight] wbgapi 未安装")
            return None
        except Exception as e:
            logger.error(f"[Nightlight] World Bank 获取失败: {e}", exc_info=True)
            try:
                from data.source_health import get_source_health_tracker
                get_source_health_tracker().record(
                    "World Bank 夜光代理", False, error=e)
            except Exception:
                pass
            return None

    def _build_monthly_series(self, wb_data: Dict) -> List[Dict]:
        """历史兼容入口：年度电力数据不展开成月度观测。"""
        return []

    # ============================================================
    # 缓存管理
    # ============================================================

    def _load_cache(self) -> Dict:
        """加载本地缓存"""
        try:
            if os.path.exists(self._cache_file):
                with open(self._cache_file, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception as e:
            logger.warning(f"[Nightlight] 缓存读取失败: {e}")
        return {}

    def _save_cache(self, data: Dict):
        """保存缓存到本地"""
        from storage.repository import current_task
        if current_task() is not None:
            return
        try:
            with open(self._cache_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.warning(f"[Nightlight] 缓存写入失败: {e}")

    def _cache_ttl(self) -> int:
        """缓存有效期（秒）。

        config.yaml 里早就写了 nightlight.cache_days，但此前没有任何代码读它——
        改这个值不会有任何效果，属于静默失效的配置旋钮。现在接上，
        默认值与原先的硬编码一致，所以不改变现有行为。
        """
        try:
            days = float(((self._cfg or {}).get('nightlight') or {}).get('cache_days') or 0)
        except (TypeError, ValueError):
            days = 0
        return int(days * 24 * 3600) if days > 0 else _CACHE_TTL

    def _is_cache_valid(self) -> bool:
        """检查缓存是否在有效期内"""
        if not isinstance(self._cache, dict) or self._cache.get('quality') != 'proxy':
            return False
        fetched = self._cache.get("fetched_at")
        if not fetched:
            return False
        try:
            fetch_time = datetime.fromisoformat(fetched)
            age = (datetime.now() - fetch_time).total_seconds()
            return 0 <= age < self._cache_ttl()
        except Exception:
            return False

    def _update_cache(self, result: Dict):
        """更新缓存"""
        with self._lock:
            self._cache = result
            self._save_cache(result)


# ============================================================
# 单例
# ============================================================
_instance = None
_instance_lock = threading.Lock()


def get_nightlight_crawler() -> NightlightCrawler:
    """获取单例"""
    global _instance
    if _instance is None:
        with _instance_lock:
            if _instance is None:
                _instance = NightlightCrawler()
    return _instance
