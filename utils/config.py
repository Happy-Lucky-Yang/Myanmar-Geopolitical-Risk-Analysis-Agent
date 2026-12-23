"""
utils.config - 配置加载工具
负责读取 config.yaml 并提供全局配置访问

密钥安全方案（防止真实密钥随 config.yaml 提交到开源仓库）：
  1. 启动时自动加载 .env 文件到环境变量（无需 python-dotenv 依赖）
     查找顺序: 环境变量 ENV_FILE 指定路径 > 项目根目录 .env
  2. 敏感字段（LLM/Neo4j 密钥）优先从环境变量读取，覆盖 yaml 占位符
  3. 含 "your-" 前缀的占位符值不参与覆盖（避免模板值覆盖真实配置）

推荐用法: 真实密钥只写入 .env（已被 .gitignore 拦截），config.yaml 永远保持占位符。
若 .env 存放在项目外（如私密文件夹），设置系统环境变量 ENV_FILE 指向它即可。
"""
import os
import time
import socket
import logging
import yaml
from urllib.parse import urlsplit

_config_cache = None
_env_loaded = False
_proxy_probe = {}  # 代理地址 -> (探测时刻, 是否可达)，避免每次请求都建连探测
_PROXY_PROBE_TTL = 60

# 环境变量 → config 字段的覆盖映射（仅敏感字段）
_ENV_OVERRIDES = [
    ("LLM_API_URL", "llm", "base_url"),
    ("LLM_API_KEY", "llm", "api_key"),
    ("LLM_MODEL_NAME", "llm", "model_name"),
    ("LLM_ASSISTANT_MODEL", "llm", "assistant_model"),
    ("NEO4J_URI", "neo4j", "uri"),
    ("NEO4J_USER", "neo4j", "user"),
    ("NEO4J_PASSWORD", "neo4j", "password"),
]


