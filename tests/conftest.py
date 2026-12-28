# -*- coding: utf-8 -*-
"""
pytest 公共夹具

把项目根加入 sys.path，提供临时数据文件与示例配置夹具。
被 tests/ 下全部测试使用；只做测试准备，不含业务逻辑。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


# ==============================================================================
# 夹具（占位）
# ==============================================================================
@pytest.fixture
def tmp_data_file(tmp_path: Path) -> str:
    """返回一个临时 CSV 路径（文件尚未创建）。

    TODO: 实现待确认（是否预先写表头）。
    """
    return str(tmp_path / "rankings.csv")


@pytest.fixture
def sample_records() -> list:
    """返回两条示例 SongRecord，供 cleaner / storage 测试使用。

    TODO: 实现待确认（示例字段取值）。
    """
    raise NotImplementedError