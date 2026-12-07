"""数据模型：Task（事项）与 Category（分类）。

采用 dataclass，提供 to_dict / from_dict 用于 JSON 序列化。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any
from uuid import uuid4
from zlib import crc32
import re


def _new_id() -> str:
    return str(uuid4())


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


@dataclass
class Category:
    """事件分类。"""

    name: str
    builtin: bool = False
    order: int = 0
    id: str = field(default_factory=_new_id)
    color: str = ""

    @property
    def badge_color(self) -> str:
        if re.fullmatch(r"#[0-9a-fA-F]{6}", self.color):
            return self.color
        defaults = {"work": "#35649B", "life": "#28705F", "study": "#725294"}
        palette = ("#32637A", "#785837", "#8B4761", "#48683C", "#565890")
        return defaults.get(self.id, palette[crc32(self.id.encode("utf-8")) % len(palette)])

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "builtin": self.builtin,
            "order": self.order,
            "color": self.color,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Category:
        return cls(
            id=str(data.get("id") or _new_id()),
            name=str(data.get("name", "")),
            builtin=bool(data.get("builtin", False)),
            order=int(data.get("order", 0)),
            color=str(data.get("color") or ""),
        )


@dataclass
class Task:
    """待办事项。

    持续时间不单独存储，由 start_date / due_date 派生。
    """

    name: str
    category_id: str
    start_date: str
    due_date: str
    pinned: bool = False
    completed: bool = False
    created_at: str = field(default_factory=_now_iso)
    id: str = field(default_factory=_new_id)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "category_id": self.category_id,
            "start_date": self.start_date,
            "due_date": self.due_date,
            "pinned": self.pinned,
            "completed": self.completed,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Task:
        start = str(data.get("start_date") or date.today().isoformat())
        return cls(
            id=str(data.get("id") or _new_id()),
            name=str(data.get("name", "")),
            category_id=str(data.get("category_id", "")),
            start_date=start,
            due_date=str(data.get("due_date") or start),
            pinned=bool(data.get("pinned", False)),
            completed=bool(data.get("completed", False)),
            created_at=str(data.get("created_at") or _now_iso()),
        )

    @property
    def duration_days(self) -> int:
        """持续时间天数（含首尾两天）。"""
        start = date.fromisoformat(self.start_date)
        due = date.fromisoformat(self.due_date)
        return (due - start).days + 1

    def remaining_days(self, today: date | None = None) -> int:
        """距离到期剩余天数；负数表示已过期。"""
        today = today or date.today()
        due = date.fromisoformat(self.due_date)
        return (due - today).days
