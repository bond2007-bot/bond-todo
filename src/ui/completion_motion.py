"""完成反馈的绘制和统一时序。"""
from __future__ import annotations

import sys
from math import sin

from PySide6.QtCore import QEasingCurve, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QPainter, QPainterPath, QPen, QTextLayout, QTextOption
from PySide6.QtWidgets import QCheckBox, QLabel, QStyle, QStyleOptionButton, QWidget

from ui import theme

CHECK_MS = 150
INK_START_MS = 115
INK_MS = 300
# 浮层在笔迹绘制结束时接管，缩放从零开始以避免切换跳变。
LIFT_START_MS = INK_START_MS + INK_MS
LIFT_MS = 65
SETTLE_MS = 560
LIFT_SCALE = 1.02
EASE = QEasingCurve(QEasingCurve.Type.InOutCubic)
OUT = QEasingCurve(QEasingCurve.Type.OutCubic)


def motion_allowed() -> bool:
    """读取 Windows 的动画效果设置。"""
    if sys.platform != "win32":
        return True
    import ctypes

    enabled = ctypes.c_int()
    ok = ctypes.windll.user32.SystemParametersInfoW(
        0x1042, 0, ctypes.byref(enabled), 0
    )
    return bool(enabled.value) if ok else True


def progress(elapsed: float, start: int, duration: int) -> float:
    return min(1.0, max(0.0, (elapsed - start) / duration))


