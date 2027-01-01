from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLineEdit,
    QTextEdit,
    QSpinBox,
    QComboBox,
    QDateEdit,
    QPushButton,
    QMessageBox,
    QFormLayout
)

from PySide6.QtCore import QDate

from database.settings_repository import SettingsRepository


class TaskDialog(QDialog):

    def __init__(self, parent=None, task=None):
        super().__init__(parent)

        self.task = task
        self.is_editing = task is not None

        self.settings_repository = SettingsRepository()

        self.setWindowTitle(
            "Edit Task" if self.is_editing else "Add Task"
        )

        self.setMinimumWidth(430)

        self.setup_ui()

        if self.is_editing:
            self.load_task_data()
        else:
            self.load_default_settings()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(15)

        form = QFormLayout()
        form.setSpacing(12)

        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText(
            "What needs to be done?"
        )

        self.description_input = QTextEdit()
        self.description_input.setPlaceholderText(
            "Add details (optional)"
        )
        self.description_input.setFixedHeight(85)

        self.time_input = QSpinBox()
        self.time_input.setRange(0, 1440)
        self.time_input.setSuffix(" min")
        self.time_input.setSpecialValueText("Not set")

        self.priority_input = QComboBox()
        self.priority_input.addItems([
            "Low",
            "Normal",
            "High"
        ])

        self.date_input = QDateEdit()
        self.date_input.setCalendarPopup(True)
        self.date_input.setDisplayFormat("dd MMM yyyy")
        self.date_input.setDate(QDate.currentDate())

        self.repeat_input = QComboBox()
        self.repeat_input.addItem(
            "Does not repeat",
            "none"
        )
        self.repeat_input.addItem(
            "Every day",
            "daily"
        )

        form.addRow("Task name", self.title_input)
        form.addRow("Description", self.description_input)
        form.addRow("Allotted time", self.time_input)
        form.addRow("Priority", self.priority_input)
        form.addRow("Scheduled date", self.date_input)
        form.addRow("Repeat", self.repeat_input)

        layout.addLayout(form)

        buttons = QHBoxLayout()
        buttons.addStretch()

        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.clicked.connect(self.reject)

        self.save_button = QPushButton(
            "Save" if self.is_editing else "Add Task"
        )
        self.save_button.setObjectName("primary_button")
        self.save_button.clicked.connect(
            self.validate_and_accept
        )

        buttons.addWidget(self.cancel_button)
        buttons.addWidget(self.save_button)

        layout.addLayout(buttons)

    def load_default_settings(self):
        priority = self.settings_repository.get_setting(
            "default_task_priority",
            "normal"
        )

        priority_index = self.priority_input.findText(
            priority.capitalize()
        )

        if priority_index >= 0:
            self.priority_input.setCurrentIndex(priority_index)

        repeat = self.settings_repository.get_setting(
            "default_task_repeat",
            "none"
        )

        repeat_index = self.repeat_input.findData(repeat)

        if repeat_index >= 0:
            self.repeat_input.setCurrentIndex(repeat_index)

    def load_task_data(self):
        self.title_input.setText(
            self.task.get("title", "")
        )

        self.description_input.setPlainText(
            self.task.get("description", "") or ""
        )

        allotted = self.task.get("allotted_minutes")
        self.time_input.setValue(allotted or 0)

        priority = (
            self.task.get("priority") or "normal"
        ).capitalize()

        index = self.priority_input.findText(priority)

        if index >= 0:
            self.priority_input.setCurrentIndex(index)

        scheduled = self.task.get("scheduled_date")

        if scheduled:
            parsed = QDate.fromString(
                str(scheduled)[:10],
                "yyyy-MM-dd"
            )

            if parsed.isValid():
                self.date_input.setDate(parsed)

        repeat_type = self.task.get("repeat_type", "none")

        repeat_index = self.repeat_input.findData(repeat_type)

        if repeat_index >= 0:
            self.repeat_input.setCurrentIndex(repeat_index)

    def validate_and_accept(self):
        if not self.title_input.text().strip():
            QMessageBox.warning(
                self,
                "Missing task name",
                "Please enter a task name."
            )

            self.title_input.setFocus()
            return

        self.accept()

    def get_task_data(self):
        allotted = self.time_input.value()

        return {
            "title": self.title_input.text().strip(),
            "description": self.description_input.toPlainText().strip(),
            "allotted_minutes": allotted if allotted > 0 else None,
            "priority": self.priority_input.currentText().lower(),
            "scheduled_date": self.date_input.date().toString(
                "yyyy-MM-dd"
            ),
            "repeat_type": self.repeat_input.currentData()
        }