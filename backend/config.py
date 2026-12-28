# -*- coding: utf-8 -*-
"""
配置加载模块

读取 config/config.yaml（不存在则回退内置默认值），产出 AppConfig 供 app.py / run.py 使用。
配置项全部来自 YAML，不在业务代码里写死路径。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

import copy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

import yaml


# ==============================================================================
# 配置数据结构
# ==============================================================================
@dataclass
class RequestConfig:
    """网络请求相关配置。"""

    timeout: float = 10.0
    retries: int = 3
    delay: float = 0.5
    user_agent: str = "Mozilla/5.0"


@dataclass
class AppConfig:
    """应用总配置。"""

    host: str = "127.0.0.1"
    port: int = 5000
    auto_open: bool = True
    data_file: str = "data/rankings.csv"
    log_level: str = "INFO"
    log_file: str = "logs/mln_spider.log"
    request: RequestConfig = field(default_factory=RequestConfig)
    chart_selection: list[str] = field(default_factory=list)


# ==============================================================================
# 对外函数（占位）
# ==============================================================================
def default_config() -> dict[str, Any]:
    """返回内置默认配置字典。

    调用者: load_config
    每次调用返回全新字典（改一份不影响下一份）；其中的路径均为相对项目根。

    返回:
        dict: 结构为 server / storage / log / request / chart_selection 两层嵌套。
    """
    return {
        "server": {
            "host": "127.0.0.1",
            "port": 5000,
            "auto_open": True,
        },
        "storage": {
            "data_file": "data/rankings.csv",
        },
        "log": {
            "level": "INFO",
            "file": "logs/mln_spider.log",
        },
        "request": {
            "timeout": 10.0,
            "retries": 3,
            "delay": 0.5,
            "user_agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0 Safari/537.36"
            ),
        },
        "chart_selection": [],
    }


def _merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """把用户配置 override 递归合并到默认配置 base 上，返回新字典。

    调用者: load_config
    规则: 同名且两边都是 dict → 递归合并；同名但类型对不上 → override 整块覆盖；
          只在 override 里有的键 → 追加；list 等非 dict 值整块替换。不修改入参。

    参数:
        base: 默认配置字典。
        override: 用户配置字典（可只写部分键）。

    返回:
        dict: 合并后的新字典。

    抛出:
        ValueError: base 或 override 不是 dict 时。
    """
    if not isinstance(base, dict):
        raise ValueError("配置合并失败：base 必须是 dict，实际为 %s" % type(base).__name__)
    if not isinstance(override, dict):
        raise ValueError("配置合并失败：override 必须是 dict，实际为 %s" % type(override).__name__)

    merged: dict[str, Any] = {}
    for key, base_value in base.items():
        if key in override:
            over_value = override[key]
            if isinstance(base_value, dict) and isinstance(over_value, dict):
                merged[key] = _merge(base_value, over_value)
            else:
                merged[key] = copy.deepcopy(over_value)
        else:
            merged[key] = copy.deepcopy(base_value)

    for key, over_value in override.items():
        if key not in base:
            merged[key] = copy.deepcopy(over_value)

    return merged


def load_config(path: Optional[str] = None) -> AppConfig:
    """读取 YAML 配置并转换为 AppConfig；文件不存在时用默认值。

    调用者: backend/app.py :: create_app, run.py :: main
    路径规则: path 为空用 config/config.yaml；相对路径按项目根解析，不依赖当前工作目录。

    参数:
        path: 配置文件路径（str）或 None。

    返回:
        AppConfig: 合并默认值后的完整配置对象。

    抛出:
        ValueError: YAML 语法错误、顶层不是键值对、字段类型无法转换时（消息带文件路径）。
    """
    project_root = Path(__file__).resolve().parents[1]
    cfg_path = Path(path) if path is not None else Path("config") / "config.yaml"
    if not cfg_path.is_absolute():
        cfg_path = project_root / cfg_path

    merged = default_config()

    if cfg_path.exists():
        try:
            with cfg_path.open("r", encoding="utf-8") as fh:
                user_cfg = yaml.safe_load(fh)
        except yaml.YAMLError as exc:
            raise ValueError("配置文件解析失败（YAML 语法错误）：%s" % cfg_path) from exc

        if user_cfg is None:
            user_cfg = {}
        if not isinstance(user_cfg, dict):
            raise ValueError("配置文件顶层必须是键值对结构：%s" % cfg_path)

        merged = _merge(merged, user_cfg)

    try:
        server = merged["server"]
        storage = merged["storage"]
        log = merged["log"]
        req = merged["request"]
        request_cfg = RequestConfig(
            timeout=float(req["timeout"]),
            retries=int(req["retries"]),
            delay=float(req["delay"]),
            user_agent=str(req["user_agent"]),
        )
        config = AppConfig(
            host=str(server["host"]),
            port=int(server["port"]),
            auto_open=bool(server["auto_open"]),
            data_file=str(storage["data_file"]),
            log_level=str(log["level"]),
            log_file=str(log["file"]),
            request=request_cfg,
            chart_selection=list(merged["chart_selection"] or []),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("配置字段类型或名称有误：%s（%s）" % (cfg_path, exc)) from exc

    return config