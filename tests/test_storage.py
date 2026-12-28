# -*- coding: utf-8 -*-
"""
存储模块测试

覆盖 CSV 初始化、追加写、最新批次读取、最后更新时间读取。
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
@pytest.mark.skip(reason="骨架占位：待 storage 实现后补")
def test_append_and_load_latest(tmp_data_file, sample_records) -> None:
    """追加写入后能读到最新一批数据。"""
    raise NotImplementedError


@pytest.mark.skip(reason="骨架占位：待 storage 实现后补")
def test_get_last_updated_empty(tmp_data_file) -> None:
    """文件不存在时最后更新时间返回 None。"""
    raise NotImplementedError