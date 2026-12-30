# -*- coding: utf-8 -*-
"""
抓取编排模块

按勾选榜单多线程并发抓取、清洗，与库中最新快照比较后追加写入 SQLite，并汇总成 CrawlResult；
同一天内数据未变化则跳过写库，跨日补写当天快照；单榜失败只记录到 errors，不影响其他榜。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

from mlnlog import MLN_LOG_ERROR, MLN_LOG_EXCEPTION, MLN_LOG_INFO, MLN_LOG_WARN

from backend.models import CrawlResult, SongRecord
from backend.services import cleaner, registry, storage

# 并发抓取上限：QQ/网易云各 8，酷狗接口较敏感限 4，总线程数 16
PLATFORM_CONCURRENCY = {"qq": 8, "netease": 8, "kugou": 4}
MAX_WORKERS = 16
# 同一时间只允许一轮抓取（后台调度与手动更新共用，避免重复请求与写库冲突）
_CRAWL_LOCK = threading.Lock()


# ==============================================================================
# 对外函数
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
    说明: 不写数据库、不重试（重试在 base.fetch_json 内）。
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


def _latest_signatures(path: str) -> dict[str, tuple[list[tuple], str]]:
    """读取全库各榜单最新快照的 (签名列表, 抓取日期)，用于判断是否还需写库。

    说明: 数据与库中一致且当天已有快照时跳过写库，既防止 15 秒抓取导致 SQLite 膨胀，
          又保证跨日后即使榜单没变化也会补写一条当天快照，趋势图能显示今天。
    """
    df = storage.load_all_latest(path)
    signatures: dict[str, tuple[list[tuple], str]] = {}
    for row in df.to_dict(orient="records"):
        tag = "%s:%s" % (row.get("platform"), row.get("chart_key"))
        fetched_day = str(row.get("fetched_at") or "")[:10]
        score = row.get("score")
        if score is None or score != score:  # NaN 也视为无分数
            score_value = None
        else:
            score_value = float(score)
        signature = (
            str(row.get("chart_name") or ""),
            int(row.get("rank") or 0),
            str(row.get("title") or ""),
            str(row.get("artist") or ""),
            score_value,
        )
        entry = signatures.get(tag)
        if entry is None:
            signatures[tag] = ([signature], fetched_day)
        else:
            entry[0].append(signature)
    return signatures


def _cleaned_signatures(records: list[SongRecord]) -> list[tuple]:
    """把清洗后的榜单记录转成可与库中快照比较的签名列表（rank 已按升序）。"""
    return [
        (
            record.chart_name,
            int(record.rank),
            record.title,
            record.artist,
            None if record.score is None else float(record.score),
        )
        for record in records
    ]


def crawl_charts(selected: list[str], config) -> CrawlResult:
    """并发抓取前端勾选的全部榜单，清洗后写数据库，返回汇总结果。

    调用者: api/routes.py :: post_crawl、services/scheduler.py
    日志: INFO 开始/结束，EXCEPTION 单榜失败（带 traceback）；
          与库中最新快照一致且当天已写过快照的榜单跳过写库（防止 15 秒定时抓取导致 SQLite 膨胀）。
    说明: 单榜失败只记入 errors 并继续其它榜；成功且数据有变化（或跨日补写当天快照）的榜单一次性追加写数据库；
          全部失败或没有有效榜单时不写数据库，返回 total=0 的 CrawlResult。
    """
    batch_id = new_batch_id()
    fetched_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    pairs = registry.resolve_charts(selected)
    if not pairs:
        MLN_LOG_WARN("没有可抓取的榜单，本次更新结束（不写数据库）")
        return CrawlResult(
            batch_id=batch_id, fetched_at=fetched_at, total=0, per_chart={}, errors={}
        )

    MLN_LOG_INFO("开始更新：批次 %s，共 %d 个榜单", batch_id, len(pairs))
    registry.get_adapters()  # 预热适配器缓存，避免多线程首次初始化竞争
    semaphores = {
        platform: threading.Semaphore(PLATFORM_CONCURRENCY.get(platform, 4))
        for platform in {platform for platform, _ in pairs}
    }

    def fetch_pair(pair: tuple[str, str]) -> list[SongRecord]:
        platform, chart_key = pair
        with semaphores[platform]:  # 按平台限制并发，避免触发限流
            records = crawl_one(platform, chart_key, batch_id, fetched_at)
            return cleaner.clean(records)

    results: dict[str, list[SongRecord]] = {}
    errors: dict[str, str] = {}
    with _CRAWL_LOCK:
        with ThreadPoolExecutor(max_workers=min(MAX_WORKERS, len(pairs))) as pool:
            future_map = {
                pool.submit(fetch_pair, (platform, chart_key)): "%s:%s" % (platform, chart_key)
                for platform, chart_key in pairs
            }
            for future in as_completed(future_map):
                tag = future_map[future]
                try:
                    results[tag] = future.result()
                except Exception as exc:
                    errors[tag] = str(exc)
                    MLN_LOG_EXCEPTION("榜单 %s 抓取失败，已跳过：%s", tag, exc)

        existing = _latest_signatures(config.data_file)
        all_records: list[SongRecord] = []
        per_chart: dict[str, int] = {}
        skipped = 0
        today = fetched_at[:10]
        for platform, chart_key in pairs:
            tag = "%s:%s" % (platform, chart_key)
            cleaned = results.get(tag)
            if cleaned is None:
                continue
            per_chart[tag] = len(cleaned)
            existing_entry = existing.get(tag)
            existing_sig = existing_entry[0] if existing_entry else []
            existing_day = existing_entry[1] if existing_entry else ""
            unchanged = _cleaned_signatures(cleaned) == existing_sig
            if unchanged and existing_day == today:
                skipped += 1  # 数据未变化且今天已写过快照，不重复写库
                continue
            all_records.extend(cleaned)  # 数据变化或跨日补写当天快照

        if all_records:
            storage.append_records(all_records, config.data_file)
        elif skipped:
            MLN_LOG_WARN("本次没有数据变化且今日已快照，跳过写数据库（共 %d 榜）", skipped)
        else:
            MLN_LOG_WARN("本次没有抓到任何数据，不写数据库")

    total = sum(per_chart.values())
    MLN_LOG_INFO(
        "更新完成：批次 %s，成功 %d 榜 / 失败 %d 榜，共 %d 条，未变化跳过 %d 榜",
        batch_id,
        len(per_chart),
        len(errors),
        total,
        skipped,
    )
    return CrawlResult(
        batch_id=batch_id,
        fetched_at=fetched_at,
        total=total,
        per_chart=per_chart,
        errors=errors,
    )