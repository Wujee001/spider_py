# -*- coding: utf-8 -*-
"""
清洗模块

对抓取回来的 SongRecord 去空、去重、统一空白字符、按 rank 重排。
被 services/crawler.py 调用；纯函数，不读写文件。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

import re
from dataclasses import replace

from mlnlog import MLN_LOG_INFO

from backend.models import SongRecord

# 匹配任意连续空白（含 Tab、换行、全角空格 \u3000、不换行空格 \xa0）
_WHITESPACE_RE = re.compile(r"\s+")


# ==============================================================================
# 对外函数（占位）
# ==============================================================================
def normalize_text(text: str) -> str:
    """统一空白字符、去掉首尾空格。

    调用者: clean
    说明: 连续空白（含全角空格、不换行空格、Tab、换行）压成一个半角空格，
          再去首尾空格；不做全角/半角转换、不改大小写。
    副作用: 无。
    """
    if not isinstance(text, str):
        text = "" if text is None else str(text)
    return _WHITESPACE_RE.sub(" ", text).strip()


def clean(records: list[SongRecord]) -> list[SongRecord]:
    """去空、去重（同榜同排名或同歌名+歌手）、按 rank 升序重排。

    调用者: services/crawler.py :: crawl_charts
    步骤: 1) normalize_text 规范化 title/artist/chart_name（不改入参）；
          2) title 为空丢弃，artist 为空填 "未知歌手"；
          3) 同榜按 (platform, chart_key, lower(title), lower(artist)) 去重，保留先出现者；
          4) 按 rank 升序稳定排序后连续重编号 1..n；
          5) INFO 丢弃条数。
    """
    total = len(records)
    normalized: list[SongRecord] = []
    empty_title = 0
    for record in records:
        title = normalize_text(record.title)
        if not title:
            empty_title += 1
            continue
        artist = normalize_text(record.artist) or "未知歌手"
        normalized.append(
            replace(
                record,
                title=title,
                artist=artist,
                chart_name=normalize_text(record.chart_name),
            )
        )

    seen: set[tuple[str, str, str, str]] = set()
    deduped: list[SongRecord] = []
    duplicated = 0
    for record in sorted(normalized, key=lambda rec: rec.rank):
        key = (
            record.platform,
            record.chart_key,
            record.title.lower(),
            record.artist.lower(),
        )
        if key in seen:
            duplicated += 1
            continue
        seen.add(key)
        deduped.append(record)

    result = [replace(record, rank=index) for index, record in enumerate(deduped, start=1)]
    MLN_LOG_INFO(
        "清洗完成：原始 %d 条 → 有效 %d 条（空标题 %d / 重复 %d）",
        total,
        len(result),
        empty_title,
        duplicated,
    )
    return result