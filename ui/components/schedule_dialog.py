
import json

from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLabel,
    QLineEdit,
    QTextEdit,
    QTimeEdit,
    QCheckBox,
    QPushButton,
    QMessageBox,
    QGridLayout
)
from PySide6.QtCore import QTime


class ScheduleDialog(QDialog):

    WEEKDAYS = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday"
    ]

    def __init__(self, parent=None, activity=None):
        super().__init__(parent)

        self.activity = activity
        self.is_editing = activity is not None

        self.setWindowTitle(
            "Edit Activity" if self.is_editing else "Add Activity"
        )
        self.setMinimumWidth(430)

        self.setup_ui()

        if self.is_editing:
            self.load_activity_data()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(15)

        heading = QLabel(
            "Edit activity details" if self.is_editing
            else "Create a new activity"
        )
        heading.setObjectName("dialog_title")
        layout.addWidget(heading)

        form = QFormLayout()
        form.setSpacing(12)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Activity name")

        self.start_input = QTimeEdit()
        self.start_input.setDisplayFormat("HH:mm")
        self.start_input.setTime(QTime(9, 0))

        self.end_input = QTimeEdit()
        self.end_input.setDisplayFormat("HH:mm")
        self.end_input.setTime(QTime(10, 0))

        self.description_input = QTextEdit()
        self.description_input.setPlaceholderText(
            "Optional details..."
        )
        self.description_input.setMaximumHeight(75)

        form.addRow("Activity name", self.name_input)
        form.addRow("Start time", self.start_input)
        form.addRow("End time", self.end_input)
        form.addRow("Description", self.description_input)

        layout.addLayout(form)

        days_label = QLabel("Repeat on")
        days_label.setObjectName("section_title")
        layout.addWidget(days_label)

        days_grid = QGridLayout()
        days_grid.setSpacing(8)

        self.day_checkboxes = []

        for index, day in enumerate(self.WEEKDAYS):
            checkbox = QCheckBox(day)
            self.day_checkboxes.append(checkbox)

            row = index // 4
            column = index % 4

            days_grid.addWidget(checkbox, row, column)

        layout.addLayout(days_grid)

        buttons = QHBoxLayout()

        cancel_button = QPushButton("Cancel")
        save_button = QPushButton(
            "Save Changes" if self.is_editing
            else "Create Activity"
        )

        save_button.setObjectName("primary_button")

        cancel_button.clicked.connect(self.reject)
        save_button.clicked.connect(self.validate_and_accept)

        buttons.addStretch()
        buttons.addWidget(cancel_button)
        buttons.addWidget(save_button)

        layout.addLayout(buttons)

    def load_activity_data(self):
        self.name_input.setText(
            self.activity.get("activity_name", "")
        )

        start = QTime.fromString(
            self.activity.get("start_time", "09:00"),
            "HH:mm"
        )

        end = QTime.fromString(
            self.activity.get("end_time", "10:00"),
            "HH:mm"
        )

        if start.isValid():
            self.start_input.setTime(start)

        if end.isValid():
            self.end_input.setTime(end)

        self.description_input.setPlainText(
            self.activity.get("description", "")
        )

        days = self.activity.get("days_of_week", "[]")

        if isinstance(days, str):
            days = json.loads(days or "[]")

        for index, checkbox in enumerate(self.day_checkboxes):
            checkbox.setChecked(index in days)

    def validate_and_accept(self):
        if not self.name_input.text().strip():
            QMessageBox.warning(
                self,
                "Missing name",
                "Please enter an activity name."
            )
            return

        if self.start_input.time() >= self.end_input.time():
            QMessageBox.warning(
                self,
                "Invalid time",
                "The end time must be later than the start time."
            )
            return

        if not any(
            checkbox.isChecked()
            for checkbox in self.day_checkboxes
        ):
            QMessageBox.warning(
                self,
                "No weekdays selected",
                "Please select at least one day."
            )
            return

        self.accept()

    def get_activity_data(self):
        selected_days = [
            index
            for index, checkbox in enumerate(self.day_checkboxes)
            if checkbox.isChecked()
        ]

        return {
            "activity_name": self.name_input.text().strip(),
            "start_time": self.start_input.time().toString("HH:mm"),
            "end_time": self.end_input.time().toString("HH:mm"),
            "days_of_week": selected_days,
            "description": self.description_input.toPlainText().strip()
        }
