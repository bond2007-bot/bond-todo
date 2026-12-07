"""背景设置对话框，保存前的修改只作用于预览。"""

from dataclasses import replace

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QPixmap
from PySide6.QtWidgets import (
    QCheckBox, QColorDialog, QComboBox,
    QFileDialog, QFormLayout, QHBoxLayout, QMessageBox,
    QPushButton, QSpinBox, QVBoxLayout,
)

from ui.background import MODES, BackgroundOptions, BackgroundSurface, read_background
from ui.feature_dialog import FeatureDialog


class BackgroundSettingsDialog(FeatureDialog):
    def __init__(self, options: BackgroundOptions, image: QPixmap,
                 window_size: QSize, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("背景设置")
        self.options = replace(options)
        root = QVBoxLayout(self)
        files = QHBoxLayout()
        choose = QPushButton("导入图片")
        choose.clicked.connect(self._choose_image)
        self.remove = QPushButton("恢复默认背景")
        self.remove.clicked.connect(self._remove_image)
        files.addWidget(choose)
        files.addWidget(self.remove)
        files.addStretch()
        root.addLayout(files)

        form = QFormLayout()
        self.mode = QComboBox()
        for label, value in MODES:
            self.mode.addItem(label, value)
        self.mode.setCurrentIndex(self.mode.findData(self.options.mode))
        form.addRow(self.label("填充模式"), self.mode)
        self.fallback = QPushButton(self.options.fallback.upper())
        self.fallback.clicked.connect(self._choose_color)
        form.addRow(self.label("兜底颜色"), self.fallback)
        self.blur = QCheckBox()
        self.blur.setChecked(self.options.blur)
        form.addRow(self.label("背景模糊"), self.blur)
        self.overlay = QSpinBox()
        self.overlay.setRange(0, 75)
        self.overlay.setSuffix("%")
        self.overlay.setValue(self.options.overlay)
        form.addRow(self.label("深色遮罩"), self.overlay)
        root.addLayout(form)

        self.hint = self.label("")
        self.hint.setWordWrap(True)
        root.addWidget(self.hint)
        self.preview = BackgroundSurface(self.options, image, draggable=True)
        size = window_size.scaled(QSize(400, 300), Qt.AspectRatioMode.KeepAspectRatio)
        self.preview.setFixedSize(size.expandedTo(QSize(70, 70)))
        root.addWidget(self.preview, alignment=Qt.AlignmentFlag.AlignHCenter)
        root.addWidget(self.action_buttons("保存"))
        self.mode.currentIndexChanged.connect(self._sync_preview)
        self.blur.toggled.connect(self._sync_preview)
        self.overlay.valueChanged.connect(self._sync_preview)
        self._sync_preview()

    def _sync_preview(self) -> None:
        self.options.mode = self.mode.currentData()
        self.options.blur = self.blur.isChecked()
        self.options.overlay = self.overlay.value()
        self.remove.setEnabled(bool(self.options.path))
        hints = {
            "cover": "拖动预览图，调整铺满时的裁剪位置。",
            "contain": "图片完整显示，留白使用兜底颜色。",
            "repeat": "按原图大小重复平铺。",
            "fill": "图片会随窗口拉伸，可能变形。",
        }
        self.hint.setText(hints[self.options.mode] if not self.preview.image.isNull()
                          else "请导入图片。" if not self.options.path
                          else "找不到背景图片或文件无法读取，请重新导入。")
        self.preview.sync_options()

    def _choose_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "导入背景图片", "",
            "图片 (*.jpg *.jpeg *.png *.webp *.bmp *.gif *.tif *.tiff);;所有文件 (*)",
        )
        if not path:
            return
        image = read_background(path)
        if image.isNull():
            QMessageBox.warning(self, "无法导入", "无法读取这张图片，请选择其他文件。")
            return
        self.options.path = path
        self.options.offset_x = self.options.offset_y = 0.0
        self.preview.set_picture(image)
        self._sync_preview()

    def _remove_image(self) -> None:
        defaults = BackgroundOptions()
        self.options.path = ""
        self.options.offset_x = self.options.offset_y = 0.0
        self.options.fallback = defaults.fallback
        self.preview.set_picture(QPixmap())
        self.fallback.setText(defaults.fallback)
        self.mode.setCurrentIndex(0)
        self.blur.setChecked(defaults.blur)
        self.overlay.setValue(defaults.overlay)
        self._sync_preview()

    def _choose_color(self) -> None:
        color = QColorDialog.getColor(QColor(self.options.fallback), self, "选择兜底颜色")
        if color.isValid():
            self.options.fallback = color.name()
            self.fallback.setText(color.name().upper())
            self.preview.update()
