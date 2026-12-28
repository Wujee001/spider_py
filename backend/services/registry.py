# -*- coding: utf-8 -*-
"""
适配器注册表模块

管理平台 → 适配器实例的映射，汇总全部可选榜单，解析前端提交的勾选 key（platform:chart_key）。
被 api/routes.py（/api/charts）与 services/crawler.py 调用。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

from typing import Optional

from backend.models import ChartInfo


# ==============================================================================
# 对外函数（占位）
# ==============================================================================
def get_adapters() -> dict:
    """返回 {platform: adapter实例} 字典（qq / netease / kugou）。

    调用者: list_all_charts, resolve_charts, services/crawler.py
    TODO: 实现待确认（实例化时机、缓存策略）。
    """
    raise NotImplementedError


def list_all_charts() -> list[ChartInfo]:
    """汇总全部平台的可抓榜单列表（供 GET /api/charts）。

    调用者: api/routes.py :: get_charts
    TODO: 实现待确认（单平台出错时是否跳过）。
    """
    raise NotImplementedError


def resolve_charts(selected: Optional[list[str]]) -> list[tuple[str, str]]:
    """把前端勾选的 key 列表解析成 (platform, chart_key) 列表；非法 key 忽略并 WARN。

    调用者: api/routes.py :: post_crawl, services/crawler.py :: crawl_charts
    TODO: 实现待确认（selected 为空时的默认行为：全抓还是报错）。
    """
    raise NotImplementedError