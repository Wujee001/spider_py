# -*- coding: utf-8 -*-
"""
接口层测试

覆盖 /api/status 与 /api/charts 的最小 Flask 测试客户端用例。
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
    data_file = (tmp_path / "rankings.csv").as_posix()
    log_file = (tmp_path / "test.log").as_posix()
    cfg_file = tmp_path / "config.yaml"
    cfg_file.write_text(
        "storage:\n  data_file: %s\nlog:\n  file: %s\n  level: ERROR\n"
        % (data_file, log_file),
        encoding="utf-8",
    )
    app = create_app(str(cfg_file))
    app.config["TESTING"] = True
    return app.test_client()


# ==============================================================================
# 用例
# ==============================================================================
def test_status_returns_json(client) -> None:
    """/api/status 返回 JSON，含 last_updated 字段。"""
    resp = client.get("/api/status")
    assert resp.status_code == 200
    data = resp.get_json()
    assert "last_updated" in data
    assert data["last_updated"] is None


def test_charts_lists_platforms(client) -> None:
    """/api/charts 返回三家平台的榜单列表。"""
    resp = client.get("/api/charts")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["total"] == len(data["charts"]) > 0
    platforms = {item["platform"] for item in data["charts"]}
    assert platforms == {"qq", "netease", "kugou"}