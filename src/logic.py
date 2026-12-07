"""业务逻辑：排序、过滤、剩余时间文案。

纯函数，便于测试；界面层与数据层均通过本模块使用统一的规则。
"""
from __future__ import annotations

from datetime import date

from models import Task


def sort_key(task: Task, today: date | None = None) -> tuple:
    """排序键：置顶在前 → 未完成在前 → 剩余时间升序。"""
    return (not task.pinned, task.completed, task.remaining_days(today))


def sort_tasks(tasks: list[Task], today: date | None = None) -> list[Task]:
    """返回排序后的新列表（不修改原列表）。"""
    return sorted(tasks, key=lambda t: sort_key(t, today))


def filter_tasks(
    tasks: list[Task],
    category_map: dict[str, str],
    category_id: str | None = None,
    query: str = "",
) -> list[Task]:
    """按分类与搜索词过滤事项。搜索匹配名称或分类名，大小写不敏感。"""
    q = (query or "").strip().lower()
    result: list[Task] = []
    for task in tasks:
        cat_name = category_map.get(task.category_id, "未分类")
        if category_id and task.category_id != category_id:
            continue
        if q and q not in task.name.lower() and q not in cat_name.lower():
            continue
        result.append(task)
    return result


def remain_text(task: Task, today: date | None = None) -> str:
    """剩余时间文案。"""
    d = task.remaining_days(today)
    if d < 0:
        return f"已过期 {-d} 天"
    if d == 0:
        return "今天到期"
    if d == 1:
        return "明天到期"
    return f"剩余 {d} 天"