class CompletionCheck(QCheckBox):
    """保留原复选框的输入和可访问性，过渡中单独绘制勾。"""

    amount: float | None = None
    press = 0.0
    preview_changed = Signal()
    _magnet = QPointF()
    _preview = False

    def __init__(self) -> None:
        super().__init__()
        self.setMouseTracking(True)

    def sizeHint(self):
        size = super().sizeHint()
        size.setWidth(size.width() + 12)
        size.setHeight(size.height() + 8)
        return size

    def minimumSizeHint(self):
        return self.sizeHint()

    def hitButton(self, pos) -> bool:
        return self.rect().contains(pos)

    def _option(self):
        option = QStyleOptionButton()
        self.initStyleOption(option)
        option.rect = option.rect.adjusted(6, 0, -6, 0)
        return option

    def mouseMoveEvent(self, event) -> None:
        if not self.isChecked() and self.amount is None:
            rect = self.style().subElementRect(
                QStyle.SubElement.SE_CheckBoxIndicator, self._option(), self
            )
            delta = event.position() - QRectF(rect).center()
            self._preview = True
            self._magnet = QPointF(max(-3, min(3, delta.x() * .24)),
                                   max(-3, min(3, delta.y() * .24)))
            self.update()
            self.preview_changed.emit()
        super().mouseMoveEvent(event)

    def clear_preview(self) -> None:
        if self._preview:
            self._preview = False
            self._magnet = QPointF()
            self.update()
            self.preview_changed.emit()

    def leaveEvent(self, event) -> None:
        self.clear_preview()
        super().leaveEvent(event)

    def paintEvent(self, event) -> None:
        option = self._option()
        painter = QPainter(self)
        if self.amount is None:
            preview = self._preview and not self.isChecked()
            if preview:
                painter.translate(self._magnet)
                option.state &= ~QStyle.StateFlag.State_Off
                option.state |= QStyle.StateFlag.State_On
                painter.setOpacity(.65)
            self.style().drawControl(QStyle.ControlElement.CE_CheckBox, option, painter, self)
            return
        rect = self.style().subElementRect(QStyle.SubElement.SE_CheckBoxIndicator, option, self)
        option.state &= ~QStyle.StateFlag.State_On
        option.state |= QStyle.StateFlag.State_Off
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        center = QRectF(rect).center()
        painter.translate(center)
        scale = 1 - 0.09 * self.press
        painter.scale(scale, scale)
        painter.translate(-center)
        self.style().drawControl(QStyle.ControlElement.CE_CheckBox, option, painter, self)
        painter.setPen(QPen(QBrush(QColor(theme.COLOR_TEXT)), 1.65,
                            Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        points = [QPointF(rect.x() + rect.width() * x, rect.y() + rect.height() * y)
                  for x, y in ((.22, .51), (.42, .71), (.79, .30))]
        for index, (a, b) in enumerate(zip(points, points[1:])):
            part = min(1, max(0, self.amount * 2 - index))
            if part:
                painter.drawLine(a, a + (b - a) * part)


class TaskTitle(QLabel):
    """按实际排版行手绘笔迹，跨行依阅读顺序划除。"""

    def __init__(self, text: str, done: bool) -> None:
        super().__init__(text)
        self.amount = float(done)
        self.setObjectName("taskName")
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setWordWrap(True)

    def _text_layout(self, width: int):
        lines = []
        height = 0.0
        for paragraph in self.text().split("\n"):
            layout = QTextLayout(paragraph, self.font())
            option = QTextOption()
            option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
            layout.setTextOption(option)
            layout.beginLayout()
            line = layout.createLine()
            while line.isValid():
                line.setLineWidth(max(1, width))
                line.setPosition(QPointF(0, height))
                lines.append((line, layout))
                height += line.height()
                line = layout.createLine()
            layout.endLayout()
            if not paragraph:
                height += self.fontMetrics().height()
        return lines, height

    def heightForWidth(self, width: int) -> int:
        from math import ceil

        return ceil(self._text_layout(width)[1])

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.contentsRect()
        lines, height = self._text_layout(rect.width())
        painter.translate(rect.x(), rect.y() + (rect.height() - height) / 2)
        dark, muted = QColor(theme.COLOR_TEXT), QColor("#63747D")
        weight = self.amount
        color = QColor.fromRgbF(*(a + (b - a) * weight
                                for a, b in zip(dark.getRgbF()[:3], muted.getRgbF()[:3])))
        painter.setPen(color)
        for line, _ in lines:
            line.draw(painter, QPointF())
        remaining = weight * sum(line.naturalTextWidth() for line, _ in lines)
        for line, _ in lines:
            width = line.naturalTextWidth()
            extent = min(width, remaining)
            if extent <= 0:
                break
            y = line.y() + line.ascent() - self.fontMetrics().strikeOutPos()
            previous = QPointF(0, y)
            for offset in range(3, int(extent) + 3, 3):
                x = min(extent, offset)
                point = QPointF(x, y + 0.43 * sin(x / 8))
                painter.setPen(QPen(QBrush(color), 1.35 + .25 * sin(x / 13),
                                    Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                painter.drawLine(previous, point)
                previous = point
            remaining -= width


class CardOverlay(QWidget):
    """在视口上合成位置变化，最后绘制带阴影的浮动行。"""

    card_clicked = Signal(str, QPointF)
    card_context_requested = Signal(str, object)

    def __init__(self, parent: QWidget, cards: list, selected: str, background=None) -> None:
        super().__init__(parent)
        self.cards = cards
        self.selected = selected
        self.background = background
        self.position = self.lift = 0.0
        self.setGeometry(parent.rect())

    def _card_rect(self, task_id: str, start, end) -> QRectF:
        rect = QRectF(start)
        rect.translate((end.x() - start.x()) * self.position,
                       (end.y() - start.y()) * self.position)
        if task_id == self.selected:
            grow = (LIFT_SCALE - 1) * self.lift / 2
            dx, dy = rect.width() * grow, rect.height() * grow
            rect.adjust(-dx, -dy, dx, dy)
        return rect

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            for task_id, _, start, end in reversed(self.cards):
                rect = self._card_rect(task_id, start, end)
                if rect.contains(event.position()):
                    point = event.position() - rect.topLeft()
                    self.card_clicked.emit(task_id, QPointF(
                        point.x() * end.width() / rect.width(),
                        point.y() * end.height() / rect.height(),
                    ))
                    break

    def contextMenuEvent(self, event) -> None:
        for task_id, _, start, end in reversed(self.cards):
            if self._card_rect(task_id, start, end).contains(event.pos()):
                event.accept()
                self.card_context_requested.emit(task_id, event.globalPos())
                return
        super().contextMenuEvent(event)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing
                               | QPainter.RenderHint.SmoothPixmapTransform)
        if self.background is None:
            painter.fillRect(self.rect(), QColor(theme.COLOR_BG))
        else:
            # 浮层与主画布沿用相同坐标，避免完成动效盖掉壁纸。
            painter.save()
            painter.translate(-self.mapTo(self.background, self.rect().topLeft()))
            self.background.draw_background(painter)
            painter.restore()
        for task_id, pixmap, start, end in self.cards:
            rect = self._card_rect(task_id, start, end)
            if task_id == self.selected:
                lift = self.lift
                painter.setPen(Qt.PenStyle.NoPen)
                for spread in (5, 3, 1):
                    painter.setBrush(QColor(43, 58, 66, round(14 * lift)))
                    shadow = rect.adjusted(-spread, -spread + 2, spread, spread + 2)
                    painter.drawRoundedRect(shadow, 8 + spread, 8 + spread)
            clip = QPainterPath()
            clip.addRoundedRect(rect, 8, 8)
            painter.save()
            painter.setClipPath(clip)
            painter.drawPixmap(rect, pixmap, QRectF(pixmap.rect()))
            painter.restore()
