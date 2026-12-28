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

import math

from flask import Blueprint, Response, current_app, jsonify, request

from backend.config import load_config
from backend.models import SongRecord
from backend.services import analysis, crawler, registry, storage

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
    返回: {"charts": [{platform, chart_key, chart_name, key}], "total": N}
    """
    charts = registry.list_all_charts()
    return jsonify(
        {
            "charts": [
                {
                    "platform": chart.platform,
                    "chart_key": chart.chart_key,
                    "chart_name": chart.chart_name,
                    "key": chart.key(),
                }
                for chart in charts
            ],
            "total": len(charts),
        }
    )


@bp.post("/crawl")
def post_crawl() -> Response:
    """POST /api/crawl：按请求体 {"charts": ["qq:hot", ...]} 抓取并返回 CrawlResult。

    调用者: 前端 client.js :: crawl
    说明: 同步执行，可能耗时较长（前端显示加载状态）。
          请求体非法 → 400；没有有效榜单 → 400；否则 200 + CrawlResult.to_dict()。
    """
    body = request.get_json(silent=True)
    if (
        not isinstance(body, dict)
        or not isinstance(body.get("charts"), list)
    ):
        return (
            jsonify({"error": "请求体需为 JSON 对象，形如 {\"charts\": [\"qq:hot\"]}"}),
            400,
        )

    config = current_app.config.get("APP_CONFIG") or load_config()
    result = crawler.crawl_charts(body["charts"], config)
    if result.total == 0 and not result.errors:
        return jsonify({"error": "未选择有效的榜单"}), 400
    return jsonify(result.to_dict())


@bp.get("/rankings")
def get_rankings() -> Response:
    """GET /api/rankings?platform=&chart_key=：返回最新一批榜单数据。

    调用者: 前端 client.js :: getRankings
    返回: {"platform", "chart_key", "total", "fetched_at", "records", "summary"}；
          缺参数 → 400；无数据 → total=0、fetched_at=None、records=[]。
    """
    platform = (request.args.get("platform") or "").strip()
    chart_key = (request.args.get("chart_key") or "").strip()
    if not platform or not chart_key:
        return jsonify({"error": "缺少参数 platform / chart_key"}), 400

    config = current_app.config.get("APP_CONFIG") or load_config()
    df = storage.load_latest(config.data_file, platform, chart_key)
    if df.empty:
        return jsonify(
            {
                "platform": platform,
                "chart_key": chart_key,
                "total": 0,
                "fetched_at": None,
                "records": [],
                "summary": analysis.summarize_chart([]),
            }
        )

    records: list[dict] = []
    for row in df.to_dict(orient="records"):
        score = row.get("score")
        if score is None or (isinstance(score, float) and math.isnan(score)):
            score_value = None
        else:
            score_value = float(score)
        records.append(
            {
                "platform": str(row.get("platform") or ""),
                "chart_key": str(row.get("chart_key") or ""),
                "chart_name": str(row.get("chart_name") or ""),
                "rank": int(row.get("rank") or 0),
                "title": str(row.get("title") or ""),
                "artist": str(row.get("artist") or ""),
                "score": score_value,
                "fetched_at": str(row.get("fetched_at") or ""),
                "batch_id": str(row.get("batch_id") or ""),
            }
        )

    fetched_at = records[0]["fetched_at"] if records else None
    summary = analysis.summarize_chart(
        [SongRecord.from_dict(item) for item in records]
    )
    return jsonify(
        {
            "platform": platform,
            "chart_key": chart_key,
            "total": len(records),
            "fetched_at": fetched_at,
            "records": records,
            "summary": summary,
        }
    )


@bp.get("/trend")
def get_trend() -> Response:
    """GET /api/trend?platform=&chart_key=&title=：返回单曲历史名次序列。

    调用者: 前端 client.js :: getTrend
    返回: {"platform", "chart_key", "title", "total", "points": [{fetched_at, rank}]}；
          缺参数 → 400；无历史 → total=0、points=[]。
    """
    platform = (request.args.get("platform") or "").strip()
    chart_key = (request.args.get("chart_key") or "").strip()
    title = (request.args.get("title") or "").strip()
    if not platform or not chart_key or not title:
        return jsonify({"error": "缺少参数 platform / chart_key / title"}), 400

    config = current_app.config.get("APP_CONFIG") or load_config()
    points = analysis.song_trend(config.data_file, platform, chart_key, title)
    return jsonify(
        {
            "platform": platform,
            "chart_key": chart_key,
            "title": title,
            "total": len(points),
            "points": points,
        }
    )


@bp.get("/compare")
def get_compare() -> Response:
    """GET /api/compare：返回跨平台同曲对比数据。

    调用者: 前端 client.js :: getCompare
    参数: batch_id（可选）、min_platforms（可选，默认 2，表示至少在几个平台在榜）
    返回: {"total", "min_platforms", "batch_id", "songs": [{title, artist, platforms, best_rank}]}
    """
    batch_id = (request.args.get("batch_id") or "").strip() or None

    raw_min = (request.args.get("min_platforms") or "").strip()
    if raw_min:
        try:
            min_platforms = int(raw_min)
        except ValueError:
            return jsonify({"error": "min_platforms 需为正整数"}), 400
        if min_platforms < 1:
            return jsonify({"error": "min_platforms 需为正整数"}), 400
    else:
        min_platforms = 2

    config = current_app.config.get("APP_CONFIG") or load_config()
    items = analysis.cross_platform_compare(config.data_file, batch_id)
    items = [item for item in items if len(item["platforms"]) >= min_platforms]

    return jsonify(
        {
            "total": len(items),
            "min_platforms": min_platforms,
            "batch_id": batch_id,
            "songs": items,
        }
    )


@bp.get("/status")
def get_status() -> Response:
    """GET /api/status：返回 {"last_updated": "YYYY-MM-DD HH:MM:SS" | null}。

    调用者: 前端 client.js :: getStatus（页面顶部显示最新更新时间）
    """
    config = current_app.config.get("APP_CONFIG") or load_config()
    return jsonify({"last_updated": storage.get_last_updated(config.data_file)})