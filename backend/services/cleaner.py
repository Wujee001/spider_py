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

from backend.models import SongRecord


# ==============================================================================
# 对外函数（占位）
# ==============================================================================
def normalize_text(text: str) -> str:
    """统一空白字符、去掉首尾空格。

    调用者: clean
    TODO: 实现待确认（是否处理全角/半角）。
    """
    raise NotImplementedError


def clean(records: list[SongRecord]) -> list[SongRecord]:
    """去空、去重（同榜同排名或同歌名+歌手）、按 rank 升序重排。

    调用者: services/crawler.py :: crawl_charts
    日志: INFO 丢弃条数
    TODO: 实现待确认（去重键怎么定）。
    """
    raise NotImplementedError