# -*- coding: utf-8 -*-
"""
适配器基类模块

定义 RankAdapter 抽象基类与带重试的 JSON 请求封装 fetch_json，
所有平台适配器继承它；统一处理 UA、超时、重试、延时与日志。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

import time
from typing import Any, Optional

import requests
from mlnlog import MLN_LOG_ERROR, MLN_LOG_WARN

from backend.models import ChartInfo, SongRecord


# ==============================================================================
# 异常与常量
# ==============================================================================
class AdapterError(Exception):
    """适配器异常：网络失败、HTTP 非 200、返回非 JSON、解析失败。"""


DEFAULT_TIMEOUT = 10.0
DEFAULT_RETRIES = 3
DEFAULT_DELAY = 0.5


# ==============================================================================
# 请求封装
# ==============================================================================
def default_headers(user_agent: str) -> dict[str, str]:
    """构造通用请求头（模拟浏览器），平台特有头由各适配器自行补充。

    调用者: adapters/qq.py / netease.py / kugou.py（调 fetch_json 前）
    边界: user_agent 传空字符串时原样放入，不兜底、不报错。

    参数:
        user_agent: 来自配置 request.user_agent 的 UA 字符串。

    返回:
        dict: 含 User-Agent / Accept / Accept-Language 三个键的新字典。
    """
    return {
        "User-Agent": user_agent,
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "zh-CN,zh;q=0.9",
    }


def fetch_json(
    url: str,
    params: Optional[dict[str, Any]] = None,
    headers: Optional[dict[str, str]] = None,
    retries: int = DEFAULT_RETRIES,
    delay: float = DEFAULT_DELAY,
    timeout: float = DEFAULT_TIMEOUT,
) -> dict[str, Any]:
    """带重试与延时的 JSON GET，成功返回解析后的 JSON，失败抛 AdapterError。

    调用者: adapters/qq.py / netease.py / kugou.py
    规则: retries 为总尝试次数（<1 按 1 处理）；每次失败打 WARN 并等待 delay*已失败次数 秒；
          状态码非 200、网络异常、响应非 JSON 均算失败；全部失败打 ERROR 后抛 AdapterError（带 url）。

    参数:
        url: 请求地址。
        params: query 参数，None 表示不带。
        headers: 请求头，None 表示用 requests 默认头。
        retries: 总尝试次数。
        delay: 失败后等待基数（秒），0 表示不等待。
        timeout: 单次请求超时（秒）。

    返回:
        dict: 解析后的 JSON 对象。

    抛出:
        AdapterError: 所有尝试均失败时，消息含 url 与最后一次失败原因。
    """
    attempts = max(1, int(retries))
    last_error = ""

    for attempt in range(1, attempts + 1):
        try:
            resp = requests.get(url, params=params, headers=headers, timeout=timeout)
            if resp.status_code != 200:
                raise AdapterError("HTTP %s" % resp.status_code)
            try:
                return resp.json()
            except ValueError as exc:
                raise AdapterError("响应不是合法 JSON：%s" % exc) from exc
        except AdapterError as exc:
            last_error = str(exc)
        except requests.RequestException as exc:
            last_error = "%s: %s" % (type(exc).__name__, exc)

        MLN_LOG_WARN(
            "请求失败（第 %d/%d 次）%s → %s", attempt, attempts, url, last_error
        )
        if attempt < attempts and delay > 0:
            time.sleep(delay * attempt)

    MLN_LOG_ERROR("请求最终失败（共 %d 次）%s → %s", attempts, url, last_error)
    raise AdapterError("请求失败（共 %d 次）%s：%s" % (attempts, url, last_error))


# ==============================================================================
# 适配器基类
# ==============================================================================
class RankAdapter:
    """平台榜单适配器基类：子类实现 platform / list_charts / fetch_chart。"""

    platform: str = ""

    def list_charts(self) -> list[ChartInfo]:
        """返回该平台全部可抓榜单；基类不实现，子类必须覆盖。

        调用者: services/registry.py :: list_all_charts
        约定: 每项 platform 等于 self.platform；chart_key 仅小写字母/数字/下划线；
              每次返回新列表。

        抛出:
            NotImplementedError: 子类未覆盖本方法时。
        """
        raise NotImplementedError("%s 未实现 list_charts()" % type(self).__name__)

    def fetch_chart(self, chart_key: str) -> list[SongRecord]:
        """抓取指定榜单，返回 SongRecord 列表；基类不实现，子类必须覆盖。

        调用者: services/crawler.py :: crawl_one
        约定: 不填 fetched_at / batch_id（由 crawler 统一补）；未知 chart_key 抛 AdapterError；
              空榜单返回 []。

        抛出:
            NotImplementedError: 子类未覆盖本方法时。
            AdapterError: 抓取失败或 chart_key 非法时（由子类抛出）。
        """
        raise NotImplementedError("%s 未实现 fetch_chart()" % type(self).__name__)

    def fetch_song_history(
        self,
        chart_key: str,
        title: str,
        days: int = 7,
        skip_dates: Optional[set[str]] = None,
        artist: Optional[str] = None,
    ) -> dict[str, int]:
        """按需抓取某首歌近 days 天的平台历史名次（{YYYY-MM-DD: rank}）。

        调用者: api/routes.py :: get_trend
        约定: 平台没有历史榜单接口时返回 {}（如网易云）；不写 CSV；
              已有本地快照的日期可由调用方传入 skip_dates 跳过；
              artist 非空时需同时匹配歌名与歌手，避免同名不同歌手串数据。
        """
        return {}