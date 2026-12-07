"""界面图标（程序绘制）。

提供标题栏图钉、事项菜单（箭头 / 记事本 / 垃圾桶）等简单图标。
"""
from __future__ import annotations

from math import cos, radians, sin

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap,
)

from ui import theme

DELETE_RED = "#9E0E10"


def _new_pixmap(size: int) -> tuple[QPixmap, QPainter]:
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    return pixmap, painter


def make_gear_icon(size: int = 20) -> QIcon:
    """八齿线描设置图标。"""
    pixmap, painter = _new_pixmap(size * 2)
    painter.scale(size * 2 / 24, size * 2 / 24)
    pen = QPen(QColor("#171717"), 1.45)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    outline = QPainterPath()
    for tooth in range(8):
        for step, (offset, radius) in enumerate(
            ((-22.5, 8.6), (-13, 8.6), (-9, 10.8), (9, 10.8), (13, 8.6))
        ):
            angle = radians(tooth * 45 + offset - 90)
            point = QPointF(12 + cos(angle) * radius, 12 + sin(angle) * radius)
            if tooth == 0 and step == 0:
                outline.moveTo(point)
            else:
                outline.lineTo(point)
    outline.closeSubpath()
    painter.drawPath(outline)
    painter.drawEllipse(QPointF(12, 12), 4.15, 4.15)
    painter.end()
    pixmap.setDevicePixelRatio(2)
    return QIcon(pixmap)


def make_pin_icon(on_top: bool, size: int = 16, color: str = theme.COLOR_TEXT) -> QIcon:
    """图钉图标：on_top 为正放（尖朝下），否则倾斜 35°。"""
    pixmap, painter = _new_pixmap(size)
    painter.translate(size / 2, size / 2)
    painter.rotate(0 if on_top else 35)
    painter.scale(size / 16, size / 16)
    painter.setPen(QPen(QColor(color), 1.2))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    # 圆角钉帽、收腰钉身、弧形底座和细针。
    painter.drawRoundedRect(QRectF(-3.7, -6.5, 7.4, 1.7), .8, .8)
    painter.drawLine(QPointF(-2.7, -4.8), QPointF(-3, .8))
    painter.drawLine(QPointF(2.7, -4.8), QPointF(3, .8))
    base = QPainterPath(QPointF(-3, .8))
    base.lineTo(3, .8)
    base.cubicTo(4.3, .8, 5, 2.1, 4.7, 3.0)
    base.lineTo(-4.7, 3.0)
    base.cubicTo(-5, 2.1, -4.3, .8, -3, .8)
    painter.drawPath(base)
    painter.drawLine(QPointF(0, 3), QPointF(0, 6.9))
    painter.end()
    return QIcon(pixmap)


def make_arrow_icon(size: int = 16, color: str = theme.COLOR_TEXT) -> QIcon:
    """向上箭头图标（用于事项置顶）。"""
    pixmap, painter = _new_pixmap(size)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(color))
    head = QPainterPath()
    head.moveTo(size * 0.28, size * 0.42)
    head.lineTo(size * 0.72, size * 0.42)
    head.lineTo(size * 0.50, size * 0.08)
    head.closeSubpath()
    painter.drawPath(head)
    painter.drawRect(QRectF(size * 0.42, size * 0.42, size * 0.16, size * 0.48))
    painter.end()
    return QIcon(pixmap)


def make_notepad_icon(size: int = 16, color: str = theme.COLOR_TEXT) -> QIcon:
    """记事本图标（用于编辑）。"""
    pixmap, painter = _new_pixmap(size)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(color))
    painter.drawRoundedRect(
        QRectF(size * 0.22, size * 0.08, size * 0.56, size * 0.84),
        size * 0.08, size * 0.08,
    )
    painter.setPen(QPen(QColor("#FFFFFF"), max(1, size * 0.05)))
    for i in range(3):
        y = size * (0.30 + 0.16 * i)
        painter.drawLine(QPointF(size * 0.32, y), QPointF(size * 0.68, y))
    painter.end()
    return QIcon(pixmap)


def make_trash_icon(size: int = 16, color: str = DELETE_RED) -> QIcon:
    """垃圾桶图标（默认红色）。"""
    pixmap, painter = _new_pixmap(size)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(color))
    # 提手
    painter.drawRect(QRectF(size * 0.40, size * 0.10, size * 0.20, size * 0.08))
    # 盖子
    painter.drawRoundedRect(
        QRectF(size * 0.20, size * 0.20, size * 0.60, size * 0.10),
        size * 0.04, size * 0.04,
    )
    # 桶身（梯形）
    body = QPainterPath()
    body.moveTo(size * 0.26, size * 0.32)
    body.lineTo(size * 0.74, size * 0.32)
    body.lineTo(size * 0.66, size * 0.90)
    body.lineTo(size * 0.34, size * 0.90)
    body.closeSubpath()
    painter.drawPath(body)
    # 中间竖线
    painter.setPen(QPen(QColor("#FFFFFF"), max(1, size * 0.05)))
    painter.drawLine(QPointF(size * 0.50, size * 0.40), QPointF(size * 0.50, size * 0.82))
    painter.end()
    return QIcon(pixmap)
