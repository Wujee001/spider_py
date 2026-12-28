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

from datetime import date, timedelta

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


def test_song_trend_returns_daily_rank_series(tmp_data_file) -> None:
    """近 N 天按自然日取当天最后一次快照，缺失日期留空。"""
    today = date.today()
    yesterday = today - timedelta(days=1)
    records = [
        _record("qq", 1, "晴天", "周杰伦", yesterday.isoformat() + " 10:00:00", "b1"),
        _record("qq", 5, "晴天", "周杰伦", yesterday.isoformat() + " 12:00:00", "b2"),
        _record("qq", 3, "晴天", "周杰伦", today.isoformat() + " 09:00:00", "b3"),
    ]
    storage.append_records(records, tmp_data_file)
    points = analysis.song_trend(tmp_data_file, "qq", "hot", "晴天", days=3)
    assert len(points) == 3
    assert [p["rank"] for p in points] == [None, 5, 3]
    assert [p["date"] for p in points] == [
        (today - timedelta(days=2)).isoformat(),
        yesterday.isoformat(),
        today.isoformat(),
    ]
    assert points[1]["fetched_at"] == yesterday.isoformat() + " 12:00:00"
    assert points[0]["fetched_at"] is None


def test_song_trend_merges_remote_history(tmp_data_file) -> None:
    """本地缺失日期用平台历史名次补位，来源标记为 history。"""
    today = date.today()
    yesterday = today - timedelta(days=1)
    records = [
        _record("qq", 3, "晴天", "周杰伦", today.isoformat() + " 09:00:00", "b1"),
    ]
    storage.append_records(records, tmp_data_file)
    points = analysis.song_trend(
        tmp_data_file,
        "qq",
        "hot",
        "晴天",
        days=3,
        remote_ranks={yesterday.isoformat(): 7},
    )
    assert len(points) == 3
    assert [p["rank"] for p in points] == [None, 7, 3]
    assert [p["source"] for p in points] == [None, "history", "local"]
    assert points[1]["fetched_at"] is None


def test_song_trend_matches_artist_for_same_title(tmp_data_file) -> None:
    """同名不同歌手的歌曲按 artist 区分，不互相覆盖名次。"""
    today = date.today()
    records = [
        _record("qq", 2, "我不难过", "孙燕姿", today.isoformat() + " 10:00:00", "b1"),
        _record("qq", 203, "我不难过", "李荣浩", today.isoformat() + " 10:00:00", "b1"),
    ]
    storage.append_records(records, tmp_data_file)
    points = analysis.song_trend(
        tmp_data_file, "qq", "hot", "我不难过", days=1, artist="孙燕姿"
    )
    assert len(points) == 1
    assert points[0]["rank"] == 2


def test_song_trend_excludes_older_days(tmp_data_file) -> None:
    """超出 days 窗口的历史快照不返回。"""
    today = date.today()
    records = [
        _record("qq", 1, "晴天", "周杰伦", (today - timedelta(days=10)).isoformat() + " 10:00:00", "b1"),
    ]
    storage.append_records(records, tmp_data_file)
    assert analysis.song_trend(tmp_data_file, "qq", "hot", "晴天", days=7) == []