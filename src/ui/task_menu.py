"""在点击点展开的原生事项菜单。"""

from PySide6.QtCore import QEasingCurve, QPoint, QRectF, Qt, QVariantAnimation
from PySide6.QtGui import QGuiApplication, QPainter, QPixmap
from PySide6.QtWidgets import QMenu, QStyle, QStyleOption, QStyleOptionMenuItem

from ui.completion_motion import motion_allowed


class TaskContextMenu(QMenu):
    def __init__(self, parent) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._anchor = QPoint()
        self._fraction = 1.0
        self._snapshot = QPixmap()
        self._reveal = QVariantAnimation(self)
        self._reveal.setDuration(195)
        self._reveal.setStartValue(0.0)
        self._reveal.setEndValue(1.0)
        self._reveal.setEasingCurve(QEasingCurve.Type.OutQuad)
        self._reveal.valueChanged.connect(self._show_fraction)
        self._reveal.finished.connect(self._finish_reveal)

    def popup_at(self, clicked: QPoint) -> None:
        screen = QGuiApplication.screenAt(clicked) or self.screen()
        available = screen.availableGeometry()
        size = self.sizeHint()
        # 优先向右下展开，空间不足时以点击处为反向边缘。
        x = clicked.x()
        y = clicked.y()
        if x + size.width() > available.right() + 1:
            x -= size.width() - 1
        if y + size.height() > available.bottom() + 1:
            y -= size.height() - 1
        position = QPoint(max(available.left(), x), max(available.top(), y))
        if not motion_allowed():
            self.popup(position)
            return
        self.resize(size)
        self._anchor = clicked - position
        self._fraction = 0.0
        self.popup(position)
        self._anchor = self.mapFromGlobal(clicked)
        self._capture_menu()
        self._reveal.start()

    def _show_fraction(self, fraction: float) -> None:
        self._fraction = fraction
        self.update()

    def _reveal_rect(self) -> QRectF:
        x = max(0, min(self.width() - 1, self._anchor.x()))
        y = max(0, min(self.height() - 1, self._anchor.y()))
        return QRectF(x * (1 - self._fraction), y * (1 - self._fraction),
                      self.width() * self._fraction, self.height() * self._fraction)

    def _paint_menu(self, painter: QPainter) -> None:
        panel = QStyleOption()
        panel.initFrom(self)
        self.style().drawPrimitive(QStyle.PrimitiveElement.PE_PanelMenu, panel, painter, self)
        for action in self.actions():
            item = QStyleOptionMenuItem()
            self.initStyleOption(item, action)
            item.rect = self.actionGeometry(action)
            self.style().drawControl(QStyle.ControlElement.CE_MenuItem, item, painter, self)

    def _capture_menu(self) -> None:
        # 菜单只栅格化一次。动画帧只改变软件绘制的裁剪区。
        ratio = self.devicePixelRatioF()
        self._snapshot = QPixmap(self.size() * ratio)
        self._snapshot.setDevicePixelRatio(ratio)
        self._snapshot.fill(Qt.GlobalColor.transparent)
        with QPainter(self._snapshot) as painter:
            self._paint_menu(painter)

    def paintEvent(self, event) -> None:
        with QPainter(self) as painter:
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
            painter.fillRect(event.rect(), Qt.GlobalColor.transparent)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
            if self._fraction >= 1.0:
                self._paint_menu(painter)
            elif not self._snapshot.isNull():
                painter.setClipRect(self._reveal_rect())
                painter.drawPixmap(0, 0, self._snapshot)

    def _finish_reveal(self) -> None:
        self._fraction = 1.0
        self._snapshot = QPixmap()
        self.update()

    def hideEvent(self, event) -> None:
        self._reveal.stop()
        self._finish_reveal()
        super().hideEvent(event)
