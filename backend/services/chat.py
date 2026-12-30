# -*- coding: utf-8 -*-
"""
AI 榜单问答模块

把当前榜单最新数据、三平台全库检索结果与命中歌曲近 7 天本地快照作为上下文，
连同用户多轮对话一起发送给 OpenAI 兼容大模型接口。
不做本地兜底：未配置密钥返回 402，调用失败返回对应错误，由接口层转成 JSON 错误。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

from typing import Any, Callable, Optional

import requests
from mlnlog import MLN_LOG_INFO

from backend.config import LLMConfig
from backend.models import SongRecord

PLATFORM_LABELS = {"qq": "QQ音乐", "netease": "网易云音乐", "kugou": "酷狗音乐"}


class LLMKeyMissingError(Exception):
    """未配置 LLM_API_KEY 时抛出（HTTP 402）。"""

    status_code = 402


class LLMCallError(Exception):
    """大模型调用失败时抛出；status_code 为建议返回给前端的状态码。"""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.status_code = status_code


# ==============================================================================
# 内部函数
# ==============================================================================
def _last_user_message(messages: list[dict[str, str]]) -> str:
    """返回对话历史中最后一条用户消息（无则空串）。"""
    for item in reversed(messages):
        if item.get("role") == "user":
            return str(item.get("content") or "").strip()
    return ""


def _match_records(
    text: str,
    all_records: list[SongRecord],
    limit: int,
) -> list[SongRecord]:
    """按问题文本匹配全库记录中的歌名或歌手（忽略大小写），最多返回 limit 条。"""
    q = (text or "").strip().lower()
    if not q:
        return []
    matched: list[SongRecord] = []
    seen: set[tuple[str, str, str, int]] = set()
    for record in all_records:
        title = (record.title or "").strip().lower()
        artist = (record.artist or "").strip().lower()
        hit = (len(title) >= 2 and title in q) or (
            len(artist) >= 2 and artist != "未知歌手" and artist in q
        )
        if not hit:
            continue
        key = (record.platform, record.chart_name, record.title, record.rank)
        if key in seen:
            continue
        seen.add(key)
        matched.append(record)
        if len(matched) >= limit:
            break
    return matched


def _retrieval_context(
    question: str,
    all_records: list[SongRecord],
    history_loader: Optional[Callable[[SongRecord], list[dict[str, Any]]]] = None,
    limit: int = 60,
) -> str:
    """跨榜单检索上下文：命中问题中歌手/歌名的记录 + 近 7 天快照名次 + 各榜收录歌曲数 + 榜首速览。

    调用者: chat_reply
    说明: 用问题文本匹配全库最新记录的歌名或歌手（忽略大小写）；
          对命中歌曲调用 history_loader 取本地近 7 天按日名次，供模型回答排名变化；
          没有命中时明确写入“未找到”，避免模型臆测；榜单过多时速览最多取 80 个榜。
    """
    if not all_records:
        return ""

    parts: list[str] = []
    matched = _match_records(question, all_records, limit)

    if matched:
        lines = [
            "{}「{}」第 {} 名：{}《{}》".format(
                PLATFORM_LABELS.get(r.platform, r.platform),
                r.chart_name or r.chart_key,
                r.rank,
                r.artist,
                r.title,
            )
            for r in matched
        ]
        parts.append("问题中提到的歌手/歌名在全库最新榜单中的命中记录（最多 {} 条）：\n{}".format(
            limit, "\n".join(lines)
        ))

        if history_loader is not None:
            trend_lines: list[str] = []
            seen_trend: set[tuple[str, str, str, str]] = set()
            for record in matched[:20]:
                key = (
                    record.platform,
                    str(record.chart_key),
                    record.title,
                    record.artist,
                )
                if key in seen_trend:
                    continue
                seen_trend.add(key)
                try:
                    points = history_loader(record) or []
                except Exception:
                    continue
                ranks = [p for p in points if p.get("rank") is not None]
                if not ranks:
                    continue
                desc = "；".join(
                    "{} 第{}名".format(str(p.get("date") or "")[5:], p.get("rank"))
                    for p in ranks
                )
                trend_lines.append(
                    "{}「{}」{}《{}》近期本地快照：{}".format(
                        PLATFORM_LABELS.get(record.platform, record.platform),
                        record.chart_name or record.chart_key,
                        record.artist,
                        record.title,
                        desc,
                    )
                )
            if trend_lines:
                parts.append("命中歌曲近 7 天本地快照名次（按日期）：\n" + "\n".join(trend_lines))
    elif question and question.strip():
        parts.append("全库检索：未在已抓取的三平台榜单中找到问题提到的歌手或歌名。")

    latest_top: dict[tuple[str, str], SongRecord] = {}
    chart_counts: dict[tuple[str, str], list] = {}
    for record in all_records:
        key = (record.platform, str(record.chart_key))
        old = latest_top.get(key)
        if old is None or record.rank < old.rank:
            latest_top[key] = record
        entry = chart_counts.get(key)
        if entry is None:
            chart_counts[key] = [record.chart_name or record.chart_key, 1]
        else:
            entry[1] += 1
    if chart_counts:
        grouped: dict[str, list[str]] = {}
        for (platform, _chart_key), (chart_name, count) in sorted(chart_counts.items()):
            label = PLATFORM_LABELS.get(platform, platform)
            grouped.setdefault(label, []).append("「{}」{} 首".format(chart_name, count))
        lines = [
            "{}：{}".format(label, "、".join(items))
            for label, items in grouped.items()
        ]
        parts.append(
            "各榜最新快照收录歌曲数（共 {} 个榜）：\n{}".format(
                len(chart_counts), "\n".join(lines)
            )
        )
    if latest_top:
        tops = sorted(
            latest_top.values(),
            key=lambda r: (r.platform, str(r.chart_key)),
        )[:80]
        lines = [
            "{}「{}」榜首：{}《{}》".format(
                PLATFORM_LABELS.get(r.platform, r.platform),
                r.chart_name or r.chart_key,
                r.artist,
                r.title,
            )
            for r in tops
        ]
        parts.append("各榜最新榜首速览（共 {} 个榜）：\n{}".format(len(latest_top), "\n".join(lines)))

    return "\n\n".join(parts)


def _chart_context(
    platform: str,
    chart_name: str,
    fetched_at: str,
    records: list[SongRecord],
) -> str:
    """把榜单记录拼成给大模型阅读的紧凑文本（全量榜单，每行一首）。"""
    label = PLATFORM_LABELS.get(platform, platform)
    ordered = sorted(records, key=lambda r: r.rank)
    lines = [
        "{}. {} — {}".format(r.rank, r.title, r.artist) for r in ordered
    ]
    header = "平台：{}｜榜单：{}｜更新时间：{}｜共 {} 首\n榜单数据（名次. 歌名 — 歌手）：\n".format(
        label, chart_name or "榜单", fetched_at or "未知", len(ordered)
    )
    return header + "\n".join(lines)


def _upstream_error_message(response: requests.Response) -> str:
    """从大模型 HTTP 错误响应里提取简短可读信息，不包含请求头与密钥。"""
    try:
        payload = response.json()
        error = payload.get("error")
        if isinstance(error, dict):
            return str(error.get("message") or error)[:200]
        if error:
            return str(error)[:200]
    except ValueError:
        pass
    return (response.text or "").strip()[:200] or "无响应内容"


# ==============================================================================
# 对外函数
# ==============================================================================
def chat_reply(
    config: LLMConfig,
    platform: str,
    chart_key: str,
    chart_name: str,
    fetched_at: str,
    records: list[SongRecord],
    messages: list[dict[str, str]],
    all_records: Optional[list[SongRecord]] = None,
    history_loader: Optional[Callable[[SongRecord], list[dict[str, Any]]]] = None,
) -> dict[str, Any]:
    """根据当前榜单数据 + 全库检索结果回答用户问题，支持多轮对话。

    调用者: api/routes.py :: post_chat
    输入: LLMConfig、榜单元信息、当前榜单记录、对话历史 [{role, content}]、
          全库各榜最新记录 all_records（用于跨榜单检索，可省略）、
          history_loader（按记录取本地近 7 天按日名次，可省略）
    返回: {reply, model, platform, chart_key, chart_name, total}；不含密钥
    异常: LLMKeyMissingError（未配置密钥）或 LLMCallError（请求/HTTP/解析失败）
    日志: 成功 INFO（不打印密钥）
    """
    api_key = (config.api_key or "").strip()
    if not api_key:
        raise LLMKeyMissingError(
            "未配置大模型密钥：请在项目根目录的 .env 中设置 LLM_API_KEY"
        )

    if not records:
        raise LLMCallError("该榜单暂无数据，请先点击「更新数据」抓取一次", 404)

    question = _last_user_message(messages)
    context = _chart_context(platform, chart_name, fetched_at, records)
    retrieval = _retrieval_context(question, all_records or [], history_loader=history_loader)
    system_content = (
        "你是音乐榜单助手。只能依据下面给出的榜单数据回答用户问题；"
        "问某位歌手或某首歌在哪些榜单上榜、哪个平台排名更高、各平台榜首是谁时，"
        "优先使用【跨榜检索】里的命中记录与榜首速览；"
        "用户问每个榜有几首歌、各榜收录数量时，使用【各榜最新快照收录歌曲数】如实回答；"
        "问这几天排名变化时，使用【近 7 天本地快照名次】逐日对比，"
        "只有一天或没有历史快照时如实说明暂无足够历史数据；如果数据中没有相关信息，"
        "请明确说明当前抓取的榜单数据中没有，不要编造。回答简洁自然，控制在 200 字以内。\n\n"
        "【当前查看榜单】\n" + context
    )
    if retrieval:
        system_content += "\n\n【跨榜检索】\n" + retrieval
    history = [
        {"role": item["role"], "content": str(item.get("content") or "")}
        for item in messages[-12:]
        if item.get("role") in ("user", "assistant") and str(item.get("content") or "").strip()
    ]
    url = config.base_url.rstrip("/") + "/chat/completions"
    try:
        response = requests.post(
            url,
            headers={
                "Authorization": "Bearer " + api_key,
                "Content-Type": "application/json",
            },
            json={
                "model": config.model,
                "messages": [{"role": "system", "content": system_content}] + history,
                "temperature": 0.7,
                "max_tokens": 500,
            },
            timeout=config.timeout,
        )
    except requests.RequestException as exc:
        raise LLMCallError("大模型服务请求失败：{}".format(type(exc).__name__), 502) from exc

    if response.status_code >= 400:
        detail = _upstream_error_message(response)
        code = response.status_code
        client_code = code if code in (401, 402, 403, 429) else 502
        raise LLMCallError(
            "大模型调用失败（HTTP {}）：{}".format(code, detail), client_code
        )

    try:
        payload = response.json()
        reply = str(payload["choices"][0]["message"]["content"]).strip()
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise LLMCallError("大模型响应格式异常", 502) from exc
    if not reply:
        raise LLMCallError("大模型返回内容为空", 502)

    MLN_LOG_INFO("榜单问答生成成功：%s:%s（model=%s）", platform, chart_name, config.model)
    return {
        "reply": reply,
        "model": config.model,
        "platform": platform,
        "chart_key": chart_key,
        "chart_name": chart_name,
        "total": len(records),
    }