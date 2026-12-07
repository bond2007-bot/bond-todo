"""Bond Todo 主窗口。

负责装配工具栏与事项列表，并把用户操作落到数据层。
"""
from __future__ import annotations

from dataclasses import asdict

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QToolButton,
    QVBoxLayout,
)

import logic
import storage
from models import Task
from ui import icons, theme
from ui.background import BackgroundOptions, BackgroundSurface, read_background
from ui.background_settings import BackgroundSettingsDialog
from ui.category_dialog import CategoryDialog
from ui.feature_dialog import FeatureDialog
from ui.task_edit import TaskEditDialog
from ui.task_list import TaskListWidget


class MainWindow(QMainWindow):
    """应用主窗口。"""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Bond Todo")
        self.resize(460, 600)

        self.tasks: list[Task] = storage.load_tasks()
        self.categories = storage.load_categories()

        self._build_ui()
        self._rebuild_category_filter()
        self.refresh_list()

    def closeEvent(self, event) -> None:  # noqa: N802（Qt 命名约定）
        """关闭窗口时最小化到托盘，而不是退出程序。"""
        event.ignore()
        self.hide()

    def _build_ui(self) -> None:
        options = BackgroundOptions.from_dict(storage.load_settings().get("background"))
        self.background = BackgroundSurface(options, read_background(options.path))
        root = QVBoxLayout(self.background)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(10)

        # 顶部工具栏
        toolbar = QHBoxLayout()
        self.settings_btn = QToolButton()
        self.settings_btn.setObjectName("settingsButton")
        self.settings_btn.setIcon(icons.make_gear_icon())
        self.settings_btn.setIconSize(QSize(20, 20))
        self.settings_btn.setAccessibleName("设置")
        self.settings_btn.setToolTip("设置")
        self.settings_btn.clicked.connect(self.open_settings)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("搜索事项 / 分类")

        self.category_filter = QComboBox()

        self.pin_btn = QToolButton()
        self.pin_btn.setObjectName("toolbarPinButton")
        self.pin_btn.setCheckable(True)
        self.pin_btn.setIconSize(QSize(16, 16))
        self.pin_btn.setToolTip("窗口置顶：开启后保持在其他窗口上方")
        self.pin_btn.setIcon(icons.make_pin_icon(False))
        self.pin_btn.toggled.connect(self._update_pin_icon)

        self.cat_btn = QPushButton("分类")
        self.add_btn = QPushButton("＋ 添加")
        self.add_btn.setObjectName("addButton")

        toolbar.addWidget(self.settings_btn)
        toolbar.addWidget(self.search_edit, 1)
        toolbar.addWidget(self.category_filter)
        toolbar.addWidget(self.pin_btn)
        toolbar.addWidget(self.cat_btn)
        toolbar.addWidget(self.add_btn)
        root.addLayout(toolbar)

        # 事项列表
        self.task_list = TaskListWidget(background=self.background)
        root.addWidget(self.task_list, 1)

        self.setCentralWidget(self.background)

        # 信号连接（所有控件就绪后再连接）
        self.search_edit.textChanged.connect(self.refresh_list)
        self.category_filter.currentIndexChanged.connect(self.refresh_list)
        self.pin_btn.toggled.connect(self.set_window_on_top)
        self.cat_btn.clicked.connect(self.manage_categories)
        self.add_btn.clicked.connect(self.add_task)
        self.task_list.task_toggled.connect(self.toggle_complete)
        self.task_list.edit_requested.connect(self.edit_task)
        self.task_list.delete_requested.connect(self.delete_task)
        self.task_list.pin_requested.connect(self.toggle_pin)

    def _update_pin_icon(self, checked: bool) -> None:
        """未置顶时图钉倾斜，置顶时正放。"""
        color = "#FFFFFF" if checked else theme.COLOR_TEXT
        self.pin_btn.setIcon(icons.make_pin_icon(checked, color=color))

    def open_settings(self) -> None:
        dialog = FeatureDialog(self)
        dialog.setWindowTitle("设置")
        dialog.setMinimumWidth(300)
        layout = QVBoxLayout(dialog)
        layout.addWidget(dialog.label("个性化"))
        background = QPushButton("背景设置")
        background.clicked.connect(lambda: self.open_background_settings(dialog))
        layout.addWidget(background)
        close = QPushButton("关闭")
        close.setStyleSheet(theme.feature_primary_stylesheet())
        close.clicked.connect(dialog.accept)
        layout.addWidget(close, alignment=Qt.AlignmentFlag.AlignRight)
        background.setFocus()
        dialog.exec()

    def open_background_settings(self, parent=None) -> None:
        dialog = BackgroundSettingsDialog(
            self.background.options, self.background.image, self.background.size(), parent or self
        )
        if dialog.exec():
            settings = storage.load_settings()
            settings["background"] = asdict(dialog.options)
            try:
                storage.save_settings(settings)
            except OSError:
                QMessageBox.warning(self, "无法保存", "背景设置未能保存，请检查数据目录是否可写。")
                return
            self.background.options = dialog.options
            self.background.set_picture(dialog.preview.image)
            self.refresh_list()

    def set_window_on_top(self, on: bool) -> None:
        """开启或取消窗口置顶（保持在其他普通窗口上方）。"""
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, on)
        self.show()

    def refresh_list(self, *args, completed_change: Task | None = None) -> None:
        """按当前搜索词与分类筛选，排序后刷新列表。"""
        text = self.search_edit.text()
        cat_id = self.category_filter.currentData()
        cat_map = {c.id: c.name for c in self.categories}

        shown = logic.filter_tasks(self.tasks, cat_map, cat_id, text)
        shown = logic.sort_tasks(shown)
        self.task_list.set_tasks(shown, {c.id: c for c in self.categories}, completed_change)

    def _rebuild_category_filter(self) -> None:
        self.category_filter.blockSignals(True)
        self.category_filter.clear()
        self.category_filter.addItem("全部分类", None)
        for c in self.categories:
            self.category_filter.addItem(c.name, c.id)
        self.category_filter.blockSignals(False)

    def _save_tasks(self) -> None:
        storage.save_tasks(self.tasks)

    # ---------- 事项操作 ----------

    def toggle_complete(self, task: Task, checked: bool) -> None:
        task.completed = checked
        self._save_tasks()
        self.refresh_list(completed_change=task)

    def add_task(self) -> None:
        dialog = TaskEditDialog(self.categories, parent=self)
        if dialog.exec():
            fields = dialog.result_fields()
            self.tasks.append(
                Task(
                    name=fields["name"],
                    category_id=fields["category_id"],
                    start_date=fields["start_date"],
                    due_date=fields["due_date"],
                )
            )
            self._save_tasks()
            self.refresh_list()

    def edit_task(self, task: Task) -> None:
        dialog = TaskEditDialog(self.categories, task=task, parent=self)
        if dialog.exec():
            fields = dialog.result_fields()
            task.name = fields["name"]
            task.category_id = fields["category_id"]
            task.due_date = fields["due_date"]
            self._save_tasks()
            self.refresh_list()

    def delete_task(self, task: Task) -> None:
        ret = QMessageBox.question(
            self,
            "删除事项",
            f"确定删除「{task.name}」吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if ret == QMessageBox.StandardButton.Yes:
            self.tasks.remove(task)
            self._save_tasks()
            self.refresh_list()

    def toggle_pin(self, task: Task) -> None:
        task.pinned = not task.pinned
        self._save_tasks()
        self.refresh_list()

    # ---------- 分类操作 ----------

    def manage_categories(self) -> None:
        before_ids = {c.id for c in self.categories}
        dialog = CategoryDialog(self.categories, parent=self)
        if dialog.exec():
            self.categories = dialog.result_categories()
            storage.save_categories(self.categories)

            # 被删除分类下的事项改为未分类
            after_ids = {c.id for c in self.categories}
            removed = before_ids - after_ids
            if removed:
                for task in self.tasks:
                    if task.category_id in removed:
                        task.category_id = ""
                self._save_tasks()

            self._rebuild_category_filter()
            self.refresh_list()
