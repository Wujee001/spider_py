# -*- coding: utf-8 -*-
"""
接口层测试

覆盖 /api/status 与 /api/charts 的最小 Flask 测试客户端用例。
被 pytest 执行；当前为骨架占位。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

import pytest


# ==============================================================================
# 用例（占位）
# ==============================================================================
@pytest.mark.skip(reason="骨架占位：待 create_app 与路由实现后补")
def test_status_returns_json() -> None:
    """/api/status 返回 JSON，含 last_updated 字段。"""
    raise NotImplementedError


@pytest.mark.skip(reason="骨架占位：待 create_app 与路由实现后补")
def test_charts_lists_platforms() -> None:
    """/api/charts 返回三家平台的榜单列表。"""
    raise NotImplementedError