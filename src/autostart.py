"""开机自启动（写入用户级注册表 Run 键）。

仅在 Windows 上使用；统一封装注册表读写，其它模块不得直接操作注册表。
"""
from __future__ import annotations

import os
import sys
import winreg

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_NAME = "BondTodo"


def _command() -> str:
    """返回自启动要执行的命令行。"""
    if getattr(sys, "frozen", False):
        # 打包后的 exe
        return f'"{sys.executable}"'
    # 开发环境：用 pythonw 免控制台窗口运行
    script = os.path.abspath(os.path.join(os.path.dirname(__file__), "main.py"))
    pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    interpreter = pythonw if os.path.exists(pythonw) else sys.executable
    return f'"{interpreter}" "{script}"'


def is_enabled(value_name: str = APP_NAME) -> bool:
    """查询是否已开启自启动。"""
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_READ
        ) as key:
            value, _ = winreg.QueryValueEx(key, value_name)
            return bool(value)
    except OSError:
        return False


def set_enabled(enabled: bool, value_name: str = APP_NAME) -> None:
    """开启或关闭自启动。"""
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
        if enabled:
            winreg.SetValueEx(key, value_name, 0, winreg.REG_SZ, _command())
        else:
            try:
                winreg.DeleteValue(key, value_name)
            except FileNotFoundError:
                pass
