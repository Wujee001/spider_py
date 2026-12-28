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

from pathlib import Path
from typing import Optional

from flask import Flask, send_from_directory

import backend  # noqa: F401  确保 backend/__init__.py 已注入 logs 路径
from backend.api import routes
from backend.config import load_config
from backend.services import storage

# 项目根目录：backend/app.py 的上两级
PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _resolve_path(path: str) -> str:
    """把配置里的相对路径按项目根解析为绝对路径；已是绝对路径则原样返回。"""
    p = Path(path)
    if p.is_absolute():
        return str(p)
    return str(PROJECT_ROOT / p)


# ==============================================================================
# 对外函数
# ==============================================================================
def configure_logging(config) -> None:
    """初始化 MlnLog：设级别为 config.log_level，日志文件写到 config.log_file。

    调用者: create_app
    约束: 不改 logs/mlnlog.py；每次 create_app 初始化一次，非法级别回退 INFO。
    说明: 相对日志路径按项目根解析；非法级别回退 INFO；控制台输出开启。
    """
    from mlnlog import LogLevel, MlnLog

    name = str(getattr(config, "log_level", "INFO") or "INFO").upper()
    level_map = {
        "DEBUG": LogLevel.DEBUG,
        "INFO": LogLevel.INFO,
        "WARN": LogLevel.WARN,
        "WARNING": LogLevel.WARN,
        "ERROR": LogLevel.ERROR,
    }
    level = level_map.get(name, LogLevel.INFO)

    MlnLog.initialize(level, console=True)
    if getattr(config, "log_file", ""):
        MlnLog.get_instance().set_log_file(_resolve_path(str(config.log_file)))


def register_static(app: Flask) -> None:
    """让 Flask 托管 frontend/dist（单页应用，未知路径回退 index.html）。

    调用者: create_app
    约束: dist 不存在时不报错，首页返回「请先构建前端」提示
    """
    dist_dir = PROJECT_ROOT / "frontend" / "dist"

    if not (dist_dir / "index.html").is_file():
        @app.get("/")
        def frontend_not_built():  # noqa: ANN202
            return (
                "前端尚未构建：请先在 frontend 目录执行 npm install && npm run build",
                200,
                {"Content-Type": "text/plain; charset=utf-8"},
            )

        return

    @app.get("/")
    @app.get("/<path:file_path>")
    def serve_spa(file_path: str = ""):  # noqa: ANN202
        """静态文件存在就返回该文件，否则回退 index.html（SPA）；/api 前缀不接管。"""
        if file_path.startswith("api/"):
            return ("Not Found", 404)
        if file_path:
            candidate = dist_dir / file_path
            if candidate.is_file():
                return send_from_directory(dist_dir, file_path)
        return send_from_directory(dist_dir, "index.html")


def create_app(config_path: Optional[str] = None) -> Flask:
    """应用工厂：加载配置、配日志、挂蓝图、挂静态页。

    调用者: run.py :: main
    异常: 配置非法时抛 ValueError
    """
    config = load_config(config_path)
    config.data_file = _resolve_path(config.data_file)
    config.log_file = _resolve_path(config.log_file)

    configure_logging(config)
    storage.ensure_data_file(config.data_file)

    app = Flask(__name__, static_folder=None)
    app.config["APP_CONFIG"] = config
    app.json.ensure_ascii = False

    app.register_blueprint(routes.bp)
    register_static(app)
    return app