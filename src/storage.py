"""本地 JSON 存储。

统一管理数据目录与文件读写，其它模块不得散落硬编码路径。
可通过环境变量 BOND_TODO_DATA_DIR 覆盖数据目录（主要用于测试）。
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from models import Category, Task

APP_DIR_NAME = "BondTodo"

# 内置分类（固定 id，不可删除）
BUILTIN_CATEGORIES: list[Category] = [
    Category(id="work", name="工作", builtin=True, order=0),
    Category(id="life", name="生活", builtin=True, order=1),
    Category(id="study", name="学习", builtin=True, order=2),
]


def data_dir() -> Path:
    """返回数据目录（不存在则自动创建）。"""
    override = os.environ.get("BOND_TODO_DATA_DIR")
    if override:
        path = Path(override)
    else:
        base = os.environ.get("APPDATA") or str(Path.home())
        path = Path(base) / APP_DIR_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def tasks_path() -> Path:
    return data_dir() / "tasks.json"


def config_path() -> Path:
    return data_dir() / "config.json"


# ---------- 事项 ----------

def load_tasks() -> list[Task]:
    """加载全部事项；文件不存在或损坏时返回空列表。"""
    raw = _read_json(tasks_path())
    if raw is None:
        return []
    return [Task.from_dict(item) for item in raw.get("tasks", [])]


def save_tasks(tasks: list[Task]) -> None:
    """覆盖保存全部事项。"""
    payload = {"tasks": [t.to_dict() for t in tasks]}
    _write_json(tasks_path(), payload)


# ---------- 分类 ----------

def load_categories() -> list[Category]:
    """加载分类，保证内置分类始终存在。"""
    raw = _read_json(config_path())
    items = (raw or {}).get("categories") or []
    cats = [Category.from_dict(item) for item in items]
    existing_ids = {c.id for c in cats}
    for builtin in BUILTIN_CATEGORIES:
        if builtin.id not in existing_ids:
            cats.append(builtin)
    return cats


def save_categories(categories: list[Category]) -> None:
    """覆盖保存分类（内置分类内容一并写入）。"""
    config = _load_config_raw()
    config["categories"] = [c.to_dict() for c in categories]
    _write_json(config_path(), config)


# ---------- 设置 ----------

def load_settings() -> dict[str, Any]:
    """加载应用设置。"""
    return _load_config_raw().get("settings", {"auto_start": False})


def save_settings(settings: dict[str, Any]) -> None:
    """覆盖保存应用设置。"""
    config = _load_config_raw()
    config["settings"] = settings
    _write_json(config_path(), config)


# ---------- 内部工具 ----------

def _load_config_raw() -> dict[str, Any]:
    """读取 config.json 原始字典；不存在时返回默认结构。"""
    raw = _read_json(config_path())
    if raw is None:
        return {
            "categories": [c.to_dict() for c in BUILTIN_CATEGORIES],
            "settings": {"auto_start": False},
        }
    return raw


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def _write_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )
