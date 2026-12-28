# -*- coding: utf-8 -*-
"""
REST 接口模块

提供 /api/charts、/api/crawl、/api/rankings、/api/trend、/api/compare、/api/status 六个接口。
被 app.py 注册为蓝图；统一返回 JSON，错误形如 {"error": "说明"}。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

from flask import Blueprint, Response

# ==============================================================================
# 蓝图定义
# ==============================================================================
bp = Blueprint("api", __name__, url_prefix="/api")


# ==============================================================================
# 接口（占位）
# ==============================================================================
@bp.get("/charts")
def get_charts() -> Response:
    """GET /api/charts：返回三家全部可抓榜单列表。

    调用者: 前端 client.js :: listCharts
    TODO: 实现待确认（返回结构 [{platform, chart_key, chart_name, key}]）。
    """
    raise NotImplementedError


@bp.post("/crawl")
def post_crawl() -> Response:
    """POST /api/crawl：按请求体 {"charts": ["qq:hot", ...]} 抓取并返回 CrawlResult。

    调用者: 前端 client.js :: crawl
    注意: 同步执行，可能耗时较长（前端显示加载状态）
    TODO: 实现待确认（参数校验与错误码）。
    """
    raise NotImplementedError


@bp.get("/rankings")
def get_rankings() -> Response:
    """GET /api/rankings?platform=&chart_key=：返回最新一批榜单数据。

    调用者: 前端 client.js :: getRankings
    TODO: 实现待确认（返回 [{..., fetched_at}] 与 total）。
    """
    raise NotImplementedError


@bp.get("/trend")
def get_trend() -> Response:
    """GET /api/trend?platform=&chart_key=&title=：返回单曲历史名次序列。

    调用者: 前端 client.js :: getTrend
    TODO: 实现待确认。
    """
    raise NotImplementedError


@bp.get("/compare")
def get_compare() -> Response:
    """GET /api/compare：返回跨平台同曲对比数据。

    调用者: 前端 client.js :: getCompare
    TODO: 实现待确认。
    """
    raise NotImplementedError


@bp.get("/status")
def get_status() -> Response:
    """GET /api/status：返回 {"last_updated": "YYYY-MM-DD HH:MM:SS" | null}。

    调用者: 前端 client.js :: getStatus（页面顶部显示最新更新时间）
    TODO: 实现待确认。
    """
    raise NotImplementedError