# -*- coding: utf-8 -*-
"""
平台历史回填测试

用 monkeypatch 模拟平台返回，验证 QQ / 酷狗的按需历史抓取逻辑。
被 pytest 执行。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

from datetime import date, timedelta

from backend.adapters import kugou, qq


def test_qq_fetch_song_history_daily(monkeypatch) -> None:
    """QQ 日榜按 date 参数查历史，返回 {日期: 名次}。"""
    today = date.today()
    yesterday = (today - timedelta(days=1)).isoformat()
    calls: list[str] = []

    def fake_fetch_json(url, params=None, **kwargs):
        calls.append(params["date"])
        return {
            "code": 0,
            "date": params["date"],
            "total_song_num": 1,
            "update_time": params["date"],
            "songlist": [
                {"data": {"songname": "晴天", "singer": [{"name": "周杰伦"}]}}
            ],
        }

    monkeypatch.setattr(qq, "fetch_json", fake_fetch_json)
    result = qq.QQAdapter().fetch_song_history(
        "hot",
        "晴天",
        days=2,
        skip_dates={today.isoformat()},
        artist="周杰伦",
    )
    assert result == {yesterday: 1}
    assert yesterday in calls


def test_kugou_fetch_song_history_vol(monkeypatch) -> None:
    """酷狗先查往期列表，再用 volid 查往期歌曲名次。"""
    today = date.today()
    yesterday = (today - timedelta(days=1)).isoformat()
    seen_params: list[dict] = []

    def fake_fetch_json(url, params=None, **kwargs):
        seen_params.append({"url": url, **(params or {})})
        if url == kugou.VOL_URL:
            return {
                "data": {
                    "info": [
                        {
                            "vols": [
                                {
                                    "voltime": yesterday + " 08:30:00",
                                    "volid": 12345,
                                }
                            ]
                        }
                    ]
                }
            }
        return {
            "errcode": 0,
            "data": {
                "total": 1,
                "info": [
                    {
                        "songname": "晴天",
                        "authors": [{"author_name": "周杰伦"}],
                        "rank_id_publish_date": yesterday + " 08:30:00",
                    }
                ],
            },
        }

    monkeypatch.setattr(kugou, "fetch_json", fake_fetch_json)
    result = kugou.KugouAdapter().fetch_song_history(
        "6666",
        "晴天",
        days=2,
        skip_dates={today.isoformat()},
        artist="周杰伦",
    )
    assert result == {yesterday: 1}
    song_call = next(item for item in seen_params if item["url"] == kugou.SONG_URL)
    assert song_call["volid"] == 12345
    assert song_call["ranktype"] == 2