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
) -> list[dict[str, Any]]:
    """返回某首歌在该榜的历史名次序列（按 fetched_at 升序）。

    调用者: api/routes.py :: get_trend
    说明: 调 storage.load_history 取历史行；空表返回 []；
          每项 {"fetched_at": str, "rank": int}，保持时间升序。
    副作用: 只读 CSV，不打日志。
    """
    df = load_history(data_file, platform, chart_key, title)
    if df.empty:
        return []

    result: list[dict[str, Any]] = []
    for row in df.itertuples(index=False):
        try:
            rank = int(float(row.rank))
        except (TypeError, ValueError):
            continue
        result.append({"fetched_at": str(row.fetched_at), "rank": rank})
    return result