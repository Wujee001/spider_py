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

from dataclasses import dataclass, field
from typing import Any, Optional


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
    TODO: 实现细节待确认（默认值的来源与结构）。
    """
    raise NotImplementedError


def _merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """把用户配置递归合并到默认配置上（override 覆盖 base）。

    调用者: load_config
    TODO: 实现细节待确认（嵌套字典合并、类型校验）。
    """
    raise NotImplementedError


def load_config(path: Optional[str] = None) -> AppConfig:
    """读取 YAML 配置并转换为 AppConfig；文件不存在时用默认值。

    调用者: backend/app.py :: create_app, run.py :: main
    TODO: 实现细节待确认（缺文件时的日志提示、解析失败报错）。
    """
    raise NotImplementedError