"""Bond Todo 程序入口。

负责创建 QApplication、应用主题、托盘与自启动，并进入事件循环。
运行方式：在项目根目录执行 `python src/main.py`。
"""
import sys

from PySide6.QtWidgets import QApplication

import autostart
import storage
from app import MainWindow
from tray import TrayIcon, make_app_icon
from ui import theme


def main() -> int:
    """启动应用，返回退出码。"""
    app = QApplication(sys.argv)
    app.setApplicationName("Bond Todo")
    app.setWindowIcon(make_app_icon())
    app.setStyleSheet(theme.build_stylesheet())
    # 关闭窗口时最小化到托盘，不退出程序
    app.setQuitOnLastWindowClosed(False)

    # 启动时同步自启动设置到注册表
    settings = storage.load_settings()
    autostart.set_enabled(bool(settings.get("auto_start", False)))

    window = MainWindow()
    window.show()

    def on_autostart_toggled(enabled: bool) -> None:
        autostart.set_enabled(enabled)
        current = storage.load_settings()
        current["auto_start"] = enabled
        storage.save_settings(current)

    # 保持引用，托盘在事件循环期间持续存在
    tray = TrayIcon(window, on_autostart_toggled)  # noqa: F841

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
