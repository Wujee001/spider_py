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

from datetime import datetime

from mlnlog import MLN_LOG_ERROR, MLN_LOG_EXCEPTION, MLN_LOG_INFO, MLN_LOG_WARN

from backend.models import CrawlResult, SongRecord
from backend.services import cleaner, registry, storage


# ==============================================================================
# 对外函数（占位）
# ==============================================================================
def new_batch_id() -> str:
    """生成一次抓取的批次号（本地时间 YYYYMMDDHHMMSS，纯数字 14 位）。

    调用者: crawl_charts
    说明: 一次更新只生成一个，同一批次所有记录共用；纯数字便于按字符串排序。
    副作用: 无（不联网、不打日志）。
    """
    return datetime.now().strftime("%Y%m%d%H%M%S")


def crawl_one(platform: str, chart_key: str, batch_id: str, fetched_at: str) -> list[SongRecord]:
    """抓取单个榜单并补齐 batch_id / fetched_at 字段。

    调用者: crawl_charts
    日志: INFO 开始与条数；异常打 ERROR 后向上抛。
    说明: 不写 CSV、不重试（重试在 base.fetch_json 内）。
    """
    adapters = registry.get_adapters()
    adapter = adapters.get(platform)
    if adapter is None:
        MLN_LOG_ERROR("未知平台：%s，无法抓取 %s", platform, chart_key)
        raise ValueError("未知平台：%s" % platform)

    tag = "%s:%s" % (platform, chart_key)
    MLN_LOG_INFO("开始抓取 %s", tag)
    try:
        records = adapter.fetch_chart(chart_key)
    except Exception as exc:
        MLN_LOG_ERROR("%s 抓取失败：%s", tag, exc)
        raise

    for record in records:
        record.batch_id = batch_id
        record.fetched_at = fetched_at
    MLN_LOG_INFO("%s 完成，共 %d 条", tag, len(records))
    return records


def crawl_charts(selected: list[str], config) -> CrawlResult:
    """抓取前端勾选的全部榜单，清洗后写 CSV，返回汇总结果。

    调用者: api/routes.py :: post_crawl
    日志: INFO 开始/结束，EXCEPTION 单榜失败（带 traceback）；无数据时 WARN 不写 CSV。
    说明: 单榜失败只记入 errors 并继续其它榜；成功的数据照常追加写 CSV；
          全部失败或没有有效榜单时不写 CSV，返回 total=0 的 CrawlResult。
    """
    batch_id = new_batch_id()
    fetched_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    pairs = registry.resolve_charts(selected)
    if not pairs:
        MLN_LOG_WARN("没有可抓取的榜单，本次更新结束（不写 CSV）")
        return CrawlResult(
            batch_id=batch_id, fetched_at=fetched_at, total=0, per_chart={}, errors={}
        )

    MLN_LOG_INFO("开始更新：批次 %s，共 %d 个榜单", batch_id, len(pairs))

    all_records: list[SongRecord] = []
    per_chart: dict[str, int] = {}
    errors: dict[str, str] = {}
    for platform, chart_key in pairs:
        tag = "%s:%s" % (platform, chart_key)
        try:
            records = crawl_one(platform, chart_key, batch_id, fetched_at)
            cleaned = cleaner.clean(records)
            per_chart[tag] = len(cleaned)
            all_records.extend(cleaned)
        except Exception as exc:
            errors[tag] = str(exc)
            MLN_LOG_EXCEPTION("榜单 %s 抓取失败，已跳过：%s", tag, exc)

    if all_records:
        written = storage.append_records(all_records, config.data_file)
        MLN_LOG_INFO("写入 CSV %d 条 → %s", written, config.data_file)
    else:
        MLN_LOG_WARN("本次没有抓到任何数据，不写 CSV")

    total = sum(per_chart.values())
    MLN_LOG_INFO(
        "更新完成：批次 %s，成功 %d 榜 / 失败 %d 榜，共 %d 条",
        batch_id,
        len(per_chart),
        len(errors),
        total,
    )
    return CrawlResult(
        batch_id=batch_id,
        fetched_at=fetched_at,
        total=total,
        per_chart=per_chart,
        errors=errors,
    )