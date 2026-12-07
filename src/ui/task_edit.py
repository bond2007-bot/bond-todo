"""添加 / 编辑事项对话框。"""
from __future__ import annotations

from datetime import date, timedelta

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from models import Task
from ui.feature_dialog import FeatureDialog
from ui.task_calendar import TaskCalendar


class TaskEditDialog(FeatureDialog):
    """添加或编辑事项；结束后用 result_fields() 读取结果。"""

    def __init__(
        self,
        categories,
        task: Task | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("编辑事项" if task else "添加事项")
        self.setMinimumWidth(360)

        self._categories = categories
        self._task = task
        # 起始日期：编辑时保留原 start_date，新增时用今天
        self._start = (
            date.fromisoformat(task.start_date) if task else date.today()
        )

        self._build_ui()

        if task:
            self._load_task(task)
        else:
            self.duration_spin.setValue(3)

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.name_edit = QLineEdit()
        form.addRow(self.label("名称"), self.name_edit)

        self.category_combo = QComboBox()
        for c in self._categories:
            self.category_combo.addItem(c.name, c.id)
        form.addRow(self.label("分类"), self.category_combo)

        # 持续时间：数字输入 + 1/3/5 天快捷按钮
        self.duration_spin = QSpinBox()
        self.duration_spin.setObjectName("taskDurationInput")
        self.duration_spin.setRange(1, 3650)

        duration_row = QHBoxLayout()
        duration_row.addWidget(self.duration_spin)
        for days in (1, 3, 5):
            btn = QPushButton(f"{days} 天")
            btn.clicked.connect(
                lambda _=False, n=days: self.duration_spin.setValue(n)
            )
            duration_row.addWidget(btn)
        duration_row.addStretch(1)
        form.addRow(self.label("持续时间"), duration_row)

        self.due_edit = QDateEdit()
        self.due_edit.setObjectName("taskDueDateInput")
        self.due_edit.setCalendarPopup(True)
        self.due_edit.setDisplayFormat("yyyy-MM-dd")
        self.due_edit.setMinimumDate(
            QDate(self._start.year, self._start.month, self._start.day)
        )
        self.due_edit.setCalendarWidget(TaskCalendar())
        form.addRow(self.label("到期日期"), self.due_edit)

        layout.addLayout(form)

        # 信号连接放在控件就绪之后，避免初始化时互相触发
        self.duration_spin.valueChanged.connect(self._on_duration_changed)
        self.due_edit.dateChanged.connect(self._on_due_changed)

        layout.addWidget(self.action_buttons("确定", self._on_accept))

    def _load_task(self, task: Task) -> None:
        self.name_edit.setText(task.name)
        index = self.category_combo.findData(task.category_id)
        if index >= 0:
            self.category_combo.setCurrentIndex(index)
        due = date.fromisoformat(task.due_date)
        self.due_edit.setDate(QDate(due.year, due.month, due.day))

    def _on_duration_changed(self, days: int) -> None:
        """改持续时间 → 同步到期日期（到期 = 开始 + 天数 - 1）。"""
        due = self._start + timedelta(days=days - 1)
        self.due_edit.blockSignals(True)
        self.due_edit.setDate(QDate(due.year, due.month, due.day))
        self.due_edit.blockSignals(False)

    def _on_due_changed(self, qdate: QDate) -> None:
        """改到期日期 → 反推持续时间。"""
        due = date(qdate.year(), qdate.month(), qdate.day())
        days = (due - self._start).days + 1
        self.duration_spin.blockSignals(True)
        self.duration_spin.setValue(max(1, days))
        self.duration_spin.blockSignals(False)

    def _on_accept(self) -> None:
        if not self.name_edit.text().strip():
            QMessageBox.warning(self, "提示", "请填写事项名称")
            return
        self.accept()

    def result_fields(self) -> dict:
        """返回对话框中的字段值。"""
        qdate = self.due_edit.date()
        return {
            "name": self.name_edit.text().strip(),
            "category_id": self.category_combo.currentData(),
            "start_date": self._start.isoformat(),
            "due_date": date(qdate.year(), qdate.month(), qdate.day()).isoformat(),
        }
