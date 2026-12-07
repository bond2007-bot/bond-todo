"""将 assets/face-scarf.svg 生成 Windows 多尺寸图标。"""
from pathlib import Path

from PIL import Image
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

ASSETS = Path(__file__).resolve().parent.parent / "assets"
SIZES = [16, 24, 32, 48, 64, 128, 256]


def main() -> None:
    renderer = QSvgRenderer(str(ASSETS / "face-scarf.svg"))
    if not renderer.isValid():
        raise ValueError("无法读取应用图标 SVG")
    size = max(SIZES)
    view = renderer.viewBoxF()
    scale = size / max(view.width(), view.height())
    width, height = view.width() * scale, view.height() * scale
    target = QRectF((size - width) / 2, (size - height) / 2, width, height)
    image = QImage(size, size, QImage.Format.Format_RGBA8888)
    image.fill(Qt.GlobalColor.transparent)
    with QPainter(image) as painter:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        renderer.render(painter, target)
    icon = Image.frombytes("RGBA", (size, size), bytes(image.constBits()))
    if icon.getbbox() is None:
        raise ValueError("图标没有可见内容")
    icon.save(ASSETS / "icon.ico", sizes=[(n, n) for n in SIZES])


if __name__ == "__main__":
    main()
