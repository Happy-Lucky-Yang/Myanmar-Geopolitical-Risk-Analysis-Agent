# -*- coding: utf-8 -*-
"""启动配置校验契约：错配置必须快速失败并说清原因，而不是运行期难懂的爆掉。"""
import pytest

from utils import config as cfgmod


@pytest.fixture
def cfg_file(tmp_path, monkeypatch):
    def _write(text):
        path = tmp_path / "config.yaml"
        path.write_text(text, encoding="utf-8")
        monkeypatch.setenv("CONFIG_PATH", str(path))
        cfgmod.reset_config()
        return path
    yield _write
    cfgmod.reset_config()


def test_empty_config_fails_fast_with_clear_message(cfg_file):
    cfg_file("")
    with pytest.raises(ValueError, match="配置文件为空"):
        cfgmod.load_config()


def test_non_mapping_root_fails_fast(cfg_file):
    cfg_file("- just\n- a\n- list\n")
    with pytest.raises(ValueError, match="映射"):
        cfgmod.load_config()


def test_negative_or_non_numeric_weight_rejected(cfg_file):
    cfg_file("risk_weights:\n  conflict_frequency: -0.3\n  sentiment_avg: 1.3\n")
    with pytest.raises(ValueError, match="非负数"):
        cfgmod.load_config()


def test_zero_sum_weights_rejected(cfg_file):
    cfg_file("risk_weights:\n  conflict_frequency: 0\n")
    with pytest.raises(ValueError, match="大于零"):
        cfgmod.load_config()


def test_keyword_list_type_enforced(cfg_file):
    cfg_file("conflict_keywords:\n  zh: 冲突\n")
    with pytest.raises(ValueError, match="字符串列表"):
        cfgmod.load_config()


def test_boot_crawl_must_be_bool(cfg_file):
    cfg_file("scheduler:\n  boot_crawl: yes-please\n")
    with pytest.raises(ValueError, match="布尔"):
        cfgmod.load_config()


def test_page_size_and_cache_days_type_enforced(cfg_file):
    cfg_file("knowledge_base:\n  default_page_size: 0\n")
    with pytest.raises(ValueError, match="正整数"):
        cfgmod.load_config()
    cfg_file("nightlight:\n  cache_days: -1\n")
    with pytest.raises(ValueError, match="正数"):
        cfgmod.load_config()


def test_valid_config_still_loads(cfg_file):
    cfg_file("risk_weights:\n  conflict_frequency: 0.6\n  sentiment_avg: 0.4\n"
             "conflict_keywords:\n  zh: [冲突]\n  en: [conflict]\n"
             "scheduler:\n  boot_crawl: false\n")
    cfg = cfgmod.load_config()
    assert cfg["risk_weights"]["conflict_frequency"] == 0.6
    assert cfg["scheduler"]["boot_crawl"] is False
