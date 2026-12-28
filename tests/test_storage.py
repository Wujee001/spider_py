# -*- coding: utf-8 -*-
"""
存储模块测试

覆盖 CSV 初始化、追加写、最新批次读取、最后更新时间读取。
被 pytest 执行。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

from backend.services import storage


# ==============================================================================
# 用例
# ==============================================================================
def test_append_and_load_latest(tmp_data_file, sample_records) -> None:
    """追加写入后能读到最新一批数据。"""
    assert storage.append_records(sample_records, tmp_data_file) == 2
    df = storage.load_latest(tmp_data_file, platform="qq", chart_key="hot")
    assert list(df["title"]) == ["晴天", "夜曲"]
    assert list(df["rank"]) == [1, 2]
    assert storage.get_last_updated(tmp_data_file) == "2026-12-28 10:00:00"


def test_get_last_updated_empty(tmp_data_file) -> None:
    """文件不存在时最后更新时间返回 None。"""
    assert storage.get_last_updated(tmp_data_file) is None