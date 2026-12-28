# -*- coding: utf-8 -*-
"""
数据模型模块

定义榜单元信息、单条歌曲记录、一次抓取结果三个数据结构，
供适配器、服务层、接口层共用；字段与 data/rankings.csv 列一一对应。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

from dataclasses import dataclass
from typing import Any, Optional


# ==============================================================================
# 数据结构
# ==============================================================================
@dataclass
class ChartInfo:
    """单个可抓榜单的元信息。"""

    platform: str
    chart_key: str
    chart_name: str

    def key(self) -> str:
        """返回前端勾选用的唯一标识（形式 platform:chart_key）。

        TODO: 实现待确认。
        """
        raise NotImplementedError


@dataclass
class SongRecord:
    """榜单里的一首歌（一行 CSV）。"""

    platform: str
    chart_key: str
    chart_name: str
    rank: int
    title: str
    artist: str
    score: Optional[float] = None
    fetched_at: str = ""
    batch_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        """转成可写 CSV / 可 JSON 序列化的字典。

        TODO: 实现待确认。
        """
        raise NotImplementedError

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SongRecord":
        """从字典（CSV 行）还原记录对象。

        TODO: 实现待确认（缺字段与类型转换策略）。
        """
        raise NotImplementedError


@dataclass
class CrawlResult:
    """一次抓取请求的汇总结果。"""

    batch_id: str
    fetched_at: str
    total: int
    per_chart: dict[str, int]
    errors: dict[str, str]

    def to_dict(self) -> dict[str, Any]:
        """转成接口返回的 JSON 字典。

        TODO: 实现待确认。
        """
        raise NotImplementedError