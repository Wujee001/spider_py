# -*- coding: utf-8 -*-
"""
数据模型模块

定义榜单元信息、单条歌曲记录、一次抓取结果三个数据结构，
供适配器、服务层、接口层共用；字段与 data/rankings.db 的 rankings 表字段一一对应。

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
        """返回前端勾选用的唯一标识，形式为 "platform:chart_key"。

        调用者: routes.get_charts, services/registry.py :: resolve_charts
        约定: chart_key 只含小写字母/数字/下划线，不含冒号。

        返回:
            str: 例如 "qq:hot"。
        """
        return "{}:{}".format(self.platform, self.chart_key)


@dataclass
class SongRecord:
    """榜单里的一首歌（rankings 表的一行）。"""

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
        """转成可写库 / 可 JSON 序列化的字典（9 个键，顺序固定）。

        调用者: services/storage.py :: append_records, tests
        边界: score 为 None 时保留 None（数据库存 NULL，JSON 为 null）。

        返回:
            dict: platform, chart_key, chart_name, rank, title, artist, score, fetched_at, batch_id。
        """
        return {
            "platform": self.platform,
            "chart_key": self.chart_key,
            "chart_name": self.chart_name,
            "rank": self.rank,
            "title": self.title,
            "artist": self.artist,
            "score": self.score,
            "fetched_at": self.fetched_at,
            "batch_id": self.batch_id,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SongRecord":
        """从字典（数据行）还原记录对象，并把 rank / score 转回数值。

        调用者: tests 及需要按字典还原记录的场景
        边界: score 为 ""/None/"None" → None；可空字段缺失用默认值。

        参数:
            data: 键名同 rankings 表字段的字典，多余键忽略。

        返回:
            SongRecord: 还原后的记录。

        抛出:
            ValueError: data 不是 dict、缺必需字段（platform/chart_key/rank/title）、
                        rank 或 score 无法转换为数值时，消息带出字段名与原值。
        """
        if not isinstance(data, dict):
            raise ValueError("from_dict 需要 dict，实际为 %s" % type(data).__name__)

        required = ("platform", "chart_key", "rank", "title")
        missing = [name for name in required if name not in data or data[name] is None]
        if missing:
            raise ValueError("缺少必需字段：%s" % ", ".join(missing))

        try:
            rank = int(data["rank"])
        except (TypeError, ValueError) as exc:
            raise ValueError("rank 无法转为整数：%r" % (data["rank"],)) from exc

        raw_score = data.get("score")
        if raw_score is None or raw_score == "" or raw_score == "None":
            score: Optional[float] = None
        else:
            try:
                score = float(raw_score)
            except (TypeError, ValueError) as exc:
                raise ValueError("score 无法转为数值：%r" % (raw_score,)) from exc

        def _text(key: str) -> str:
            value = data.get(key)
            return "" if value is None else str(value)

        return cls(
            platform=_text("platform"),
            chart_key=_text("chart_key"),
            chart_name=_text("chart_name"),
            rank=rank,
            title=_text("title"),
            artist=_text("artist"),
            score=score,
            fetched_at=_text("fetched_at"),
            batch_id=_text("batch_id"),
        )


@dataclass
class CrawlResult:
    """一次抓取请求的汇总结果。"""

    batch_id: str
    fetched_at: str
    total: int
    per_chart: dict[str, int]
    errors: dict[str, str]

    def to_dict(self) -> dict[str, Any]:
        """转成接口返回的 JSON 字典（5 个键，per_chart / errors 为副本）。

        调用者: api/routes.py :: post_crawl

        返回:
            dict: batch_id, fetched_at, total, per_chart, errors。
        """
        return {
            "batch_id": self.batch_id,
            "fetched_at": self.fetched_at,
            "total": self.total,
            "per_chart": dict(self.per_chart),
            "errors": dict(self.errors),
        }