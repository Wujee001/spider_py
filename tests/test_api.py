# -*- coding: utf-8 -*-
"""
接口层测试

覆盖 /api/status、/api/charts 与 /api/chat 校验的最小 Flask 测试客户端用例。
被 pytest 执行。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

import pytest

from backend.app import create_app


@pytest.fixture
def client(tmp_path):
    data_file = (tmp_path / "rankings.db").as_posix()
    log_file = (tmp_path / "test.log").as_posix()
    cfg_file = tmp_path / "config.yaml"
    cfg_file.write_text(
        "storage:\n  data_file: %s\nlog:\n  file: %s\n  level: ERROR\n"
        % (data_file, log_file),
        encoding="utf-8",
    )
    app = create_app(str(cfg_file))
    app.config["TESTING"] = True
    app.config["APP_CONFIG"].llm.api_key = ""
    return app.test_client()


# ==============================================================================
# 用例
# ==============================================================================
def test_status_returns_json(client) -> None:
    """/api/status 返回 JSON，含 last_updated 与 scheduler 状态快照。"""
    resp = client.get("/api/status")
    assert resp.status_code == 200
    data = resp.get_json()
    assert "last_updated" in data
    assert data["last_updated"] is None
    assert data["scheduler"]["busy"] is False
    assert "interval" in data["scheduler"]


def test_selection_syncs_scheduler(client, monkeypatch) -> None:
    """/api/selection 过滤非法 key 后同步给后台调度器。"""
    from backend.api import routes

    captured = {}

    def fake_set_selection(keys, wake=True):
        captured["keys"] = keys
        captured["wake"] = wake

    monkeypatch.setattr(routes.crawl_scheduler, "set_selection", fake_set_selection)
    resp = client.post(
        "/api/selection",
        json={"charts": ["qq:hot", "invalid:key", "netease:3779629", "qq:hot"]},
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["charts"] == ["qq:hot", "netease:3779629"]
    assert data["total"] == 2
    assert captured["keys"] == ["qq:hot", "netease:3779629"]
    assert captured["wake"] is True


def test_charts_lists_platforms(client) -> None:
    """/api/charts 返回三家平台的榜单列表。"""
    resp = client.get("/api/charts")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["total"] == len(data["charts"]) > 0
    platforms = {item["platform"] for item in data["charts"]}
    assert platforms == {"qq", "netease", "kugou"}


def test_chat_validation_and_missing_key(client) -> None:
    """/api/chat 非法请求返回 400；未配置密钥返回 402，不做本地兜底。"""
    bad = client.post("/api/chat", json={"platform": "qq", "chart_key": "hot", "messages": []})
    assert bad.status_code == 400

    resp = client.post(
        "/api/chat",
        json={
            "platform": "qq",
            "chart_key": "hot",
            "messages": [{"role": "user", "content": "榜首是谁？"}],
        },
    )
    assert resp.status_code == 402
    data = resp.get_json()
    assert "LLM_API_KEY" in data["error"]
    assert "reply" not in data
    assert "api_key" not in data