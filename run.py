# -*- coding: utf-8 -*-
"""
项目启动入口

python run.py：检查前端 dist → 创建 Flask 应用 → 启动后台调度线程 → 延迟自动打开浏览器。
被用户手动执行；只做装配与启动，不写业务逻辑。

作者：
    @Wujee001

创建日期：2026-12-28
版本：1.0.0

许可证：内部使用，未经许可不得传播。

"""

import threading
import webbrowser
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent


# ==============================================================================
# 内部函数
# ==============================================================================
def ensure_frontend_built() -> bool:
    """检查 frontend/dist/index.html 是否存在；不存在时打印构建提示并返回 False。

    调用者: main
    """
    if (PROJECT_ROOT / "frontend" / "dist" / "index.html").is_file():
        return True
    print(
        "未检测到 frontend/dist/index.html：请先在 frontend 目录执行 "
        "npm install && npm run build，否则首页无法显示（/api 接口仍可用）。"
    )
    return False


def open_browser(url: str, delay: float = 1.5) -> None:
    """延迟 delay 秒后用系统默认浏览器打开 url（线程定时器，不阻塞 Flask）。

    调用者: main
    """
    timer = threading.Timer(delay, webbrowser.open, args=(url,))
    timer.daemon = True
    timer.start()


def main() -> int:
    """启动流程：读配置 → 建 app → 启动后台调度 → 开浏览器 → 运行服务；返回退出码。

    调用者: __main__
    日志: INFO 启动地址与端口；端口占用时给可读提示
    """
    from backend.app import create_app
    from mlnlog import MLN_LOG_ERROR, MLN_LOG_INFO

    ensure_frontend_built()

    try:
        app = create_app()
    except ValueError as exc:
        print("配置错误：%s" % exc)
        return 1

    config = app.config["APP_CONFIG"]
    if config.schedule_enabled:
        from backend.services.scheduler import crawl_scheduler

        crawl_scheduler.start(config)
    url = "http://%s:%s/" % (config.host, config.port)

    MLN_LOG_INFO("服务已启动：%s（Ctrl+C 停止）", url)
    if config.auto_open:
        open_browser(url)

    try:
        app.run(
            host=config.host,
            port=config.port,
            debug=False,
            use_reloader=False,
            threaded=True,
        )
    except (SystemExit, OSError) as exc:
        # 实测 werkzeug 在端口占用时走 sys.exit(1)（抛 SystemExit）而非 OSError，两者都兜住
        code = exc.code if isinstance(exc, SystemExit) else 1
        if isinstance(exc, SystemExit) and not code:
            return 0
        MLN_LOG_ERROR("服务启动失败（端口 %s 监听失败，exit=%s）：%s", config.port, code, exc)
        print(
            "端口 %s 被占用或无法监听：请修改 config/config.yaml 的 "
            "server.port，或关闭占用该端口的程序后重试。" % config.port
        )
        return 1
    return 0


# ==============================================================================
# 入口
# ==============================================================================
if __name__ == "__main__":
    raise SystemExit(main())