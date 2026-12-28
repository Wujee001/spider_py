# -*- coding: utf-8 -*-
"""
网易云音乐榜单适配器

调用网易云音乐榜单公开接口，把返回数据映射成 SongRecord。
被 services/registry.py 注册、services/crawler.py 调用；weapi/eapi 加密参数方案待确认。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

from backend.adapters.base import RankAdapter
from backend.models import ChartInfo, SongRecord


class NeteaseAdapter(RankAdapter):
    """网易云音乐适配器。"""

    platform = "netease"

    def list_charts(self) -> list[ChartInfo]:
        """返回网易云音乐全部可抓榜单（飙升榜 / 新歌榜 / 原创榜 / 热歌榜 ...）。

        TODO: 榜单清单与 chart_key 待实测接口后确认。
        """
        raise NotImplementedError

    def fetch_chart(self, chart_key: str) -> list[SongRecord]:
        """抓取网易云音乐指定榜单。

        TODO: 是否需要加密参数（weapi/eapi）或 Selenium 方案待确认。
        """
        raise NotImplementedError