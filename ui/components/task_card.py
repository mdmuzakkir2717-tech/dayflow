from PySide6.QtWidgets import (
    QFrame, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton
)
from PySide6.QtCore import Signal, Qt


class TaskCard(QFrame):
    completion_changed = Signal(int, bool)
    edit_requested = Signal(int)
    delete_requested = Signal(int)

    def __init__(self, task):
        super().__init__()

        self.task = task
        self.task_id = task["id"]
        self.completed = task["status"] == "completed"
        self.is_expanded = False

        self.setObjectName("task_card")
        self.setup_ui()
        self.update_style()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(15, 12, 15, 12)
        main_layout.setSpacing(8)

        row = QHBoxLayout()
        row.setSpacing(12)

        self.complete_button = QPushButton("✓" if self.completed else "")
        self.complete_button.setFixedSize(28, 28)
        self.complete_button.setObjectName("complete_button")
        self.complete_button.setCursor(Qt.PointingHandCursor)
        self.complete_button.clicked.connect(self.toggle_completion)
        row.addWidget(self.complete_button)

        info_layout = QVBoxLayout()
        info_layout.setSpacing(4)

        self.title_label = QLabel(self.task["title"])
        self.title_label.setObjectName("card_title")

        priority = self.task.get("priority", "normal").capitalize()
        repeat_type = self.task.get("repeat_type", "none")
        subtitle = f"{priority} priority"
        if repeat_type == "daily":
            subtitle += "  ·  Repeats daily"

        self.subtitle_label = QLabel(subtitle)
        self.subtitle_label.setObjectName("card_subtitle")

        info_layout.addWidget(self.title_label)
        info_layout.addWidget(self.subtitle_label)
        row.addLayout(info_layout)
        row.addStretch()

        self.expand_button = QPushButton("⌄")
        self.expand_button.setObjectName("expand_button")
        self.expand_button.setCursor(Qt.PointingHandCursor)
        self.expand_button.clicked.connect(self.toggle_expanded)
        row.addWidget(self.expand_button)

        main_layout.addLayout(row)

        self.details_widget = QWidget()
        details_layout = QVBoxLayout(self.details_widget)
        details_layout.setContentsMargins(40, 5, 5, 5)
        details_layout.setSpacing(10)

        description = self.task.get("description", "")
        description_label = QLabel(
            description if description else "No description."
        )
        description_label.setWordWrap(True)

        allotted = self.task.get("allotted_minutes")
        time_label = QLabel(
            f"Allotted time: {allotted} minutes"
            if allotted else "No time allotted"
        )

        details_layout.addWidget(description_label)
        details_layout.addWidget(time_label)

        action_layout = QHBoxLayout()
        self.edit_button = QPushButton("Edit")
        self.delete_button = QPushButton("Delete")

        self.edit_button.setCursor(Qt.PointingHandCursor)
        self.delete_button.setCursor(Qt.PointingHandCursor)
        self.edit_button.clicked.connect(
            lambda: self.edit_requested.emit(self.task_id)
        )
        self.delete_button.clicked.connect(
            lambda: self.delete_requested.emit(self.task_id)
        )

        action_layout.addStretch()
        action_layout.addWidget(self.edit_button)
        action_layout.addWidget(self.delete_button)
        details_layout.addLayout(action_layout)

        self.details_widget.hide()
        main_layout.addWidget(self.details_widget)

    def toggle_completion(self):
        self.completed = not self.completed
        self.complete_button.setText("✓" if self.completed else "")
        self.update_style()
        self.completion_changed.emit(self.task_id, self.completed)

    def toggle_expanded(self):
        self.is_expanded = not self.is_expanded
        self.details_widget.setVisible(self.is_expanded)
        self.expand_button.setText("⌃" if self.is_expanded else "⌄")

    def update_style(self):
        self.setProperty("completed", self.completed)
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()
