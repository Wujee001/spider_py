# -*- coding: utf-8 -*-
"""
清洗模块测试

覆盖 normalize_text 与 clean 的最小用例。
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
@pytest.mark.skip(reason="骨架占位：待 clean 实现后补")
def test_clean_drops_duplicates() -> None:
    """重复记录应被去重。"""
    raise NotImplementedError


@pytest.mark.skip(reason="骨架占位：待 clean 实现后补")
def test_normalize_text_strips_whitespace() -> None:
    """首尾空格与换行应被清理。"""
    raise NotImplementedError