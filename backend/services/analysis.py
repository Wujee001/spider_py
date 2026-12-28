# -*- coding: utf-8 -*-
"""
分析模块

在最新一批数据上做榜单统计、跨平台同曲对比、单曲名次趋势。
被 api/routes.py（/api/rankings、/api/compare、/api/trend）调用；只读数据，不写文件。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

from datetime import date, timedelta
from pathlib import Path
from typing import Any, Optional

import pandas as pd

from backend.models import SongRecord
from backend.services.cleaner import normalize_text
from backend.services.storage import load_history


# ==============================================================================
# 对外函数
# ==============================================================================
def summarize_chart(records: list[SongRecord]) -> dict[str, Any]:
    """返回单榜统计摘要（总条数、有分数条数、最高/平均分等）。

    调用者: api/routes.py :: get_rankings
    说明: 分数统计只覆盖 score 非 None 的条目（各平台 score 语义不同，不跨平台比较）；
          无分数时 max_score / avg_score 为 None；空列表 top 为 None。
    副作用: 无（纯函数，不打日志）。
    """
    scores = [r.score for r in records if r.score is not None]
    top_record = min(records, key=lambda r: r.rank) if records else None

    return {
        "total": len(records),
        "with_score": len(scores),
        "max_score": max(scores) if scores else None,
        "avg_score": round(sum(scores) / len(scores), 2) if scores else None,
        "top": (
            {
                "rank": top_record.rank,
                "title": top_record.title,
                "artist": top_record.artist,
            }
            if top_record is not None
            else None
        ),
    }


def cross_platform_compare(data_file: str, batch_id: Optional[str] = None) -> list[dict[str, Any]]:
    """跨平台同曲对比：同一首歌在各平台的最高名次/是否在榜。

    调用者: api/routes.py :: get_compare
    说明: batch_id 给了只取该批；没给则每个 (platform, chart_key) 各取其最新 fetched_at 那批。
          同曲 key = (lower(title), lower(artist))（已有 normalize_text 清理）。
          platforms = {平台: 该平台各榜中的最小 rank}；best_rank = 各平台最小值。
          返回 [{title, artist, platforms, best_rank}]，按 best_rank 升序（稳定）。
    副作用: 只读 CSV，不打日志。
    """
    file_path = Path(data_file)
    if not file_path.exists() or file_path.stat().st_size == 0:
        return []

    try:
        df = pd.read_csv(file_path, encoding="utf-8", keep_default_na=False)
    except pd.errors.EmptyDataError:
        return []
    if df.empty:
        return []

    if batch_id is not None:
        df = df[df["batch_id"].astype(str) == str(batch_id)]
    else:
        latest = df.groupby(["platform", "chart_key"])["fetched_at"].transform("max")
        df = df[df["fetched_at"] == latest]
    if df.empty:
        return []

    songs: dict[tuple[str, str], dict[str, Any]] = {}
    for row in df.itertuples(index=False):
        title = normalize_text(str(row.title))
        artist = normalize_text(str(row.artist))
        if not title:
            continue
        key = (title.lower(), artist.lower())
        entry = songs.get(key)
        if entry is None:
            entry = {"title": title, "artist": artist, "platforms": {}}
            songs[key] = entry
        try:
            rank = int(float(row.rank))
        except (TypeError, ValueError):
            continue
        platform = str(row.platform)
        old_rank = entry["platforms"].get(platform)
        if old_rank is None or rank < old_rank:
            entry["platforms"][platform] = rank

    result: list[dict[str, Any]] = []
    for entry in songs.values():
        if not entry["platforms"]:
            continue
        entry["best_rank"] = min(entry["platforms"].values())
        result.append(entry)

    result.sort(key=lambda item: item["best_rank"])
    return result


def song_trend(
    data_file: str,
    platform: str,
    chart_key: str,
    title: str,
    days: int = 7,
    remote_ranks: Optional[dict[str, int]] = None,
    artist: Optional[str] = None,
) -> list[dict[str, Any]]:
    """返回某首歌在该榜最近 days 天（含今天）的按日名次序列。

    调用者: api/routes.py :: get_trend
    说明: 每个自然日优先取当天最后一次本地抓取快照；本地缺失时用 remote_ranks 的平台历史名次补位；
          仍缺失的日期 rank 为 None；artist 非空时本地记录同时按歌手匹配，避免同名歌曲串数据；
          每项 {date, fetched_at, rank, source}，按日期升序；source 取值：
          local（本地快照）/ history（平台历史回填）/ None（缺失）。本地与平台历史都没有数据时返回 []。
    副作用: 只读 CSV 与内存参数，不打日志。
    """
    df = load_history(data_file, platform, chart_key, title)
    if artist and not df.empty:
        target_artist = normalize_text(artist).lower()
        df = df[
            df["artist"].map(
                lambda value: normalize_text(str(value)).lower() == target_artist
            )
        ]

    days = max(1, int(days))
    today = date.today()
    start = today - timedelta(days=days - 1)
    start_str = start.isoformat()
    today_str = today.isoformat()

    daily: dict[str, tuple[str, int]] = {}
    if not df.empty:
        for row in df.itertuples(index=False):
            fetched_at = str(row.fetched_at)
            day = fetched_at[:10]
            if day < start_str or day > today_str:
                continue
            try:
                rank = int(float(row.rank))
            except (TypeError, ValueError):
                continue
            old = daily.get(day)
            if old is None or fetched_at >= old[0]:
                daily[day] = (fetched_at, rank)

    remote = remote_ranks or {}
    result: list[dict[str, Any]] = []
    has_any = False
    for offset in range(days):
        day = (start + timedelta(days=offset)).isoformat()
        item = daily.get(day)
        if item is not None:
            result.append(
                {
                    "date": day,
                    "fetched_at": item[0],
                    "rank": item[1],
                    "source": "local",
                }
            )
            has_any = True
        elif day in remote and remote[day] is not None:
            result.append(
                {
                    "date": day,
                    "fetched_at": None,
                    "rank": int(remote[day]),
                    "source": "history",
                }
            )
            has_any = True
        else:
            result.append(
                {
                    "date": day,
                    "fetched_at": None,
                    "rank": None,
                    "source": None,
                }
            )
    return result if has_any else []