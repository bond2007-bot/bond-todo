"""系统托盘图标与菜单。"""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

import autostart


def make_app_icon() -> QIcon:
    """窗口与托盘使用和可执行文件相同的图标资源。"""
    root = Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[1]
    return QIcon(str(root / "assets" / "icon.ico"))


class TrayIcon:
    """托盘图标：显示/隐藏窗口、开关自启动、退出。"""

    def __init__(self, window, on_autostart_toggled) -> None:
        self._window = window
        self._on_autostart = on_autostart_toggled

        self.tray = QSystemTrayIcon(window.windowIcon(), window)
        self.tray.setToolTip("Bond Todo")

        menu = QMenu()
        self.show_action = menu.addAction("显示 / 隐藏")
        self.autostart_action = menu.addAction("开机自启动")
        self.autostart_action.setCheckable(True)
        self.autostart_action.setChecked(autostart.is_enabled())
        menu.addSeparator()
        self.quit_action = menu.addAction("退出")
        self.tray.setContextMenu(menu)

        self.show_action.triggered.connect(self.toggle_window)
        self.autostart_action.toggled.connect(self._on_autostart)
        self.quit_action.triggered.connect(self._quit)
        self.tray.activated.connect(self._on_activated)

        self.tray.show()

    def toggle_window(self) -> None:
        """显示或隐藏主窗口。"""
        if self._window.isVisible():
            self._window.hide()
        else:
            self._window.showNormal()
            self._window.raise_()
            self._window.activateWindow()

    def _on_activated(self, reason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.toggle_window()

    def _quit(self) -> None:
        self.tray.hide()
        QApplication.instance().quit()
