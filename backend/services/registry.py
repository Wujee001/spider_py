# -*- coding: utf-8 -*-
"""
适配器注册表模块

管理平台 → 适配器实例的映射，汇总全部可选榜单，解析前端提交的勾选 key（platform:chart_key）。
被 api/routes.py（/api/charts、/api/selection）与 services/crawler.py 调用。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

from typing import Optional

from mlnlog import MLN_LOG_INFO, MLN_LOG_WARN

from backend.adapters.kugou import KugouAdapter
from backend.adapters.netease import NeteaseAdapter
from backend.adapters.qq import QQAdapter
from backend.config import load_config
from backend.models import ChartInfo

# 适配器实例缓存：首次调用 get_adapters() 时创建
_ADAPTERS: Optional[dict] = None


# ==============================================================================
# 对外函数
# ==============================================================================
def get_adapters() -> dict:
    """返回 {platform: adapter实例} 字典（qq / netease / kugou），模块内缓存复用。

    调用者: list_all_charts, resolve_charts, services/crawler.py
    说明: 首次调用时读 config/config.yaml 的 request 段构建 RequestConfig，
          实例化三个适配器并缓存；之后返回副本（dict 浅拷贝），
          防止调用方误改缓存。只缓存适配器对象，不缓存榜单数据。
    副作用: 首次调用读一次配置；运行中改 config.yaml 需重启生效。
    """
    global _ADAPTERS
    if _ADAPTERS is None:
        req = load_config().request
        _ADAPTERS = {
            "qq": QQAdapter(req),
            "netease": NeteaseAdapter(req),
            "kugou": KugouAdapter(req),
        }
    return dict(_ADAPTERS)


def list_all_charts() -> list[ChartInfo]:
    """汇总全部平台的可抓榜单列表（供 GET /api/charts）。

    调用者: api/routes.py :: get_charts
    顺序: 平台按 get_adapters() 顺序（qq → netease → kugou），榜内保持平台原序。
    日志: 单平台 list_charts 抛异常打 WARN 并跳过；完成打 INFO 汇总数量。
    """
    charts: list[ChartInfo] = []
    counts: dict[str, int] = {}
    for platform, adapter in get_adapters().items():
        try:
            platform_charts = adapter.list_charts()
        except Exception as exc:
            MLN_LOG_WARN("平台 %s 榜单列表获取失败，已跳过：%s", platform, exc)
            continue
        charts.extend(platform_charts)
        counts[platform] = len(platform_charts)
    MLN_LOG_INFO(
        "榜单汇总完成：共 %d 个（%s）",
        len(charts),
        " / ".join("%s=%d" % (p, n) for p, n in counts.items()),
    )
    return charts


def resolve_charts(selected: Optional[list[str]]) -> list[tuple[str, str]]:
    """把前端勾选的 key 列表解析成 (platform, chart_key) 列表；非法 key 忽略并 WARN。

    调用者: api/routes.py :: post_crawl / post_selection, services/crawler.py :: crawl_charts
    说明: selected 为 None 或空 → WARN 并返回 []（不自动全抓，由调用方提示用户勾选）；
          key 不在合法清单或非字符串 → WARN 并跳过；重复 key 只保留第一次出现（保序）。
    日志: 非法/重复/空选/数量汇总。
    """
    valid: dict[str, tuple[str, str]] = {
        chart.key(): (chart.platform, chart.chart_key) for chart in list_all_charts()
    }

    if not selected:
        MLN_LOG_WARN("未选择任何榜单，resolve_charts 返回空列表")
        return []

    result: list[tuple[str, str]] = []
    seen: set[str] = set()
    for key in selected:
        if not isinstance(key, str) or key not in valid:
            MLN_LOG_WARN("忽略非法榜单 key：%s", key)
            continue
        if key in seen:
            continue
        seen.add(key)
        result.append(valid[key])

    MLN_LOG_INFO("榜单解析完成：有效 %d / 提交 %d", len(result), len(selected))
    return result