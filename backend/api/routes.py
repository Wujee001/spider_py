# -*- coding: utf-8 -*-
"""
REST 接口模块

提供 /api/charts、/api/crawl、/api/selection、/api/rankings、/api/trend、/api/compare、/api/status、/api/chat 八个接口。
被 app.py 注册为蓝图；统一返回 JSON，错误形如 {"error": "说明"}。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

import math

from mlnlog import MLN_LOG_WARN
from flask import Blueprint, Response, current_app, jsonify, request

from backend.adapters.base import AdapterError
from backend.config import load_config
from backend.models import SongRecord
from backend.services import analysis, chat, crawler, registry, storage
from backend.services.scheduler import crawl_scheduler

# ==============================================================================
# 蓝图定义
# ==============================================================================
bp = Blueprint("api", __name__, url_prefix="/api")


def _records_from_df(df, platform: str, chart_key: str) -> tuple[list[SongRecord], str, str]:
    """把 storage.load_latest 返回的 DataFrame 转成 SongRecord 列表，并带出榜单名与更新时间。"""
    records: list[SongRecord] = []
    chart_name = ""
    fetched_at = ""
    for row in df.to_dict(orient="records"):
        score = row.get("score")
        if score is None or (isinstance(score, float) and math.isnan(score)):
            score_value = None
        else:
            score_value = float(score)
        record = SongRecord(
            platform=str(row.get("platform") or platform),
            chart_key=str(row.get("chart_key") or chart_key),
            chart_name=str(row.get("chart_name") or ""),
            rank=int(row.get("rank") or 0),
            title=str(row.get("title") or ""),
            artist=str(row.get("artist") or ""),
            score=score_value,
            fetched_at=str(row.get("fetched_at") or ""),
            batch_id=str(row.get("batch_id") or ""),
        )
        records.append(record)
        if not chart_name:
            chart_name = record.chart_name
        if not fetched_at:
            fetched_at = record.fetched_at
    return records, chart_name, fetched_at


# ==============================================================================
# 接口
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

    调用者: API 调试/手动调用（前端当前不再调用，页面通过后台调度静默更新）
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


@bp.post("/selection")
def post_selection() -> Response:
    """POST /api/selection：同步前端当前勾选的榜单给后台调度器。

    调用者: 前端 client.js :: setSelection
    请求体: {"charts": ["qq:hot", ...]}；非法 key 忽略，空数组表示暂停后台抓取。
    返回: {"charts": [合法 key 列表], "total": N}；请求体非法 → 400。
    """
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or not isinstance(body.get("charts"), list):
        return (
            jsonify({"error": "请求体需为 JSON 对象，形如 {\"charts\": [\"qq:hot\"]}"}),
            400,
        )
    pairs = registry.resolve_charts(body["charts"])
    keys = ["%s:%s" % (platform, chart_key) for platform, chart_key in pairs]
    crawl_scheduler.set_selection(keys)
    return jsonify({"charts": keys, "total": len(keys)})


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

    song_records, _, fetched_at = _records_from_df(df, platform, chart_key)
    records = [record.to_dict() for record in song_records]
    summary = analysis.summarize_chart(song_records)
    return jsonify(
        {
            "platform": platform,
            "chart_key": chart_key,
            "total": len(records),
            "fetched_at": fetched_at or None,
            "records": records,
            "summary": summary,
        }
    )


@bp.get("/trend")
def get_trend() -> Response:
    """GET /api/trend?platform=&chart_key=&title=&artist=&days=：返回单曲近 days 天按日名次序列。

    调用者: 前端 client.js :: getTrend
    参数: artist 可选（传了则按歌名+歌手匹配，避免同名歌曲串数据）；days 可选，默认 7，允许 1–365 的整数。
    说明: QQ/酷狗在近 30 天内缺失本地快照的日期会按需抓取平台历史榜单；
          网易云无公开历史接口，仅展示本地快照；抓取失败自动降级为本地快照。
    返回: {"platform", "chart_key", "title", "artist", "days", "total", "note", "points": [{date, fetched_at, rank, source}]}；
          缺参数或 days 非法 → 400；窗口内无数据 → total=0、points=[]。
    """
    platform = (request.args.get("platform") or "").strip()
    chart_key = (request.args.get("chart_key") or "").strip()
    title = (request.args.get("title") or "").strip()
    artist = (request.args.get("artist") or "").strip()
    if not platform or not chart_key or not title:
        return jsonify({"error": "缺少参数 platform / chart_key / title"}), 400

    raw_days = (request.args.get("days") or "").strip()
    if raw_days:
        try:
            days = int(raw_days)
        except ValueError:
            return jsonify({"error": "days 需为 1–365 的整数"}), 400
        if days < 1 or days > 365:
            return jsonify({"error": "days 需为 1–365 的整数"}), 400
    else:
        days = 7

    config = current_app.config.get("APP_CONFIG") or load_config()
    local_points = analysis.song_trend(
        config.data_file, platform, chart_key, title, days, artist=artist or None
    )
    present_dates = {p["date"] for p in local_points if p.get("rank") is not None}

    remote_ranks: dict[str, int] = {}
    note = ""
    if platform == "netease":
        note = "网易云暂无历史榜单接口，仅展示本地抓取快照"
    elif platform in ("qq", "kugou"):
        if days > 30:
            if len(present_dates) < days:
                note = "仅近 30 天支持按需抓取平台历史，更早日期仅展示本地快照"
        elif len(present_dates) < days:
            adapter = registry.get_adapters().get(platform)
            if adapter is not None:
                try:
                    remote_ranks = adapter.fetch_song_history(
                        chart_key,
                        title,
                        days=days,
                        skip_dates=present_dates,
                        artist=artist or None,
                    )
                except AdapterError as exc:
                    MLN_LOG_WARN(
                        "单曲趋势历史回填失败（%s:%s %s），已降级为本地快照：%s",
                        platform,
                        chart_key,
                        title,
                        exc,
                    )
                    note = "平台历史榜单抓取失败，仅展示本地快照"

    points = (
        analysis.song_trend(
            config.data_file,
            platform,
            chart_key,
            title,
            days,
            remote_ranks=remote_ranks,
            artist=artist or None,
        )
        if remote_ranks
        else local_points
    )
    return jsonify(
        {
            "platform": platform,
            "chart_key": chart_key,
            "title": title,
            "artist": artist or None,
            "days": days,
            "total": len([p for p in points if p["rank"] is not None]),
            "note": note,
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
    """GET /api/status：返回最新数据时间与后台静默更新状态。

    调用者: 前端 client.js :: getStatus（页面顶部显示最新更新时间）
    返回: {"last_updated": "YYYY-MM-DD HH:MM:SS" | null, "scheduler": {...}}
    """
    config = current_app.config.get("APP_CONFIG") or load_config()
    return jsonify(
        {
            "last_updated": storage.get_last_updated(config.data_file),
            "scheduler": crawl_scheduler.snapshot(),
        }
    )


@bp.post("/chat")
def post_chat() -> Response:
    """POST /api/chat：基于当前榜单数据与用户多轮对话。

    调用者: 前端 client.js :: chat（ChatPanel 组件）
    请求体: {"platform": "qq", "chart_key": "hot",
             "messages": [{"role": "user", "content": "第一名是谁？"}]}
    说明: 调用大模型，保留最后 20 条合法消息，单条最多 2000 字；
          上下文包含当前榜单、三平台各榜最新记录、各榜收录数量与命中歌曲近 7 天本地快照。
    返回: {reply, model, platform, chart_key, chart_name, total}；
          请求体非法 → 400；未配置密钥 → 402；上游鉴权/额度/限流或失败 → 对应错误码。
    """
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"error": "请求体需为 JSON 对象"}), 400

    platform = str(body.get("platform") or "").strip()
    chart_key = str(body.get("chart_key") or "").strip()
    if not platform or not chart_key:
        return jsonify({"error": "缺少参数 platform / chart_key"}), 400

    raw_messages = body.get("messages")
    if not isinstance(raw_messages, list) or not raw_messages:
        return jsonify({"error": "messages 需为非空数组"}), 400

    messages: list[dict[str, str]] = []
    for item in raw_messages[-20:]:
        if not isinstance(item, dict):
            continue
        role = item.get("role")
        content = str(item.get("content") or "").strip()
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": content[:2000]})
    if not messages or messages[-1]["role"] != "user":
        return jsonify({"error": "messages 最后一条需为用户消息"}), 400

    config = current_app.config.get("APP_CONFIG") or load_config()
    if not (config.llm.api_key or "").strip():
        return jsonify({"error": "未配置大模型密钥：请在项目根目录的 .env 中设置 LLM_API_KEY"}), 402

    df = storage.load_latest(config.data_file, platform, chart_key)
    records, chart_name, fetched_at = _records_from_df(df, platform, chart_key)
    all_df = storage.load_all_latest(config.data_file)
    all_records, _, _ = _records_from_df(all_df, "", "")

    def history_loader(record: SongRecord) -> list[dict]:
        """取某首歌近 7 天本地按日名次，供大模型回答“这几天排名变化”。"""
        return analysis.song_trend(
            config.data_file,
            record.platform,
            str(record.chart_key),
            record.title,
            days=7,
            artist=record.artist or None,
        )

    try:
        data = chat.chat_reply(
            config.llm,
            platform,
            chart_key,
            chart_name or chart_key,
            fetched_at,
            records,
            messages,
            all_records=all_records,
            history_loader=history_loader,
        )
    except chat.LLMKeyMissingError as exc:
        return jsonify({"error": str(exc)}), 402
    except chat.LLMCallError as exc:
        return jsonify({"error": str(exc)}), exc.status_code
    return jsonify(data)