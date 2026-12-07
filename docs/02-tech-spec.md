# Bond Todo — 技术规范

## 1. 技术栈

| 项 | 选型 | 理由 |
|---|---|---|
| 语言 | Python 3.13 | 本机已装 3.13.9 |
| GUI | PySide6 | 轻量、成熟、Windows 适配好、自带托盘支持 |
| 存储 | 本地 JSON | 单机单用户、结构简单、易备份 |
| 打包 | PyInstaller | 打成单个 exe，免安装、双击即用 |

## 2. 目录结构

```
bond todo/
├── CLAUDE.md
├── requirements.txt
├── docs/                 # 标准文档（见 CLAUDE.md 指引）
├── devlogs/              # 每日开发日志（YYYY-MM-DD.md）
├── src/
│   ├── main.py           # 程序入口
│   ├── app.py            # 主窗口与整体装配
│   ├── models.py         # Task / Category 数据模型
│   ├── storage.py        # 数据目录与 JSON 读写
│   ├── logic.py          # 排序 / 过滤 / 剩余时间文案
│   ├── autostart.py      # 开机自启动（注册表）
│   ├── tray.py           # 系统托盘
│   └── ui/
│       ├── theme.py      # 淡蓝主题常量（颜色 / 字体）
│       ├── task_list.py  # 事项列表视图
│       ├── task_edit.py  # 添加 / 编辑对话框
│       └── category_dialog.py # 分类管理对话框
├── assets/
│   └── icon.ico
└── build/
    └── build.spec        # PyInstaller 配置
```

## 3. 数据模型

### Task（事项）

| 字段 | 类型 | 说明 |
|---|---|---|
| id | str | UUID，唯一标识 |
| name | str | 事项名称，必填 |
| category_id | str | 所属分类 id |
| start_date | str | 开始日期（YYYY-MM-DD，即创建当天） |
| due_date | str | 到期日期（YYYY-MM-DD，可修改） |
| pinned | bool | 是否置顶 |
| completed | bool | 是否完成 |
| created_at | str | 创建时间（ISO 时间戳） |

> 持续时间（天数）不单独存储，由 `duration = (due_date - start_date).days + 1` 派生。

### Category（分类）

| 字段 | 类型 | 说明 |
|---|---|---|
| id | str | 唯一标识（内置分类用固定 id） |
| name | str | 分类名称 |
| builtin | bool | 是否内置（内置分类不可删除） |
| order | int | 显示顺序 |

## 4. 存储路径与文件

- 数据目录：`%APPDATA%\BondTodo\`
  - `tasks.json` → `{ "tasks": [Task...] }`
  - `config.json` → `{ "categories": [Category...], "settings": { "auto_start": false } }`
- 内置分类默认值：工作、生活、学习。
- 所有路径统一由 `src/storage.py` 提供，**禁止在其它模块散落硬编码路径**。

## 5. 关键业务规则

- **剩余天数** = `(due_date - 今天).days`；负数表示已过期。
- **到期判定**：剩余天数 < 0 → 已过期，标红。
- **排序**：置顶事项在前（置顶内按剩余天数升序）→ 未完成事项按剩余天数升序 → 已完成事项沉底。
- **完成处理**：`completed = True` → 灰 + 删除线，排到未完成事项之后。
- **搜索**：按名称、分类名称做大小写不敏感的模糊匹配。

## 6. 开机自启动

- 注册表键：`HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run`
- 键名：`BondTodo`，值为 exe 完整路径（含引号）。
- 使用 Python 标准库 `winreg` 读写，由 `src/autostart.py` 统一封装。

## 7. 编码约定

- 遵循 PEP 8；建议补类型标注。
- 分层：`models`（数据）、`storage`（读写）、`ui`（界面）、`autostart`、`tray`，避免跨层乱调用。
- 注释使用中文，关键逻辑必须注释。
