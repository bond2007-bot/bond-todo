"""小功能窗口的通用外观与操作按钮。"""

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel

from ui import theme


class FeatureDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("featureDialog")

    @staticmethod
    def label(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("featureLabel")
        return label

    def action_buttons(self, caption: str, accept=None) -> QDialogButtonBox:
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok |
                                   QDialogButtonBox.StandardButton.Cancel)
        primary = buttons.button(QDialogButtonBox.StandardButton.Ok)
        primary.setText(caption)
        primary.setObjectName("featurePrimaryButton")
        # 主按钮使用局部样式，覆盖原生默认按钮的底色。
        primary.setStyleSheet(theme.feature_primary_stylesheet())
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")
        buttons.accepted.connect(accept if accept is not None else self.accept)
        buttons.rejected.connect(self.reject)
        return buttons
