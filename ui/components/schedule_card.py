
import json

from PySide6.QtWidgets import (
    QFrame,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton
)
from PySide6.QtCore import Signal, Qt


class ScheduleCard(QFrame):

    edit_requested = Signal(int)
    delete_requested = Signal(int)

    def __init__(self, activity):
        super().__init__()

        self.activity = activity
        self.activity_id = activity["id"]
        self.is_expanded = False

        self.setObjectName("day_card")

        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(8)

        row = QHBoxLayout()

        info = QVBoxLayout()
        info.setSpacing(4)

        name = QLabel(self.activity["activity_name"])
        name.setObjectName("card_title")

        time = QLabel(
            f"{self.activity['start_time']} — "
            f"{self.activity['end_time']}"
        )
        time.setObjectName("card_subtitle")

        info.addWidget(name)
        info.addWidget(time)

        row.addLayout(info)
        row.addStretch()

        self.expand_button = QPushButton("⌄")
        self.expand_button.setObjectName("expand_button")
        self.expand_button.clicked.connect(self.toggle_expanded)

        row.addWidget(self.expand_button)
        layout.addLayout(row)

        self.details_widget = QWidget()
        details_layout = QVBoxLayout(self.details_widget)
        details_layout.setContentsMargins(0, 5, 0, 0)
        details_layout.setSpacing(8)

        description = self.activity.get("description", "")

        description_label = QLabel(
            description if description else "No description."
        )
        description_label.setWordWrap(True)

        days = self.activity.get("days_of_week", "[]")

        if isinstance(days, str):
            days = json.loads(days or "[]")

        weekday_names = [
            "Mon", "Tue", "Wed", "Thu",
            "Fri", "Sat", "Sun"
        ]

        days_text = ", ".join(
            weekday_names[day]
            for day in days
            if day in range(7)
        )

        days_label = QLabel(f"Repeats: {days_text}")
        days_label.setObjectName("card_extra")

        details_layout.addWidget(description_label)
        details_layout.addWidget(days_label)

        actions = QHBoxLayout()

        edit_button = QPushButton("Edit")
        delete_button = QPushButton("Archive")

        edit_button.setCursor(Qt.PointingHandCursor)
        delete_button.setCursor(Qt.PointingHandCursor)

        edit_button.clicked.connect(
            lambda: self.edit_requested.emit(self.activity_id)
        )

        delete_button.clicked.connect(
            lambda: self.delete_requested.emit(self.activity_id)
        )

        actions.addStretch()
        actions.addWidget(edit_button)
        actions.addWidget(delete_button)

        details_layout.addLayout(actions)

        self.details_widget.hide()
        layout.addWidget(self.details_widget)

    def toggle_expanded(self):
        self.is_expanded = not self.is_expanded

        self.details_widget.setVisible(self.is_expanded)

        self.expand_button.setText(
            "⌃" if self.is_expanded else "⌄"
        )
