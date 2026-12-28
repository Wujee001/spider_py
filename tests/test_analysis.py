# -*- coding: utf-8 -*-
"""
分析模块测试

覆盖跨平台同曲对比与单曲趋势的用例。
被 pytest 执行。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

from backend.models import SongRecord
from backend.services import analysis, storage


def _record(platform: str, rank: int, title: str, artist: str, fetched_at: str, batch_id: str) -> SongRecord:
    return SongRecord(
        platform=platform,
        chart_key="hot",
        chart_name="热歌榜",
        rank=rank,
        title=title,
        artist=artist,
        fetched_at=fetched_at,
        batch_id=batch_id,
    )


# ==============================================================================
# 用例
# ==============================================================================
def test_cross_platform_compare_finds_same_song(tmp_data_file) -> None:
    """同一首歌在多个平台出现时应合并成一行对比。"""
    records = [
        _record("qq", 1, "晴天", "周杰伦", "2026-12-28 10:00:00", "b1"),
        _record("netease", 3, "晴天", "周杰伦", "2026-12-28 10:00:00", "b1"),
    ]
    storage.append_records(records, tmp_data_file)
    result = analysis.cross_platform_compare(tmp_data_file)
    assert len(result) == 1
    assert result[0]["title"] == "晴天"
    assert result[0]["platforms"] == {"qq": 1, "netease": 3}
    assert result[0]["best_rank"] == 1


def test_song_trend_returns_rank_series(tmp_data_file) -> None:
    """多次抓取后能返回名次序列。"""
    records = [
        _record("qq", 1, "晴天", "周杰伦", "2026-12-28 10:00:00", "b1"),
        _record("qq", 3, "晴天", "周杰伦", "2026-12-29 10:00:00", "b2"),
    ]
    storage.append_records(records, tmp_data_file)
    points = analysis.song_trend(tmp_data_file, "qq", "hot", "晴天")
    assert [p["rank"] for p in points] == [1, 3]
    assert [p["fetched_at"] for p in points] == ["2026-12-28 10:00:00", "2026-12-29 10:00:00"]