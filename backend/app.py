# -*- coding: utf-8 -*-
"""
Flask 应用工厂

创建应用、初始化分级日志（logs/mlnlog.py）、注册 /api 蓝图、托管 frontend/dist 静态页面。
被 run.py 调用；是后端唯一的装配点。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

from typing import Optional

from flask import Flask


# ==============================================================================
# 对外函数（占位）
# ==============================================================================
def configure_logging(config) -> None:
    """初始化 MlnLog：设级别为 config.log_level，日志文件写到 config.log_file。

    调用者: create_app
    约束: logs/mlnlog.py 原样使用，不修改；只在校验入口调用一次
    TODO: 实现待确认（sys.path 注入 logs 目录方式）。
    """
    raise NotImplementedError


def register_static(app: Flask) -> None:
    """让 Flask 托管 frontend/dist（单页应用，未知路径回退 index.html）。

    调用者: create_app
    约束: dist 不存在时不报错，首页返回「请先构建前端」提示
    TODO: 实现待确认。
    """
    raise NotImplementedError


def create_app(config_path: Optional[str] = None) -> Flask:
    """应用工厂：加载配置、配日志、挂蓝图、挂静态页。

    调用者: run.py :: main
    异常: 配置非法时抛 ValueError
    TODO: 实现待确认。
    """
    raise NotImplementedError