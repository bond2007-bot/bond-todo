# Bond Todo

Bond Todo 是一款基于 Python 和 PySide6 的轻量级 Windows 待办应用。事项和设置保存在本地，无需注册账号。

## 功能

- 添加、编辑、搜索和完成事项，自定义分类颜色，设置持续时间与到期日期。
- 右键置顶、编辑或删除事项。勾选完成时，标题逐笔划除，卡片平滑落位。
- 通过齿轮进入设置，导入图片作为背景，调整填充、位置、模糊和遮罩。
- 支持窗口置顶、系统托盘和可选的开机自启动。

## 运行和打包

在 Windows 上用 Python 3.13 执行：

```powershell
python -m pip install -r requirements.txt
python src/main.py
```

生成单文件 Windows 程序：

```powershell
python -m pip install -r requirements-dev.txt
python -m PyInstaller build/build.spec --noconfirm
```

生成的程序位于 `dist/BondTodo.exe`。默认数据目录为 `%APPDATA%\BondTodo`。

## 持续维护

项目持续维护。我会结合使用反馈修复问题、打磨交互，并逐步完善功能。欢迎在 GitHub Issues 提交问题或建议。实施记录与验收清单见 [项目文档](docs/)。
