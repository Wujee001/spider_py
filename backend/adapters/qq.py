# -*- coding: utf-8 -*-
"""
QQ音乐榜单适配器

调用 QQ音乐榜单公开接口，把返回数据映射成 SongRecord。
被 services/registry.py 注册、services/crawler.py 调用；接口方式与榜单清单待实测确认。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

from backend.adapters.base import RankAdapter
from backend.models import ChartInfo, SongRecord


class QQAdapter(RankAdapter):
    """QQ音乐适配器。"""

    platform = "qq"

    def list_charts(self) -> list[ChartInfo]:
        """返回 QQ音乐全部可抓榜单。

        TODO: 榜单清单与 chart_key 待实测接口后确认；占位不写数据。
        """
        raise NotImplementedError

    def fetch_chart(self, chart_key: str) -> list[SongRecord]:
        """抓取 QQ音乐指定榜单（飙升榜 / 热歌榜 / 新歌榜 ...）。

        TODO: 请求地址、参数、返回字段映射待实测后确认。
        """
        raise NotImplementedError