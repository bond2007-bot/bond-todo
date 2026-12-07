"""事项列表视图。

用 QScrollArea + 行控件渲染事项，通过信号把用户操作交给主窗口处理。
样式由应用级 QSS 提供，本模块只负责设置 objectName / 动态属性。
"""
from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QSignalBlocker, QRect, QRectF, Qt, Signal, QVariantAnimation
from PySide6.QtGui import QColor, QPainter, QPainterPath
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

import logic
from models import Category, Task
from ui import icons, theme
from ui import completion_motion as motion
from ui.category_badge import CategoryBadge
from ui.task_menu import TaskContextMenu


class _HoverRow(QWidget):
    hover_changed = Signal(bool)
    context_requested = Signal(object)

    def contextMenuEvent(self, event) -> None:
        event.accept()
        self.context_requested.emit(event.globalPos())

    def enterEvent(self, event) -> None:
        super().enterEvent(event)
        self.hover_changed.emit(True)

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        self.hover_changed.emit(False)


class _HoverPreview(QWidget):
    """只负责绘制悬停卡片，鼠标仍由下方原控件接收。"""

    def __init__(self, parent) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.row = None
        self.growth = 0.0

    def paintEvent(self, event) -> None:
        if self.row is None:
            return
        pixmap = self.row.grab()
        bounds = QRectF(QRect(self.row.mapTo(self.parentWidget(), self.row.rect().topLeft()),
                              self.row.size()))
        background = bounds.adjusted(0, -self.growth, 0, self.growth)
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            # 只扩展底板，原行内容按原始尺寸覆盖在中间。
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(theme.COLOR_HOVER))
            painter.drawRoundedRect(background, 8, 8)
            content = QPainterPath()
            content.addRoundedRect(bounds, 8, 8)
            painter.setClipPath(content)
            painter.drawPixmap(bounds, pixmap, QRectF(pixmap.rect()))


