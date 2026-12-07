"""淡蓝主题常量与样式表。

完整规范见 docs/03-design-spec.md。
"""

COLOR_PRIMARY = "#6FB6E0"
COLOR_ACCENT = "#4A90D9"
COLOR_BG = "#F4FAFD"
COLOR_CARD = "#FFFFFF"
COLOR_HOVER = "#EAF5FB"
COLOR_TEXT = "#2B3A42"
COLOR_TEXT_MUTED = "#7A8A92"
COLOR_DONE = "#9AA6AD"
COLOR_OVERDUE = "#E05555"
COLOR_PINNED_BG = "#EAF3FB"
COLOR_CAT_TAG_BG = "#EAF3FB"
COLOR_BORDER = "#D6E4EE"
COLOR_DIALOG_BG = "#1E1E1E"
COLOR_DIALOG_LABEL = "#76A7D6"

FONT_FAMILY = "Microsoft YaHei UI"


def build_stylesheet() -> str:
    """返回应用级 QSS 样式表。"""
    return f"""
* {{
    font-family: "{FONT_FAMILY}";
    font-size: 13px;
    color: {COLOR_TEXT};
}}

QMainWindow, QWidget#central {{
    background: {COLOR_BG};
}}

QScrollArea, #listContainer, #taskListViewport {{
    background: transparent;
    border: none;
}}

QScrollBar:vertical {{
    width: 8px;
    background: transparent;
    margin: 0;
}}
QScrollBar::handle:vertical {{
    background: {COLOR_PRIMARY};
    border-radius: 4px;
    min-height: 24px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}

QLineEdit {{
    background: {COLOR_CARD};
    color: {COLOR_TEXT};
    border: 1px solid {COLOR_BORDER};
    border-radius: 6px;
    padding: 5px 8px;
}}
QLineEdit:focus {{
    border: 1px solid {COLOR_ACCENT};
}}

QDialog#featureDialog {{
    background: {COLOR_DIALOG_BG};
}}
QDialog#featureDialog QSpinBox, QDialog#featureDialog QDateEdit {{
    background-color: {COLOR_CARD};
    color: {COLOR_TEXT};
}}

QComboBox {{
    background: {COLOR_CARD};
    color: {COLOR_TEXT};
    border: 1px solid {COLOR_BORDER};
    border-radius: 6px;
    padding: 4px 8px;
}}
QComboBox:hover {{
    border: 1px solid {COLOR_PRIMARY};
}}
QComboBox::drop-down {{
    border: none;
    width: 18px;
}}
QComboBox QAbstractItemView {{
    background: {COLOR_CARD};
    border: 1px solid {COLOR_BORDER};
    selection-background-color: {COLOR_HOVER};
    selection-color: {COLOR_TEXT};
}}

QMenu {{
    background: {COLOR_CARD};
    border: 1px solid {COLOR_BORDER};
    border-radius: 6px;
    padding: 4px;
}}
QMenu::item {{
    padding: 5px 18px;
    border-radius: 4px;
    color: {COLOR_TEXT};
}}
QMenu::item:selected {{
    background: {COLOR_HOVER};
}}

QPushButton {{
    background: {COLOR_CARD};
    border: 1px solid {COLOR_BORDER};
    border-radius: 6px;
    padding: 4px 10px;
    color: {COLOR_TEXT};
}}
QPushButton:hover {{
    background: {COLOR_HOVER};
    border-color: {COLOR_PRIMARY};
}}
QPushButton:pressed {{
    background: {COLOR_PRIMARY};
    color: white;
}}
QLabel#featureLabel {{
    color: {COLOR_DIALOG_LABEL};
}}
QPushButton#addButton {{
    background: {COLOR_PRIMARY};
    border: none;
    color: white;
    font-weight: bold;
    padding: 4px 14px;
}}
QPushButton#addButton:hover {{
    background: {COLOR_ACCENT};
}}

QToolButton#toolbarPinButton, QToolButton#settingsButton {{
    background: {COLOR_CARD};
    border: 1px solid {COLOR_BORDER};
    border-radius: 6px;
    padding: 2px;
}}
QToolButton#toolbarPinButton:hover, QToolButton#settingsButton:hover {{
    background: {COLOR_HOVER};
    border-color: {COLOR_PRIMARY};
}}
QToolButton#settingsButton {{
    padding: 3px 5px;
}}
QToolButton#toolbarPinButton:checked {{
    background: {COLOR_PRIMARY};
    border-color: {COLOR_PRIMARY};
}}

QCheckBox {{
    color: {COLOR_TEXT};
}}

#taskRow {{
    background: {COLOR_CARD};
    border-radius: 8px;
}}
#taskRow[pinned="true"] {{
    background: {COLOR_PINNED_BG};
}}
#taskRow[hovered="true"] {{
    background: {COLOR_HOVER};
}}

#taskName {{
    color: {COLOR_TEXT};
    font-size: 15px;
    font-weight: 600;
}}

#taskRemain {{
    color: {COLOR_TEXT_MUTED};
}}
#taskRemain[overdue="true"] {{
    color: {COLOR_OVERDUE};
}}

#emptyLabel {{
    color: {COLOR_TEXT_MUTED};
}}
#emptyLabel[overImage="true"] {{
    color: {COLOR_TEXT};
    background: {COLOR_CARD};
    border-radius: 8px;
}}
"""


def feature_primary_stylesheet() -> str:
    return f"""
QPushButton {{
    background: {COLOR_PRIMARY};
    color: {COLOR_TEXT};
    border: 1px solid {COLOR_PRIMARY};
    border-radius: 6px;
}}
QPushButton:pressed {{
    background: {COLOR_ACCENT};
    color: {COLOR_TEXT};
}}
"""
