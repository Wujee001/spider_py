# -*- coding: utf-8 -*-
"""
适配器基类模块

定义 RankAdapter 抽象基类与带重试的 JSON 请求封装 fetch_json，
所有平台适配器继承它；统一处理 UA、超时、重试、延时与日志。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

from typing import Any, Optional


# ==============================================================================
# 异常与常量
# ==============================================================================
class AdapterError(Exception):
    """适配器异常：网络失败、HTTP 非 200、返回非 JSON、解析失败。"""


DEFAULT_TIMEOUT = 10.0
DEFAULT_RETRIES = 3
DEFAULT_DELAY = 0.5


# ==============================================================================
# 请求封装（占位）
# ==============================================================================
def default_headers(user_agent: str) -> dict[str, str]:
    """构造默认请求头（User-Agent、Referer 等占位）。

    调用者: fetch_json, 各平台适配器
    TODO: 实现细节待确认（各平台需要哪些头）。
    """
    raise NotImplementedError


def fetch_json(
    url: str,
    params: Optional[dict[str, Any]] = None,
    headers: Optional[dict[str, str]] = None,
    retries: int = DEFAULT_RETRIES,
    delay: float = DEFAULT_DELAY,
    timeout: float = DEFAULT_TIMEOUT,
) -> dict[str, Any]:
    """带重试与延时的 GET，返回解析后的 JSON；失败抛 AdapterError。

    调用者: adapters/qq.py / netease.py / kugou.py
    日志: 每次重试打 WARN，最终失败打 ERROR
    TODO: 实现细节待确认（重试退避策略、延时加在哪一步）。
    """
    raise NotImplementedError


# ==============================================================================
# 适配器基类（占位）
# ==============================================================================
class RankAdapter:
    """平台榜单适配器基类：子类实现 platform / list_charts / fetch_chart。"""

    platform: str = ""

    def list_charts(self) -> list:
        """返回该平台全部可抓榜单的 ChartInfo 列表。

        调用者: services/registry.py :: list_all_charts
        TODO: 子类实现。
        """
        raise NotImplementedError

    def fetch_chart(self, chart_key: str) -> list:
        """抓取指定榜单，返回 list[SongRecord]。

        调用者: services/crawler.py :: crawl_one
        TODO: 子类实现。
        """
        raise NotImplementedError