# -*- coding: utf-8 -*-
"""
后端包入口

music_rank 后端包（Flask 应用、适配器、服务层统一挂在此包下）。
同时把项目根下的 logs/ 加入 sys.path，使包内任意模块可直接 import mlnlog；
只做包声明、版本号与日志路径注入，不放业务逻辑。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

import sys
from pathlib import Path

__version__ = "1.0.0"

# ==============================================================================
# 日志模块路径注入（logs/mlnlog.py 原样使用，不改内容）
# ==============================================================================
_LOGS_DIR = Path(__file__).resolve().parents[1] / "logs"
if str(_LOGS_DIR) not in sys.path:
    sys.path.insert(0, str(_LOGS_DIR))