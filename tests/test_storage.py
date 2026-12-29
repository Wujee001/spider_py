# -*- coding: utf-8 -*-
"""
存储模块测试

覆盖 SQLite 初始化、追加写、最新批次读取、最后更新时间读取。
被 pytest 执行。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

import sqlite3

import pytest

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
    """数据库不存在时最后更新时间返回 None。"""
    assert storage.get_last_updated(tmp_data_file) is None


def test_ensure_rejects_wrong_schema(tmp_path) -> None:
    """已有 rankings 表字段不对时 ensure_data_file 抛 ValueError，不覆盖原表。"""
    path = str(tmp_path / "bad.db")
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE rankings (id INTEGER PRIMARY KEY, platform TEXT)")
    conn.commit()
    conn.close()
    with pytest.raises(ValueError):
        storage.ensure_data_file(path)


def test_load_all_latest_keeps_each_chart_latest(tmp_data_file, sample_records) -> None:
    """全库读取接口应保留每个榜单各自最新的一批。"""
    from backend.models import SongRecord

    storage.append_records(sample_records, tmp_data_file)
    newer = [
        SongRecord(
            platform="qq",
            chart_key="hot",
            chart_name="热歌榜",
            rank=1,
            title="夜曲",
            artist="周杰伦",
            fetched_at="2026-12-29 10:00:00",
            batch_id="b2",
        ),
        SongRecord(
            platform="netease",
            chart_key="hot",
            chart_name="热歌榜",
            rank=1,
            title="晴天",
            artist="周杰伦",
            fetched_at="2026-12-28 10:00:00",
            batch_id="b1",
        ),
    ]
    storage.append_records(newer, tmp_data_file)
    df = storage.load_all_latest(tmp_data_file)
    assert len(df) == 2
    qq = df[df["platform"] == "qq"]
    assert list(qq["title"]) == ["夜曲"]