# -*- coding: utf-8 -*-
"""
pytest 公共夹具

把项目根加入 sys.path，提供临时数据文件与示例记录夹具，并静默初始化日志。
被 tests/ 下全部测试使用；只做测试准备，不含业务逻辑。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
LOGS = ROOT / "logs"
for _p in (ROOT, LOGS):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from mlnlog import LogLevel, MlnLog  # noqa: E402

MlnLog.initialize(LogLevel.WARN, console=False)
os.environ["LLM_API_KEY"] = ""  # 测试环境强制未配置密钥，避免读取本机 .env 真实密钥


# ==============================================================================
# 夹具
# ==============================================================================
@pytest.fixture
def tmp_data_file(tmp_path: Path) -> str:
    """返回一个临时 SQLite 数据库路径（文件尚未创建）。"""
    return str(tmp_path / "rankings.db")


@pytest.fixture
def sample_records() -> list:
    """返回两条示例 SongRecord（同批同榜），供 cleaner / storage 测试使用。"""
    from backend.models import SongRecord

    return [
        SongRecord(
            platform="qq",
            chart_key="hot",
            chart_name="热歌榜",
            rank=1,
            title="晴天",
            artist="周杰伦",
            score=100.0,
            fetched_at="2026-12-28 10:00:00",
            batch_id="b1",
        ),
        SongRecord(
            platform="qq",
            chart_key="hot",
            chart_name="热歌榜",
            rank=2,
            title="夜曲",
            artist="周杰伦",
            score=98.5,
            fetched_at="2026-12-28 10:00:00",
            batch_id="b1",
        ),
    ]