class TaskListWidget(QScrollArea):
    """可滚动的事项列表。"""

    task_toggled = Signal(object, bool)  # (Task, 是否完成)
    edit_requested = Signal(object)      # Task
    delete_requested = Signal(object)    # Task
    pin_requested = Signal(object)       # Task

    def __init__(self, parent: QWidget | None = None, *, background=None) -> None:
        super().__init__(parent)
        self._background = background
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.viewport().setObjectName("taskListViewport")
        self.viewport().setAutoFillBackground(False)
        self.viewport().setAttribute(Qt.WidgetAttribute.WA_StyledBackground)

        self._container = QWidget()
        self._container.setObjectName("listContainer")
        self._container.setAutoFillBackground(False)
        self._container.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._layout = QVBoxLayout(self._container)
        self._layout.setContentsMargins(6, 2, 6, 6)
        self._layout.setSpacing(6)
        self._layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.setWidget(self._container)

        self._tasks: list[Task] = []
        self._category_map: dict[str, Category] = {}
        self._rows: dict[str, QWidget] = {}
        self._overlay: motion.CardOverlay | None = None
        self._clock = QVariantAnimation(self)
        self._clock.valueChanged.connect(self._advance_completion)
        self._clock.finished.connect(self._finish_completion)
        self._hover = _HoverPreview(self.viewport())
        self._hover.hide()
        self._hover_clock = QVariantAnimation(self)
        self._hover_clock.setDuration(120)
        self._hover_clock.setStartValue(0.0)
        self._hover_clock.setEndValue(8.0)
        self._hover_clock.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._hover_clock.valueChanged.connect(self._grow_hover)
        for bar in (self.verticalScrollBar(), self.horizontalScrollBar()):
            bar.valueChanged.connect(self._finish_completion)
            bar.valueChanged.connect(self._clear_hover)

    def _grow_hover(self, growth: float) -> None:
        self._hover.growth = growth
        self._hover.update()

    def _row_hovered(self, row: QWidget, hovered: bool) -> None:
        if not hovered:
            if self._hover.row is row:
                self._clear_hover()
            return
        if self._clock.state() == QVariantAnimation.State.Running:
            return
        self._clear_hover()
        self._hover.row = row
        row.setProperty("hovered", True)
        row.style().polish(row)
        self._hover.setGeometry(self.viewport().rect())
        self._hover.show()
        self._hover.raise_()
        if motion.motion_allowed():
            self._hover_clock.start()

    def _clear_hover(self) -> None:
        row = self._hover.row
        self._hover.row = None
        self._hover.hide()
        self._hover_clock.stop()
        self._grow_hover(0)
        if row is not None:
            row.setProperty("hovered", False)
            row.style().polish(row)
            row.update()

    def set_tasks(self, tasks: list[Task], category_map: dict[str, Category],
                  completed_change: Task | None = None) -> None:
        """设置要显示的事项（已排序、已过滤）并刷新。"""
        self._clear_hover()
        interrupted = self._clock.state() == QVariantAnimation.State.Running
        if interrupted:
            self._finish_completion()
        row = self._rows.get(completed_change.id) if completed_change else None
        animate = (row is not None and not interrupted and self.isVisible()
                   and motion.motion_allowed()
                   and self._viewport_rect(row).intersects(self.viewport().rect()))
        self._tasks, self._category_map = tasks, category_map
        if not animate:
            self.refresh()
            return
        self._selected = completed_change.id
        self._completing = completed_change.completed
        self._clock.setDuration(motion.LIFT_START_MS + motion.LIFT_MS + motion.SETTLE_MS)
        self._clock.setStartValue(0.0)
        self._clock.setEndValue(float(self._clock.duration()))
        self._clock.start()

    def _viewport_rect(self, row: QWidget) -> QRect:
        return QRect(row.mapTo(self.viewport(), row.rect().topLeft()), row.size())

    def _advance_completion(self, elapsed: float) -> None:
        if self._clock.state() != QVariantAnimation.State.Running:
            return
        row = self._rows[self._selected]
        if self._overlay is None:
            check = row.findChild(motion.CompletionCheck)
            title = row.findChild(motion.TaskTitle)
            tick = motion.progress(elapsed, 20, motion.CHECK_MS - 20)
            ink = motion.progress(elapsed, motion.INK_START_MS, motion.INK_MS)
            check.amount = tick if self._completing else 1 - tick
            check.press = 1 - abs(2 * motion.progress(elapsed, 0, motion.CHECK_MS) - 1)
            title.amount = ink if self._completing else 1 - ink
            check.update()
            title.update()
            if ink < 1:
                return
            self._build_completion_overlay()
        lift = motion.progress(elapsed, motion.LIFT_START_MS, motion.LIFT_MS)
        move = motion.progress(elapsed, motion.LIFT_START_MS + motion.LIFT_MS,
                               motion.SETTLE_MS)
        self._overlay.position = motion.EASE.valueForProgress(move)
        self._overlay.lift = motion.OUT.valueForProgress(lift) * (
            1 - motion.OUT.valueForProgress(max(0, (move - .74) / .26))
        )
        self._overlay.update()

    def _build_completion_overlay(self) -> None:
        # 记录旧位置，按最终顺序计算新位置，再从旧坐标绘制。
        previous = {key: self._viewport_rect(row) for key, row in self._rows.items()}
        view = self.viewport()
        with QSignalBlocker(self.verticalScrollBar()), QSignalBlocker(self.horizontalScrollBar()):
            self.refresh()
            self._layout.activate()
        order = [key for key in self._rows if key != self._selected]
        order.append(self._selected)
        cards = []
        for key in order:
            row = self._rows[key]
            end = self._viewport_rect(row)
            start = previous.get(key, end)
            if start.united(end).intersects(view.rect()):
                cards.append((key, row.grab(), start, end))
        self._overlay = motion.CardOverlay(view, cards, self._selected, self._background)
        self._overlay.card_clicked.connect(self._click_during_settle)
        self._overlay.card_context_requested.connect(self._context_during_settle)
        self._overlay.show()
        self._overlay.raise_()

    def _click_during_settle(self, task_id, point) -> None:
        # 使用浮层上的行身份命中，避免误点到已重排的底层事项。
        row = self._rows[task_id]
        control = row.childAt(point.toPoint())
        self._finish_completion()
        if isinstance(control, motion.CompletionCheck):
            control.click()

    def _context_during_settle(self, task_id: str, position) -> None:
        self._finish_completion()
        task = next((task for task in self._tasks if task.id == task_id), None)
        if task is not None:
            self._show_task_menu(task, position)

    def _finish_completion(self) -> None:
        if self._overlay is not None:
            self._clock.stop()
            self._overlay.hide()
            self._overlay.deleteLater()
            self._overlay = None
        elif hasattr(self, "_selected"):
            self._clock.stop()
            self.refresh()
        if hasattr(self, "_selected"):
            del self._selected

    def resizeEvent(self, event) -> None:
        if hasattr(self, "_hover"):
            self._clear_hover()
            self._finish_completion()
        super().resizeEvent(event)

    def refresh(self) -> None:
        """重建列表行。"""
        self._clear_hover()
        self._rows.clear()
        while self._layout.count():
            item = self._layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()

        if not self._tasks:
            empty = QLabel("暂无事项，点击「＋ 添加」创建")
            empty.setObjectName("emptyLabel")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            empty.setMinimumHeight(120)
            if self._background is not None and not self._background.image.isNull():
                empty.setProperty("overImage", True)
            self._layout.addWidget(empty)
            self._layout.addStretch(1)
            return

        for task in self._tasks:
            row = self._build_row(task)
            self._rows[task.id] = row
            self._layout.addWidget(row)
            # 重排当帧即渲染快照，不能等待布局延后显示新行。
            row.show()
        self._layout.addStretch(1)

    def _build_row(self, task: Task) -> QWidget:
        row = _HoverRow()
        row.setObjectName("taskRow")
        row.setProperty("pinned", task.pinned)
        row.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        row.hover_changed.connect(lambda hovered: self._row_hovered(row, hovered))
        row.context_requested.connect(lambda position: self._show_task_menu(task, position))

        layout = QHBoxLayout(row)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(8)

        # 完成勾选框
        checkbox = motion.CompletionCheck()
        checkbox.setAccessibleName(task.name)
        checkbox.setChecked(task.completed)
        checkbox.preview_changed.connect(self._hover.update)
        checkbox.toggled.connect(
            lambda checked, t=task: self.task_toggled.emit(t, checked)
        )
        layout.addWidget(checkbox)

        # 名称（完成态：灰色 + 删除线）
        name = motion.TaskTitle(task.name, task.completed)
        layout.addWidget(name, 1)

        # 分类标签
        category = self._category_map.get(task.category_id)
        badge = CategoryBadge(category.name if category else "未分类",
                              category.badge_color if category else "#556572")
        layout.addWidget(badge, alignment=Qt.AlignmentFlag.AlignVCenter)

        # 剩余时间（过期标红）
        remain = QLabel(logic.remain_text(task))
        remain.setObjectName("taskRemain")
        remain.setProperty(
            "overdue", not task.completed and task.remaining_days() < 0
        )
        layout.addWidget(remain)

        return row

    def _show_task_menu(self, task: Task, position) -> None:
        self._finish_completion()
        self._clear_hover()
        menu = TaskContextMenu(self)
        menu.aboutToHide.connect(menu.deleteLater)

        pin_action = menu.addAction("取消置顶" if task.pinned else "置顶")
        pin_action.setIcon(icons.make_arrow_icon())
        pin_action.triggered.connect(
            lambda _=False, t=task: self.pin_requested.emit(t)
        )

        edit_action = menu.addAction("编辑")
        edit_action.setIcon(icons.make_notepad_icon())
        edit_action.triggered.connect(
            lambda _=False, t=task: self.edit_requested.emit(t)
        )

        # 删除：红色垃圾桶图标
        delete_action = menu.addAction("删除")
        delete_action.setIcon(icons.make_trash_icon())
        delete_action.triggered.connect(
            lambda _=False, t=task: self.delete_requested.emit(t)
        )

        menu.popup_at(position)
