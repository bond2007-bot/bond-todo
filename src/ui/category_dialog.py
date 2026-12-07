"""分类管理对话框。"""
from __future__ import annotations

from dataclasses import replace

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QColorDialog,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QInputDialog,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from models import Category
from ui.category_badge import CategoryBadge


class CategoryDialog(QDialog):
    """管理分类：添加 / 重命名 / 删除（内置分类不可删除）。

    在副本上操作，用户点「完成」后才由调用方保存。
    """

    def __init__(self, categories: list[Category], parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("管理分类")
        self.setMinimumSize(320, 360)

        self._categories = [replace(c) for c in categories]

        self._build_ui()
        self._refresh_list()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget)

        btn_row = QHBoxLayout()
        self.add_btn = QPushButton("添加")
        self.rename_btn = QPushButton("重命名")
        self.color_btn = QPushButton("更改颜色")
        self.color_btn.setEnabled(False)
        self.delete_btn = QPushButton("删除")
        self.add_btn.clicked.connect(self._add)
        self.rename_btn.clicked.connect(self._rename)
        self.color_btn.clicked.connect(self._change_color)
        self.list_widget.currentItemChanged.connect(
            lambda current, previous: self.color_btn.setEnabled(current is not None)
        )
        self.delete_btn.clicked.connect(self._delete)
        btn_row.addWidget(self.add_btn)
        btn_row.addWidget(self.rename_btn)
        btn_row.addWidget(self.color_btn)
        btn_row.addWidget(self.delete_btn)
        layout.addLayout(btn_row)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("完成")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _refresh_list(self) -> None:
        selected = self._current()
        self.list_widget.clear()
        for c in self._categories:
            label = f"{c.name}" + ("（内置）" if c.builtin else "")
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, c.id)
            row = QWidget()
            layout = QHBoxLayout(row)
            layout.setContentsMargins(6, 3, 6, 3)
            layout.addWidget(CategoryBadge(label, c.badge_color))
            layout.addStretch()
            item.setSizeHint(row.sizeHint())
            self.list_widget.addItem(item)
            self.list_widget.setItemWidget(item, row)
            if c is selected:
                self.list_widget.setCurrentItem(item)

    def _current(self) -> Category | None:
        item = self.list_widget.currentItem()
        if item is None:
            return None
        cid = item.data(Qt.ItemDataRole.UserRole)
        return next((c for c in self._categories if c.id == cid), None)

    def _add(self) -> None:
        name, ok = QInputDialog.getText(self, "添加分类", "分类名称：")
        if not (ok and name.strip()):
            return
        name = name.strip()
        if any(c.name == name for c in self._categories):
            QMessageBox.warning(self, "提示", "该分类已存在")
            return
        self._categories.append(
            Category(name=name, builtin=False, order=len(self._categories))
        )
        self._refresh_list()
        self.list_widget.setCurrentRow(self.list_widget.count() - 1)

    def _change_color(self) -> None:
        category = self._current()
        if category is None:
            return
        color = QColorDialog.getColor(QColor(category.badge_color), self, "选择分类底色")
        if not color.isValid():
            return
        # 检查白字与自选底色的对比度。
        channels = (color.redF(), color.greenF(), color.blueF())
        linear = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
                  for c in channels]
        luminance = sum(c * weight for c, weight in zip(linear, (.2126, .7152, .0722)))
        if 1.05 / (luminance + .05) < 4.5:
            QMessageBox.information(self, "底色过浅", "请选择更深的底色，让白字清晰可读。")
            return
        category.color = color.name()
        self._refresh_list()

    def _rename(self) -> None:
        c = self._current()
        if c is None:
            return
        name, ok = QInputDialog.getText(
            self, "重命名分类", "分类名称：", text=c.name
        )
        if not (ok and name.strip()):
            return
        name = name.strip()
        if name != c.name and any(
            x.name == name for x in self._categories if x.id != c.id
        ):
            QMessageBox.warning(self, "提示", "该名称已存在")
            return
        c.name = name
        self._refresh_list()

    def _delete(self) -> None:
        c = self._current()
        if c is None:
            return
        if c.builtin:
            QMessageBox.information(self, "提示", "内置分类不可删除")
            return
        ret = QMessageBox.question(
            self,
            "删除分类",
            f"确定删除分类「{c.name}」吗？该分类下的事项将变为未分类。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if ret == QMessageBox.StandardButton.Yes:
            self._categories.remove(c)
            self._refresh_list()

    def result_categories(self) -> list[Category]:
        return self._categories
