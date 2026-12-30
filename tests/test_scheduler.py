# -*- coding: utf-8 -*-
"""
后台调度器测试

覆盖勾选榜单读写与状态快照字段；不启动真实抓取线程。
被 pytest 执行。

作者：
    @Wujee001

创建日期：2026-12-30
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

from backend.services.scheduler import CrawlScheduler


def test_selection_and_snapshot_fields() -> None:
    """勾选列表应能读写，snapshot 返回 busy 等状态字段。"""
    scheduler = CrawlScheduler()
    assert scheduler.snapshot()["busy"] is False

    keys = ["qq:hot", "netease:3779629"]
    scheduler.set_selection(keys)
    assert scheduler.get_selection() == keys
    snap = scheduler.snapshot()
    assert snap["selected_count"] == 2
    assert snap["interval"] == 15.0
    assert snap["running"] is False