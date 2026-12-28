# -*- coding: utf-8 -*-
"""
分析模块

在最新一批数据上做榜单统计、跨平台同曲对比、单曲名次趋势。
被 api/routes.py（/api/compare、/api/trend）调用；只读数据，不写文件。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

from typing import Any, Optional

from backend.models import SongRecord


# ==============================================================================
# 对外函数（占位）
# ==============================================================================
def summarize_chart(records: list[SongRecord]) -> dict[str, Any]:
    """返回单榜统计摘要（总条数、有分数条数、最高/平均分等）。

    调用者: api/routes.py :: get_rankings（可选）
    TODO: 实现待确认（各平台 score 语义不同，统计口径要说明）。
    """
    raise NotImplementedError


def cross_platform_compare(data_file: str, batch_id: Optional[str] = None) -> list[dict[str, Any]]:
    """跨平台同曲对比：同一首歌在各平台的最高名次/是否在榜。

    调用者: api/routes.py :: get_compare
    数据形态: 返回 [{title, artist, platforms: {qq: rank, netease: rank, ...}, best_rank}] 列表
    TODO: 实现待确认（同曲判定规则：歌名+歌手是否归一化）。
    """
    raise NotImplementedError


def song_trend(
    data_file: str,
    platform: str,
    chart_key: str,
    title: str,
) -> list[dict[str, Any]]:
    """返回某首歌在该榜的历史名次序列（按 fetched_at 升序）。

    调用者: api/routes.py :: get_trend
    数据形态: 返回 [{fetched_at, rank}] 列表
    TODO: 实现待确认（历史为空时返回 []）。
    """
    raise NotImplementedError