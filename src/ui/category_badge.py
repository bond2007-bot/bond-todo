"""事项行和分类管理共用的胶囊标签。"""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QLabel, QSizePolicy


class CategoryBadge(QLabel):
    def __init__(self, text: str, color: str) -> None:
        super().__init__(text)
        self._color = QColor(color)
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setContentsMargins(9, 3, 9, 3)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setStyleSheet("color: #FFFFFF; background: transparent;")

    def paintEvent(self, event) -> None:
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(self._color)
            radius = self.height() / 2
            painter.drawRoundedRect(QRectF(self.rect()), radius, radius)
        super().paintEvent(event)
