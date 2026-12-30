# -*- coding: utf-8 -*-
"""
后台静默更新调度模块

由 run.py 启动守护线程，按固定间隔（默认 15 秒）抓取用户当前勾选的榜单；
每轮抓完后再等待间隔，避免上一轮未结束时任务重叠。抓取结果写入 SQLite，
前端点击「更新数据」时直接从后端读取最新数据，AI 问答也直接读最新库数据。

作者：
    @Wujee001

创建日期：2026-12-30
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

import threading
import time
from datetime import datetime
from typing import Optional

from mlnlog import MLN_LOG_EXCEPTION, MLN_LOG_INFO

from backend.services import crawler

# 默认勾选的 9 个热门榜（与前端 hotCharts.js 保持一致，前端加载后会同步覆盖）
DEFAULT_INTERVAL = 15.0
DEFAULT_SELECTED_KEYS = [
    "qq:hot", "qq:new", "qq:rising",
    "netease:3778678", "netease:3779629", "netease:19723756",
    "kugou:8888", "kugou:74534", "kugou:6666",
]


class CrawlScheduler:
    """后台定时抓取调度器（单例使用，线程安全读写勾选榜单）。"""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._selected: list[str] = list(DEFAULT_SELECTED_KEYS)
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._wake_event = threading.Event()
        self._config = None
        self._interval = DEFAULT_INTERVAL
        self._last_checked: Optional[str] = None
        self._last_duration: Optional[float] = None
        self._last_error = ""
        self._last_result: dict = {}
        self._busy = False

    def start(self, config) -> None:
        """启动后台守护线程；已在运行则不重复启动。"""
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._config = config
            self._interval = max(1.0, float(getattr(config, "schedule_interval", DEFAULT_INTERVAL)))
            self._stop_event.clear()
            self._thread = threading.Thread(target=self._loop, name="mln-scheduler", daemon=True)
            self._thread.start()
        MLN_LOG_INFO("后台静默更新已启动：每 %.0f 秒抓取当前勾选榜单", self._interval)

    def stop(self) -> None:
        """停止后台线程并等待其退出（最多 2 秒）。"""
        self._stop_event.set()
        self._wake_event.set()
        thread = self._thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=2)

    def set_selection(self, keys: list[str], wake: bool = True) -> None:
        """更新用户勾选的榜单 key 列表；勾选有变化时唤醒线程立即按新勾选抓取一轮。"""
        with self._lock:
            changed = list(keys) != self._selected
            self._selected = list(keys)
        if wake and changed:
            self._wake_event.set()

    def get_selection(self) -> list[str]:
        """返回当前勾选的榜单 key 列表副本。"""
        with self._lock:
            return list(self._selected)

    def is_running(self) -> bool:
        """后台线程是否正在运行。"""
        return self._thread is not None and self._thread.is_alive()

    def snapshot(self) -> dict:
        """返回后台更新状态快照，供 GET /api/status 展示。"""
        return {
            "running": self.is_running(),
            "busy": self._busy,
            "interval": self._interval,
            "selected_count": len(self.get_selection()),
            "last_checked": self._last_checked,
            "last_duration": None if self._last_duration is None else round(self._last_duration, 2),
            "last_error": self._last_error,
            "last_result": dict(self._last_result),
        }

    def _loop(self) -> None:
        """循环：抓取一轮 → 等间隔（或用户改勾选时立刻醒来）；每轮结束后重新读取勾选。"""
        while not self._stop_event.is_set():
            keys = self.get_selection()
            if keys:
                self._busy = True
                started = time.perf_counter()
                try:
                    result = crawler.crawl_charts(keys, self._config)
                    self._last_error = ""
                    if result.errors:
                        self._last_error = "部分榜单失败：%d 个" % len(result.errors)
                    self._last_result = {
                        "batch_id": result.batch_id,
                        "total": result.total,
                        "ok_charts": len(result.per_chart),
                        "failed_charts": len(result.errors),
                    }
                    MLN_LOG_INFO(
                        "后台更新完成：成功 %d 榜 / 失败 %d 榜，共 %d 条，耗时 %.2fs",
                        len(result.per_chart),
                        len(result.errors),
                        result.total,
                        time.perf_counter() - started,
                    )
                except Exception as exc:
                    self._last_error = str(exc)
                    MLN_LOG_EXCEPTION("后台更新异常：%s", exc)
                finally:
                    self._busy = False
                    self._last_duration = time.perf_counter() - started
                    self._last_checked = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self._wake_event.wait(self._interval)  # 上一轮结束再等 15 秒
            self._wake_event.clear()


# 全局调度器实例（run.py 启动，routes.py 读取/更新勾选）
crawl_scheduler = CrawlScheduler()