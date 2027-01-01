from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
)
from PySide6.QtCore import Signal, Qt

from ui.components.branding import get_logo_pixmap


class Navigation(QWidget):

    page_changed = Signal(int)

    def __init__(self):
        super().__init__()

        self.setFixedWidth(210)
        self.buttons = []
        self._accent = "Gold"

        self.setup_ui()
        self.apply_accent(self._accent)

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 25, 15, 20)
        layout.setSpacing(10)

        # App logo and title
        title_row = QHBoxLayout()
        title_row.setContentsMargins(0, 0, 0, 0)
        title_row.setSpacing(9)

        self.logo_label = QLabel()
        self.logo_label.setFixedSize(38, 38)
        self.logo_label.setScaledContents(False)
        self.logo_label.setStyleSheet("background: transparent; border: none;")

        title = QLabel("DayFlow")
        title.setObjectName("app_title")

        title_row.addWidget(self.logo_label)
        title_row.addWidget(title)
        title_row.addStretch()

        layout.addLayout(title_row)
        layout.addSpacing(30)

        # Navigation buttons
        pages = [
            ("◷", "My Day"),
            ("▦", "Collections"),
            ("◴", "History"),
            ("⚙", "Settings")
        ]

        for index, (icon, name) in enumerate(pages):
            button = QPushButton(f"{icon}    {name}")
            button.setObjectName("nav_button")
            button.setCursor(Qt.PointingHandCursor)

            button.clicked.connect(
                lambda checked=False, i=index: self.change_page(i)
            )

            layout.addWidget(button)
            self.buttons.append(button)

        layout.addStretch()
        self.select_button(0)

    def apply_accent(self, accent):
        self._accent = accent
        self.logo_label.setPixmap(get_logo_pixmap(accent, 38))

    def change_page(self, index):
        self.select_button(index)
        self.page_changed.emit(index)

    def select_button(self, selected_index):
        for index, button in enumerate(self.buttons):
            button.setProperty("active", index == selected_index)
            button.style().unpolish(button)
            button.style().polish(button)
