from datetime import date

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QFrame, QScrollArea, QPushButton, QMessageBox
)
from PySide6.QtCore import Qt

from database.repositories.task_repository import TaskRepository
from database.repositories.schedule_repository import ScheduleRepository

from ui.components.task_card import TaskCard
from ui.components.task_dialog import TaskDialog
from ui.components.schedule_card import ScheduleCard
from ui.components.schedule_dialog import ScheduleDialog


class MyDayPage(QWidget):
    def __init__(self):
        super().__init__()

        self.task_repository = TaskRepository()
        self.schedule_repository = ScheduleRepository()
        self.current_task_date = date.today().isoformat()

        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(35, 30, 35, 30)
        main_layout.setSpacing(20)

        header = QHBoxLayout()
        title_layout = QVBoxLayout()

        title = QLabel("My Day")
        title.setObjectName("page_title")

        today = date.today()
        date_label = QLabel(today.strftime("%A, %d %B %Y"))
        date_label.setObjectName("page_subtitle")

        title_layout.addWidget(title)
        title_layout.addWidget(date_label)
        header.addLayout(title_layout)
        header.addStretch()
        main_layout.addLayout(header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        content = QWidget()
        self.content_layout = QVBoxLayout(content)
        self.content_layout.setContentsMargins(0, 5, 10, 10)
        self.content_layout.setSpacing(25)

        schedule_header = QHBoxLayout()
        schedule_title = QLabel("My Schedule")
        schedule_title.setObjectName("section_title")

        self.add_activity_button = QPushButton("+ Add Activity")
        self.add_activity_button.setObjectName("primary_button")
        self.add_activity_button.setCursor(Qt.PointingHandCursor)
        self.add_activity_button.clicked.connect(self.open_add_activity_dialog)

        schedule_header.addWidget(schedule_title)
        schedule_header.addStretch()
        schedule_header.addWidget(self.add_activity_button)
        self.content_layout.addLayout(schedule_header)

        self.schedule_layout = QVBoxLayout()
        self.schedule_layout.setSpacing(10)
        self.content_layout.addLayout(self.schedule_layout)

        tasks_header = QHBoxLayout()
        tasks_title = QLabel("Today's Tasks")
        tasks_title.setObjectName("section_title")

        self.add_task_button = QPushButton("+ Add Task")
        self.add_task_button.setObjectName("primary_button")
        self.add_task_button.setCursor(Qt.PointingHandCursor)
        self.add_task_button.clicked.connect(self.open_add_task_dialog)

        tasks_header.addWidget(tasks_title)
        tasks_header.addStretch()
        tasks_header.addWidget(self.add_task_button)
        self.content_layout.addLayout(tasks_header)

        self.tasks_layout = QVBoxLayout()
        self.tasks_layout.setSpacing(10)
        self.content_layout.addLayout(self.tasks_layout)

        self.content_layout.addStretch()
        scroll.setWidget(content)
        main_layout.addWidget(scroll)

    def load_data(self):
        today = date.today()
        self.current_task_date = today.isoformat()
        self.load_schedule(today.weekday())
        self.load_tasks(self.current_task_date)

    def clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    # SCHEDULE

    def load_schedule(self, weekday):
        self.clear_layout(self.schedule_layout)
        activities = self.schedule_repository.get_activities_for_day(weekday)

        if not activities:
            message = QLabel("No activities scheduled for today.")
            message.setObjectName("empty_message")
            self.schedule_layout.addWidget(message)
            return

        for activity in activities:
            card = ScheduleCard(activity)
            card.edit_requested.connect(self.edit_activity)
            card.delete_requested.connect(self.archive_activity)
            self.schedule_layout.addWidget(card)

    def open_add_activity_dialog(self):
        dialog = ScheduleDialog(self)
        if dialog.exec():
            try:
                self.schedule_repository.add_activity(
                    **dialog.get_activity_data()
                )
                self.load_schedule(date.today().weekday())
            except Exception as error:
                QMessageBox.critical(
                    self, "Error", f"Could not create activity:\n{error}"
                )

    def edit_activity(self, activity_id):
        try:
            activity = self.schedule_repository.get_activity_by_id(activity_id)
            if not activity:
                QMessageBox.warning(
                    self, "Activity not found",
                    "This activity could not be found."
                )
                self.load_schedule(date.today().weekday())
                return

            dialog = ScheduleDialog(self, activity)
            if dialog.exec():
                success = self.schedule_repository.update_activity(
                    activity_id, **dialog.get_activity_data()
                )
                if not success:
                    raise Exception("Could not update activity.")
                self.load_schedule(date.today().weekday())
        except Exception as error:
            QMessageBox.critical(
                self, "Error", f"Could not edit activity:\n{error}"
            )

    def archive_activity(self, activity_id):
        answer = QMessageBox.question(
            self, "Archive Activity",
            "Are you sure you want to archive this activity?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if answer != QMessageBox.Yes:
            return

        try:
            success = self.schedule_repository.delete_activity(activity_id)
            if not success:
                raise Exception("Could not archive activity.")
            self.load_schedule(date.today().weekday())
        except Exception as error:
            QMessageBox.critical(
                self, "Error", f"Could not archive activity:\n{error}"
            )

    # TASKS

    def load_tasks(self, selected_date):
        self.current_task_date = str(selected_date)[:10]
        self.clear_layout(self.tasks_layout)

        tasks = self.task_repository.get_tasks_for_date(
            self.current_task_date
        )

        for task in tasks:
            card = TaskCard(task)
            card.completion_changed.connect(
                lambda task_id, completed, day=self.current_task_date:
                    self.handle_completion(task_id, completed, day)
            )
            card.edit_requested.connect(self.edit_task)
            card.delete_requested.connect(self.delete_task)
            self.tasks_layout.addWidget(card)

        if not tasks:
            message = QLabel("No tasks scheduled for today.")
            message.setObjectName("empty_message")
            self.tasks_layout.addWidget(message)

    def handle_completion(self, task_id, completed, selected_date=None):
        selected_date = selected_date or self.current_task_date
        try:
            if completed:
                success = self.task_repository.complete_task(
                    task_id, selected_date
                )
            else:
                success = self.task_repository.undo_completion(
                    task_id, selected_date
                )

            if not success:
                raise Exception("Task update failed.")
        except Exception as error:
            QMessageBox.warning(self, "Task update failed", str(error))
            self.load_tasks(date.today().isoformat())

    def open_add_task_dialog(self):
        dialog = TaskDialog(self)
        if dialog.exec():
            try:
                self.task_repository.add_task(**dialog.get_task_data())
                self.load_tasks(date.today().isoformat())
            except Exception as error:
                QMessageBox.critical(
                    self, "Error", f"Could not create task:\n{error}"
                )

    def edit_task(self, task_id):
        try:
            task = self.task_repository.get_task_by_id(task_id)
            if not task:
                QMessageBox.warning(
                    self, "Task not found",
                    "This task could not be found."
                )
                self.load_tasks(date.today().isoformat())
                return

            dialog = TaskDialog(self, task)
            if dialog.exec():
                success = self.task_repository.update_task(
                    task_id, **dialog.get_task_data()
                )
                if not success:
                    raise Exception("Could not update task.")
                self.load_tasks(date.today().isoformat())
        except Exception as error:
            QMessageBox.critical(
                self, "Error", f"Could not edit task:\n{error}"
            )

    
    def delete_task(self, task_id):
        answer = QMessageBox.question(
            self,
            "Delete Task",
            "Permanently delete this task?\n\n"
            "This cannot be undone. Its activity history will be preserved.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if answer != QMessageBox.Yes:
            return

        try:
            success = self.task_repository.delete_task(task_id)

            if not success:
                raise Exception("Could not delete task.")

            self.load_tasks(date.today().isoformat())

        except Exception as error:
            QMessageBox.critical(
                self,
                "Delete Failed",
                f"Could not delete task:\n{error}"
            )
