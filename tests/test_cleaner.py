# -*- coding: utf-8 -*-
"""
清洗模块测试

覆盖 normalize_text 与 clean 的用例。
被 pytest 执行。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

from backend.models import SongRecord
from backend.services.cleaner import clean, normalize_text


def _record(rank: int, title: str, artist: str = "歌手") -> SongRecord:
    return SongRecord(
        platform="qq",
        chart_key="hot",
        chart_name="热歌榜",
        rank=rank,
        title=title,
        artist=artist,
        fetched_at="2026-12-28 10:00:00",
        batch_id="b1",
    )


# ==============================================================================
# 用例
# ==============================================================================
def test_clean_drops_duplicates(sample_records) -> None:
    """重复记录应被去重，并按 rank 连续重编号。"""
    records = [
        _record(1, "晴天", "周杰伦"),
        _record(2, " 晴天 ", " 周杰伦 "),
        _record(3, "夜曲", "周杰伦"),
    ]
    result = clean(records)
    assert [r.title for r in result] == ["晴天", "夜曲"]
    assert [r.rank for r in result] == [1, 2]


def test_normalize_text_strips_whitespace() -> None:
    """首尾空格、换行与连续空白应被压成单个空格。"""
    assert normalize_text("  晴天 \n") == "晴天"
    assert normalize_text("周杰伦\t　演唱") == "周杰伦 演唱"
    assert normalize_text("") == ""