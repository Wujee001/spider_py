# -*- coding: utf-8 -*-
"""
配置加载模块

读取 config/config.yaml（不存在则回退内置默认值），产出 AppConfig 供 app.py / run.py 使用。
内置默认值，可由 config/config.yaml 与 .env/环境变量覆盖。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

import copy
import os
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
class LLMConfig:
    """大模型接口配置（OpenAI 兼容格式）；api_key 为空时问答接口返回 402。"""

    api_key: str = ""
    base_url: str = "https://api.xkiro.com/v1"
    model: str = "qwen/qwen3.7-flash:free"
    timeout: float = 30.0


@dataclass
class AppConfig:
    """应用总配置。"""

    host: str = "127.0.0.1"
    port: int = 5000
    auto_open: bool = True
    data_file: str = "data/rankings.db"
    log_level: str = "INFO"
    log_file: str = "logs/mln_spider.log"
    schedule_enabled: bool = True
    schedule_interval: float = 15.0
    request: RequestConfig = field(default_factory=RequestConfig)
    llm: LLMConfig = field(default_factory=LLMConfig)


# ==============================================================================
# 内部函数
# ==============================================================================
def _load_dotenv(path: Path) -> None:
    """读取项目根 .env 并写入环境变量（已存在的环境变量不覆盖）。

    说明: 仅解析 KEY=VALUE 行，忽略空行与 # 注释；不依赖第三方库。
          用 setdefault 保证系统环境变量优先于 .env。
    """
    if not path.is_file():
        return
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return
    for line in lines:
        text = line.strip()
        if not text or text.startswith("#") or "=" not in text:
            continue
        key, value = text.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if key:
            os.environ.setdefault(key, value)


# ==============================================================================
# 对外函数
# ==============================================================================
def default_config() -> dict[str, Any]:
    """返回内置默认配置字典。

    调用者: load_config
    每次调用返回全新字典（改一份不影响下一份）；其中的路径均为相对项目根。

    返回:
        dict: 结构为 server / storage / log / scheduler / request / llm 两层嵌套。
    """
    return {
        "server": {
            "host": "127.0.0.1",
            "port": 5000,
            "auto_open": True,
        },
        "storage": {
            "data_file": "data/rankings.db",
        },
        "log": {
            "level": "INFO",
            "file": "logs/mln_spider.log",
        },
        "scheduler": {
            "enabled": True,
            "interval": 15.0,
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
        "llm": {
            "api_key": "",
            "base_url": "https://api.xkiro.com/v1",
            "model": "qwen/qwen3.7-flash:free",
            "timeout": 30.0,
        },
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

    调用者: backend/app.py :: create_app
    路径规则: path 为空用 config/config.yaml；相对路径按项目根解析，不依赖当前工作目录。

    参数:
        path: 配置文件路径（str）或 None。

    返回:
        AppConfig: 合并默认值后的完整配置对象。

    抛出:
        ValueError: YAML 语法错误、顶层不是键值对、字段类型无法转换时（消息带文件路径）。
    """
    project_root = Path(__file__).resolve().parents[1]
    _load_dotenv(project_root / ".env")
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
        scheduler = merged.get("scheduler", {})
        req = merged["request"]
        llm = merged.get("llm", {})
        request_cfg = RequestConfig(
            timeout=float(req["timeout"]),
            retries=int(req["retries"]),
            delay=float(req["delay"]),
            user_agent=str(req["user_agent"]),
        )
        llm_cfg = LLMConfig(
            api_key=str(os.environ.get("LLM_API_KEY") or llm.get("api_key") or ""),
            base_url=str(os.environ.get("LLM_BASE_URL") or llm.get("base_url") or LLMConfig.base_url),
            model=str(os.environ.get("LLM_MODEL") or llm.get("model") or LLMConfig.model),
            timeout=float(os.environ.get("LLM_TIMEOUT") or llm.get("timeout") or 30.0),
        )
        config = AppConfig(
            host=str(server["host"]),
            port=int(server["port"]),
            auto_open=bool(server["auto_open"]),
            data_file=str(storage["data_file"]),
            log_level=str(log["level"]),
            log_file=str(log["file"]),
            schedule_enabled=bool(scheduler.get("enabled", True)),
            schedule_interval=float(scheduler.get("interval", 15.0)),
            request=request_cfg,
            llm=llm_cfg,
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("配置字段类型或名称有误：%s（%s）" % (cfg_path, exc)) from exc

    return config