# -*- coding: utf-8 -*-
"""
抓取编排模块

按勾选榜单逐榜抓取、清洗、追加写入 CSV，并汇总成 CrawlResult；
单榜失败只记录到 errors，不影响其他榜。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

from backend.models import CrawlResult, SongRecord


# ==============================================================================
# 对外函数（占位）
# ==============================================================================
def new_batch_id() -> str:
    """生成一次抓取的批次号（建议时间戳形式 YYYYMMDDHHMMSS）。

    调用者: crawl_charts
    TODO: 实现待确认（格式、是否需要随机后缀防撞）。
    """
    raise NotImplementedError


def crawl_one(platform: str, chart_key: str, batch_id: str, fetched_at: str) -> list[SongRecord]:
    """抓取单个榜单并补齐 batch_id / fetched_at 字段。

    调用者: crawl_charts
    日志: INFO 开始与条数；异常打 ERROR 后向上抛
    TODO: 实现待确认。
    """
    raise NotImplementedError


def crawl_charts(selected: list[str], config) -> CrawlResult:
    """抓取前端勾选的全部榜单，清洗后写 CSV，返回汇总结果。

    调用者: api/routes.py :: post_crawl
    日志: INFO 开始/结束，ERROR 单榜失败（带 traceback）
    TODO: 实现待确认（失败是否继续、是否写部分成功的数据）。
    """
    raise NotImplementedError