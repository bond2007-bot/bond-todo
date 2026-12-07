"""独立背景画布，缩放时直接绘制缓存中的图片。"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QImageReader, QPainter, QPixmap
from PySide6.QtWidgets import QGraphicsBlurEffect, QGraphicsPixmapItem, QGraphicsScene, QWidget

from ui import theme

MODES = (
    ("铺满", "cover"), ("完整显示", "contain"),
    ("平铺", "repeat"), ("拉伸填充（会变形）", "fill"),
)


def _bounded(value, low, high, default):
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    return max(low, min(high, number)) if isfinite(number) else default


@dataclass
class BackgroundOptions:
    path: str = ""
    mode: str = "cover"
    offset_x: float = 0.0
    offset_y: float = 0.0
    fallback: str = theme.COLOR_BG
    blur: bool = False
    overlay: int = 15

    @classmethod
    def from_dict(cls, data) -> BackgroundOptions:
        if not isinstance(data, dict):
            return cls()
        mode = data.get("mode")
        color = QColor(str(data.get("fallback", "")))
        return cls(
            path=str(data.get("path") or ""),
            mode=mode if mode in dict(MODES).values() else "cover",
            offset_x=_bounded(data.get("offset_x"), -1, 1, 0),
            offset_y=_bounded(data.get("offset_y"), -1, 1, 0),
            fallback=color.name() if color.isValid() else theme.COLOR_BG,
            blur=data.get("blur") is True,
            overlay=int(_bounded(data.get("overlay"), 0, 75, 15)),
        )


def read_background(path: str) -> QPixmap:
    if not path:
        return QPixmap()
    reader = QImageReader(path)
    reader.setAutoTransform(True)
    image = reader.read()
    return QPixmap.fromImage(image)


def _blur_picture(original: QPixmap) -> QPixmap:
    # 模糊预先计算一次。缩放窗口时不重复应用滤镜。
    image = original
    if max(original.width(), original.height()) > 1440:
        image = original.scaled(1440, 1440, Qt.AspectRatioMode.KeepAspectRatio,
                                Qt.TransformationMode.SmoothTransformation)
    effect = QGraphicsBlurEffect()
    effect.setBlurRadius(12)
    effect.setBlurHints(QGraphicsBlurEffect.BlurHint.QualityHint)
    scene = QGraphicsScene()
    item = QGraphicsPixmapItem(image)
    item.setGraphicsEffect(effect)
    scene.addItem(item)
    result = QImage(image.size(), QImage.Format.Format_ARGB32_Premultiplied)
    result.fill(Qt.GlobalColor.transparent)
    with QPainter(result) as painter:
        scene.render(painter, QRectF(result.rect()), QRectF(image.rect()))
    return QPixmap.fromImage(result)


class BackgroundSurface(QWidget):
    def __init__(self, options: BackgroundOptions, image: QPixmap,
                 *, draggable: bool = False) -> None:
        super().__init__()
        self.options = options
        self.image = image
        self.draggable = draggable
        self._blurred = QPixmap()
        self._drag_at: QPointF | None = None
        self.sync_options()

    def set_picture(self, image: QPixmap) -> None:
        self.image = image
        self._blurred = QPixmap()
        self.sync_options()

    def sync_options(self) -> None:
        if self.options.blur and not self.image.isNull() and self._blurred.isNull():
            self._blurred = _blur_picture(self.image)
        can_drag = self.draggable and self.options.mode == "cover" and not self.image.isNull()
        self.setCursor(Qt.CursorShape.OpenHandCursor if can_drag else Qt.CursorShape.ArrowCursor)
        self.update()

    def image_bounds(self) -> QRectF:
        bounds = QRectF(self.rect())
        if bounds.isEmpty() or self.image.isNull() or self.options.mode in ("fill", "repeat"):
            return bounds
        width, height = self.image.width(), self.image.height()
        scale_for_mode = max if self.options.mode == "cover" else min
        scale = scale_for_mode(bounds.width() / width, bounds.height() / height)
        dx = (bounds.width() - width * scale) / 2
        dy = (bounds.height() - height * scale) / 2
        if self.options.mode == "cover":
            dx *= 1 - self.options.offset_x
            dy *= 1 - self.options.offset_y
        return QRectF(dx, dy, width * scale, height * scale)

    def draw_background(self, painter: QPainter) -> None:
        bounds = QRectF(self.rect())
        painter.fillRect(bounds, QColor(self.options.fallback))
        if self.image.isNull() or bounds.isEmpty():
            return
        painter.save()
        painter.setClipRect(bounds, Qt.ClipOperation.IntersectClip)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        image = self._blurred if self.options.blur else self.image
        if self.options.mode == "repeat":
            # 模糊缓存的分辨率可能不同，平铺周期始终取原图尺寸。
            painter.scale(self.image.width() / image.width(),
                          self.image.height() / image.height())
            tiled = QRectF(0, 0, bounds.width() * image.width() / self.image.width(),
                           bounds.height() * image.height() / self.image.height())
            painter.drawTiledPixmap(tiled, image, QPointF())
            painter.restore()
        else:
            painter.drawPixmap(self.image_bounds(), image, QRectF(image.rect()))
            painter.restore()
        if self.options.overlay:
            mask = bounds if self.options.mode != "contain" else self.image_bounds()
            painter.fillRect(mask, QColor(0, 0, 0, round(self.options.overlay * 2.55)))

    def paintEvent(self, event) -> None:
        with QPainter(self) as painter:
            self.draw_background(painter)

    def mousePressEvent(self, event) -> None:
        if (event.button() == Qt.MouseButton.LeftButton and self.draggable
                and self.options.mode == "cover" and not self.image.isNull()):
            self._drag_at = event.position()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._drag_at is None:
            return super().mouseMoveEvent(event)
        delta = event.position() - self._drag_at
        self._drag_at = event.position()
        bounds = self.image_bounds()
        overflow_x = (bounds.width() - self.width()) / 2
        overflow_y = (bounds.height() - self.height()) / 2
        if overflow_x > .01:
            self.options.offset_x = _bounded(self.options.offset_x + delta.x() / overflow_x, -1, 1, 0)
        if overflow_y > .01:
            self.options.offset_y = _bounded(self.options.offset_y + delta.y() / overflow_y, -1, 1, 0)
        self.update()

    def mouseReleaseEvent(self, event) -> None:
        if self._drag_at is not None and event.button() == Qt.MouseButton.LeftButton:
            self._drag_at = None
            self.setCursor(Qt.CursorShape.OpenHandCursor)
        else:
            super().mouseReleaseEvent(event)
