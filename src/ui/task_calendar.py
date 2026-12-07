"""到期日弹出日历。日期选择和键盘操作由 Qt 处理。"""

from PySide6.QtCore import QLocale, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QCalendarWidget, QHBoxLayout, QLabel, QToolButton, QWidget


class TaskCalendar(QCalendarWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("taskCalendar")
        self.setFirstDayOfWeek(Qt.DayOfWeek.Monday)
        self.setHorizontalHeaderFormat(QCalendarWidget.HorizontalHeaderFormat.NoHorizontalHeader)
        self.setVerticalHeaderFormat(QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
        self.setNavigationBarVisible(False)
        self.setGridVisible(False)
        self.setMinimumSize(300, 248)

        header = QWidget()
        header.setObjectName("calendarHeader")
        header.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        navigation = QHBoxLayout(header)
        navigation.setContentsMargins(8, 12, 8, 5)
        self.previous = self._arrow("‹", "上个月", self.showPreviousMonth)
        self.following = self._arrow("›", "下个月", self.showNextMonth)
        self.month = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        self.month.setObjectName("calendarMonth")
        navigation.addWidget(self.previous)
        navigation.addWidget(self.month, 1)
        navigation.addWidget(self.following)
        self.layout().insertWidget(0, header)

        weekdays = QWidget()
        weekdays.setObjectName("calendarWeekdays")
        weekdays.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        row = QHBoxLayout(weekdays)
        row.setContentsMargins(0, 0, 0, 3)
        row.setSpacing(0)
        for text in ("Mon.", "Tue.", "Wed.", "Thur.", "Fri.", "Sat.", "Sun."):
            label = QLabel(text, alignment=Qt.AlignmentFlag.AlignCenter)
            label.setObjectName("calendarWeekday")
            row.addWidget(label, 1)
        self.layout().insertWidget(1, weekdays)

        # 白色底板和日期网格都显式着色，避免继承深色系统配色。
        palette = self.palette()
        for role in (QPalette.ColorRole.Base, QPalette.ColorRole.AlternateBase,
                     QPalette.ColorRole.Window):
            palette.setColor(role, QColor("#FFFFFF"))
        self.setPalette(palette)
        self.setStyleSheet("""
            QCalendarWidget#taskCalendar, QCalendarWidget QAbstractItemView {
                background: #FFFFFF;
                border: none;
                outline: none;
            }
            QWidget#calendarHeader, QWidget#calendarWeekdays {
                background-color: #C7C7C7;
            }
            QLabel#calendarMonth { color: #171717; font-size: 22px; }
            QLabel#calendarWeekday {
                color: #171717; font-family: Georgia; font-size: 12px;
            }
            QToolButton#calendarArrow {
                background: transparent; border: none; border-radius: 5px;
                color: #171717; font-size: 20px;
            }
            QToolButton#calendarArrow:hover { background: #F1F1F1; }
            QToolButton#calendarArrow:disabled { color: #AAAAAA; }
        """)
        self.currentPageChanged.connect(self._update_month)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._update_month(self.yearShown(), self.monthShown())

    def _arrow(self, glyph, label, action):
        button = QToolButton()
        button.setObjectName("calendarArrow")
        button.setText(glyph)
        button.setAccessibleName(label)
        button.setToolTip(label)
        button.setFixedSize(27, 27)
        button.clicked.connect(action)
        return button

    def _update_month(self, year, month) -> None:
        self.month.setText(QLocale.c().standaloneMonthName(month, QLocale.FormatType.LongFormat))
        self.month.setToolTip(str(year))
        minimum, maximum = self.minimumDate(), self.maximumDate()
        self.previous.setEnabled((year, month) > (minimum.year(), minimum.month()))
        self.following.setEnabled((year, month) < (maximum.year(), maximum.month()))

    def paintCell(self, painter, rect, day) -> None:
        painter.fillRect(rect, QColor("#FFFFFF"))
        if day.month() != self.monthShown():
            return
        painter.save()
        painter.setRenderHint(painter.RenderHint.Antialiasing)
        painter.setFont(QFont("Georgia", 10))
        if day == self.selectedDate():
            circle = QRectF(0, 0, min(rect.height() - 2, 23), min(rect.height() - 2, 23))
            circle.moveCenter(QRectF(rect).center())
            painter.setBrush(QColor("#EAF3FB"))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(circle)
        enabled = self.minimumDate() <= day <= self.maximumDate()
        painter.setPen(QColor("#171717" if enabled else "#9A9A9A"))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, str(day.day()))
        painter.restore()
