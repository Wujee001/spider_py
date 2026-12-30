# -*- coding: utf-8 -*-
"""
AI 榜单问答模块测试

覆盖未配置密钥抛 402、正常调用大模型与上游错误映射（网络请求用 monkeypatch 伪造）。
被 pytest 执行。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

import pytest

from backend.config import LLMConfig
from backend.models import SongRecord
from backend.services import chat
from backend.services.chat import LLMCallError, LLMKeyMissingError, chat_reply


class _FakeResponse:
    def __init__(self, status_code: int, payload: dict) -> None:
        self.status_code = status_code
        self._payload = payload
        self.text = ""

    def json(self) -> dict:
        return self._payload


def test_chat_reply_requires_key(sample_records) -> None:
    """未配置密钥时不兜底，直接抛 LLMKeyMissingError（接口层返回 402）。"""
    with pytest.raises(LLMKeyMissingError):
        chat_reply(
            LLMConfig(api_key=""),
            "qq",
            "hot",
            "热歌榜",
            "2026-12-28 10:00:00",
            sample_records,
            [{"role": "user", "content": "榜首是谁？"}],
        )


def test_chat_reply_calls_llm(monkeypatch, sample_records) -> None:
    """配置密钥后应把榜单数据与对话历史发给大模型，并返回回复内容。"""
    captured = {}

    def fake_post(url, headers=None, json=None, timeout=None):
        captured["url"] = url
        captured["headers"] = headers
        captured["json"] = json
        return _FakeResponse(200, {"choices": [{"message": {"content": "榜首是《晴天》。"}}]})

    monkeypatch.setattr(chat.requests, "post", fake_post)
    result = chat_reply(
        LLMConfig(api_key="test-key", base_url="https://example.com/v1", model="test-model"),
        "qq",
        "hot",
        "热歌榜",
        "2026-12-28 10:00:00",
        sample_records,
        [{"role": "user", "content": "榜首是谁？"}],
    )
    assert result["reply"] == "榜首是《晴天》。"
    assert result["model"] == "test-model"
    assert captured["url"] == "https://example.com/v1/chat/completions"
    assert captured["headers"]["Authorization"] == "Bearer test-key"
    assert "晴天" in captured["json"]["messages"][0]["content"]


def test_chat_reply_maps_upstream_error(monkeypatch, sample_records) -> None:
    """上游返回错误时抛 LLMCallError 并保留状态码，不降级、不编造回答。"""
    def fake_post(url, headers=None, json=None, timeout=None):
        return _FakeResponse(402, {"error": {"message": "Insufficient balance"}})

    monkeypatch.setattr(chat.requests, "post", fake_post)
    with pytest.raises(LLMCallError) as exc_info:
        chat_reply(
            LLMConfig(api_key="test-key", base_url="https://example.com/v1", model="test-model"),
            "qq",
            "hot",
            "热歌榜",
            "2026-12-28 10:00:00",
            sample_records,
            [{"role": "user", "content": "榜首是谁？"}],
        )
    assert exc_info.value.status_code == 402
    assert "HTTP 402" in str(exc_info.value)


def test_chat_reply_retrieves_full_catalog(monkeypatch, sample_records) -> None:
    """问题提到其他榜单的歌手时，应把全库命中记录与各榜榜首加入上下文。"""
    captured = {}

    def fake_post(url, headers=None, json=None, timeout=None):
        captured["json"] = json
        return _FakeResponse(200, {"choices": [{"message": {"content": "华晨宇在网易云原创榜第 2 名。"}}]})

    monkeypatch.setattr(chat.requests, "post", fake_post)
    other = SongRecord(
        platform="netease",
        chart_key="3779629",
        chart_name="原创榜",
        rank=2,
        title="新世界",
        artist="华晨宇",
        fetched_at="2026-12-28 10:00:00",
        batch_id="b1",
    )
    other2 = SongRecord(
        platform="kugou",
        chart_key="8888",
        chart_name="TOP500",
        rank=1,
        title="稻香",
        artist="周杰伦",
        fetched_at="2026-12-28 10:00:00",
        batch_id="b1",
    )
    result = chat_reply(
        LLMConfig(api_key="test-key", base_url="https://example.com/v1", model="test-model"),
        "qq",
        "hot",
        "热歌榜",
        "2026-12-28 10:00:00",
        sample_records,
        [{"role": "user", "content": "华晨宇在哪个榜单有？"}],
        all_records=sample_records + [other, other2],
        history_loader=lambda record: [{"date": "2026-12-28", "rank": 2}],
    )
    assert result["reply"]
    system_msg = captured["json"]["messages"][0]["content"]
    assert "跨榜检索" in system_msg
    assert "网易云音乐「原创榜」第 2 名：华晨宇《新世界》" in system_msg
    assert "酷狗音乐「TOP500」榜首：周杰伦《稻香》" in system_msg
    assert "各榜最新快照收录歌曲数" in system_msg
    assert "命中歌曲近 7 天本地快照名次" in system_msg