def _load_env_file():
    """
    轻量 .env 解析器（KEY=VALUE 每行一条，# 开头为注释）
    已存在的系统环境变量不会被覆盖（setdefault 语义）
    """
    global _env_loaded
    if _env_loaded:
        return
    _env_loaded = True

    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    candidates = [os.environ["ENV_FILE"]] if "ENV_FILE" in os.environ else [os.path.join(project_root, ".env")]

    for path in candidates:
        if not path or not os.path.exists(path):
            continue
        try:
            with open(path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, _, value = line.partition("=")
                    key = key.strip()
                    value = value.strip().strip('"').strip("'")
                    if key and value:
                        os.environ.setdefault(key, value)
        except Exception:
            pass  # .env 解析失败不应阻断启动


def _apply_env_overrides(cfg: dict):
    """用环境变量覆盖敏感配置字段（占位符值跳过）"""
    for env_key, section, field in _ENV_OVERRIDES:
        value = os.environ.get(env_key, "").strip()
        # 跳过空值与模板占位符（如 your-api-key-here / http://your-lab-server...）
        if not value or "your-" in value:
            continue
        cfg.setdefault(section, {})[field] = value


def load_config(config_path: str = None) -> dict:
    """
    加载 config.yaml 配置文件，返回配置字典。
    支持环境变量 CONFIG_PATH 覆盖默认路径；
    敏感字段（密钥）自动从 .env / 环境变量覆盖，详见模块注释。

    :param config_path: 配置文件路径，默认使用项目根目录下的 config.yaml
    :return: 配置字典
    """
    global _config_cache
    if _config_cache is not None:
        return _config_cache

    if config_path is None:
        config_path = os.environ.get("CONFIG_PATH", None)

    if config_path is None:
        # 默认：项目根目录/config.yaml
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        config_path = os.path.join(project_root, "config.yaml")

    if not os.path.exists(config_path):
        raise FileNotFoundError(f"配置文件不存在: {config_path}")

    with open(config_path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    _validate_config(cfg, config_path)

    # 密钥安全: .env 加载 + 环境变量覆盖
    _load_env_file()
    _apply_env_overrides(cfg)

    _config_cache = cfg
    return _config_cache


def _validate_config(cfg, config_path: str) -> None:
    """启动即校验配置结构，错配置快速失败并说清原因。

    此前空文件/类型错会到运行期才以难懂的 AttributeError/TypeError 爆掉；
    这里只校验“结构与类型”，不校验业务取值（业务取值由各模块自行校验）。
    """
    if cfg is None:
        raise ValueError(f"配置文件为空: {config_path}")
    if not isinstance(cfg, dict):
        raise ValueError(f"配置根节点必须是映射(mapping)，实际为 {type(cfg).__name__}: {config_path}")

    weights = cfg.get("risk_weights")
    if weights is not None:
        if not isinstance(weights, dict) or not weights:
            raise ValueError("risk_weights 必须是非空映射")
        for key, val in weights.items():
            if not isinstance(val, (int, float)) or isinstance(val, bool) or val < 0:
                raise ValueError(f"risk_weights[{key}] 必须是非负数，实际为 {val!r}")
        if sum(weights.values()) <= 0:
            raise ValueError("risk_weights 之和必须大于零")

    keywords = cfg.get("conflict_keywords")
    if keywords is not None:
        if not isinstance(keywords, dict):
            raise ValueError("conflict_keywords 必须是映射")
        for lang in ("zh", "en"):
            val = keywords.get(lang)
            if val is not None and (not isinstance(val, list)
                                    or any(not isinstance(w, str) for w in val)):
                raise ValueError(f"conflict_keywords.{lang} 必须是字符串列表")

    scheduler = cfg.get("scheduler")
    if scheduler is not None and not isinstance(scheduler, dict):
        raise ValueError("scheduler 必须是映射")
    if isinstance(scheduler, dict) and "boot_crawl" in scheduler \
            and not isinstance(scheduler["boot_crawl"], bool):
        raise ValueError("scheduler.boot_crawl 必须是布尔值")

    for section, key in (("knowledge_base", "default_page_size"),):
        block = cfg.get(section)
        if isinstance(block, dict) and key in block:
            val = block[key]
            if not isinstance(val, int) or isinstance(val, bool) or val <= 0:
                raise ValueError(f"{section}.{key} 必须是正整数，实际为 {val!r}")
    for section, key in (("nightlight", "cache_days"), ("economic", "cache_days")):
        block = cfg.get(section)
        if isinstance(block, dict) and key in block:
            val = block[key]
            if not isinstance(val, (int, float)) or isinstance(val, bool) or val <= 0:
                raise ValueError(f"{section}.{key} 必须是正数，实际为 {val!r}")


def reset_config():
    """重置配置缓存（用于热重载或测试）"""
    global _config_cache, _env_loaded
    _config_cache = None
    _env_loaded = False


def get_llm_config() -> dict:
    """获取大模型 API 配置"""
    cfg = load_config()
    return cfg.get("llm", {})


def get_crawler_config() -> dict:
    """获取爬虫配置"""
    cfg = load_config()
    return cfg.get("crawler", {})


def get_storage_config() -> dict:
    """获取数据存储配置"""
    cfg = load_config()
    return cfg.get("storage", {})


# 数据路径缓存（避免重复 makedirs）
_data_paths_cache = None


def get_data_paths() -> dict:
    """
    获取统一的数据存储路径（支持将爬取数据外置到项目外的私密目录）。

    路径优先级：
      1. 环境变量 DATA_ROOT（可写在 .env，指向项目外私密文件夹）
      2. config.yaml 中 storage.data_root
      3. 默认：项目根目录/data

    说明：爬取新闻、去重记录、缓存、处理结果等运行时产物写入此处；
    团队成果数据（如 historical_events.json）固定在项目内，不受此影响。

    :return: {"root", "raw", "processed", "external"} 绝对路径字典
    """
    global _data_paths_cache
    if _data_paths_cache is not None:
        return _data_paths_cache

    cfg = load_config()  # 触发 .env 加载
    storage = cfg.get("storage", {})

    data_root = os.environ.get("DATA_ROOT", "").strip() or storage.get("data_root", "").strip()
    # 跳过空值与模板占位符
    if data_root and "your-" not in data_root and "path\\to" not in data_root and "path/to" not in data_root:
        root = os.path.abspath(os.path.expanduser(data_root))
    else:
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        root = os.path.join(project_root, "data")

    paths = {
        "root": root,
        "raw": os.path.join(root, "raw"),
        "processed": os.path.join(root, "processed"),
        "external": os.path.join(root, "external"),
    }
    for p in (paths["raw"], paths["processed"], paths["external"]):
        os.makedirs(p, exist_ok=True)

    _data_paths_cache = paths
    return paths


def get_project_raw_dir() -> str:
    """
    获取项目内部固定的 data/raw 路径（不随 DATA_ROOT 外置）。
    仅用于团队成果数据（如 historical_events.json）等应随 git 同步的文件。
    """
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    raw_dir = os.path.join(project_root, "data", "raw")
    os.makedirs(raw_dir, exist_ok=True)
    return raw_dir


def reset_data_paths():
    """重置数据路径缓存（用于测试）"""
    global _data_paths_cache
    _data_paths_cache = None


def get_risk_weights() -> dict:
    """获取风险评分权重配置"""
    cfg = load_config()
    return cfg.get("risk_weights", {})


def get_risk_weights_v3() -> dict:
    """获取九指标三层体系（risk-v3）全局权重；未配置时由调用方回退默认值。"""
    cfg = load_config()
    return cfg.get("risk_weights_v3", {})


def get_trend_config() -> dict:
    """获取趋势分析配置"""
    cfg = load_config()
    return cfg.get("trend", {})


def get_flask_config() -> dict:
    """获取 Flask 服务配置"""
    cfg = load_config()
    return cfg.get("flask", {})


def get_gdelt_config() -> dict:
    """获取 GDELT 配置"""
    cfg = load_config()
    return cfg.get("gdelt", {})


def get_neo4j_config() -> dict:
    """获取 Neo4j 配置"""
    cfg = load_config()
    return cfg.get("neo4j", {})


def get_knowledge_base_config() -> dict:
    """文献知识库（一期元数据层）配置。

    字段：enabled / source_xlsx（文献总表源表路径）/ index_path（索引缓存路径）。
    源表属团队私密资料，位于仓库外，路径**不写入开源的 config.yaml**，改由环境变量
    KB_SOURCE_XLSX（可写在 gitignored 的 .env）提供；索引缓存默认落在
    DATA_ROOT/knowledge_base/literature_index.json（该目录已 gitignore，不入版本控制）。
    """
    cfg = load_config()
    kb = dict(cfg.get("knowledge_base", {}) or {})
    env_src = os.environ.get("KB_SOURCE_XLSX", "").strip()
    if env_src:
        kb["source_xlsx"] = env_src
    env_idx = os.environ.get("KB_INDEX_PATH", "").strip()
    if env_idx:
        kb["index_path"] = env_idx
    env_extra = os.environ.get("KB_EXTRA_RECORDS", "").strip()
    if env_extra:
        kb["extra_records_jsonl"] = env_extra
    env_hold = os.environ.get("KB_HOLDINGS_MAP", "").strip()
    if env_hold:
        kb["holdings_map_json"] = env_hold
    if not kb.get("index_path"):
        kb["index_path"] = os.path.join(get_data_paths()["root"], "knowledge_base", "literature_index.json")
    kb.setdefault("enabled", True)
    kb.setdefault("source_xlsx", "")
    return kb


def get_proxy() -> dict:
    """
    读取 HTTP 代理配置（用于访问境外数据源：GDELT / RSS 外媒 / Google News）

    优先级：PROXY 环境变量 > config.yaml 顶层 proxy；为空时返回 {}（直连）。
    国内源（缅华网等）不受影响，始终直连。

    :return: requests 可用的 proxies 字典，如 {"http": ..., "https": ...}
    """
    url = os.environ.get("PROXY", "").strip()
    if not url:
        url = str(load_config().get("proxy", "") or "").strip()
    if not url:
        return {}
    if not _local_proxy_alive(url):
        return {}
    return {"http": url, "https": url}


def _local_proxy_alive(url: str) -> bool:
    """
    本机代理（如 Clash 127.0.0.1:7890）未启动时自动降级直连：否则所有境外源会因
    ProxyError 全部失败，连本可直连的源也采不到。非本机代理不探测，原样使用。
    """
    try:
        parts = urlsplit(url)
        host, port = parts.hostname, parts.port or (443 if parts.scheme == "https" else 80)
    except ValueError:
        return True
    if host not in ("127.0.0.1", "localhost", "::1"):
        return True
    cached = _proxy_probe.get(url)
    if cached and time.time() - cached[0] < _PROXY_PROBE_TTL:
        return cached[1]
    try:
        with socket.create_connection((host, port), timeout=1):
            alive = True
    except OSError:
        alive = False
    if not alive and (not cached or cached[1]):
        logging.getLogger(__name__).warning(f"[Config] 本机代理 {url} 未启动，境外源改为直连")
    _proxy_probe[url] = (time.time(), alive)
    return alive
