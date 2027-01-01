
from datetime import date, timedelta, datetime
import calendar
import json

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QFrame,
    QScrollArea,
    QComboBox,
    QPushButton,
    QDateEdit
)
from PySide6.QtCore import Qt, QDate

from database.repositories.history_repository import HistoryRepository
from ui.components.trend_chart import TrendChart


class HistoryPage(QWidget):

    def __init__(self):
        super().__init__()

        self.repository = HistoryRepository()
        self.activities = []
        self.selected_date = date.today()

        self.setup_ui()
        self.load_history()

    # ==================================================
    # UI SETUP
    # ==================================================

    def setup_ui(self):
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff
        )

        self.content = QWidget()
        self.content.setObjectName("history_content")

        main_layout = QVBoxLayout(self.content)
        main_layout.setContentsMargins(35, 30, 35, 35)
        main_layout.setSpacing(22)

        # HEADER
        header = QHBoxLayout()

        title_layout = QVBoxLayout()
        title_layout.setSpacing(5)

        title = QLabel("History")
        title.setObjectName("page_title")

        subtitle = QLabel(
            "Your activity, tasks and progress over time."
        )
        subtitle.setObjectName("page_subtitle")

        title_layout.addWidget(title)
        title_layout.addWidget(subtitle)

        header.addLayout(title_layout)
        header.addStretch()

        self.period_box = QComboBox()
        self.period_box.addItems([
            "Daily",
            "Weekly",
            "Monthly"
        ])
        self.period_box.currentTextChanged.connect(
            self.load_summary
        )

        header.addWidget(self.period_box)
        main_layout.addLayout(header)

        # DATE NAVIGATION
        date_navigation = QHBoxLayout()
        date_navigation.setSpacing(10)

        self.previous_day_button = QPushButton("‹")
        self.previous_day_button.setFixedSize(38, 36)
        self.previous_day_button.clicked.connect(
            self.previous_day
        )

        self.date_picker = QDateEdit()
        self.date_picker.setCalendarPopup(True)
        self.date_picker.setDisplayFormat("ddd, dd MMM yyyy")
        self.date_picker.setDate(
            QDate(
                self.selected_date.year,
                self.selected_date.month,
                self.selected_date.day
            )
        )
        self.date_picker.dateChanged.connect(
            self.on_date_changed
        )

        self.next_day_button = QPushButton("›")
        self.next_day_button.setFixedSize(38, 36)
        self.next_day_button.clicked.connect(
            self.next_day
        )

        self.today_button = QPushButton("Today")
        self.today_button.clicked.connect(
            self.go_to_today
        )

        date_navigation.addWidget(self.previous_day_button)
        date_navigation.addWidget(self.date_picker)
        date_navigation.addWidget(self.next_day_button)
        date_navigation.addWidget(self.today_button)
        date_navigation.addStretch()

        main_layout.addLayout(date_navigation)

        # DAILY TASKS
        daily_heading = QLabel("Daily Tasks")
        daily_heading.setObjectName("section_title")
        main_layout.addWidget(daily_heading)

        self.daily_date_label = QLabel()
        self.daily_date_label.setObjectName("card_extra")
        main_layout.addWidget(self.daily_date_label)

        self.daily_summary_layout = QHBoxLayout()
        self.daily_summary_layout.setSpacing(14)
        main_layout.addLayout(self.daily_summary_layout)

        self.daily_task_layout = QVBoxLayout()
        self.daily_task_layout.setSpacing(12)
        main_layout.addLayout(self.daily_task_layout)

        # ACTIVITY SUMMARY
        summary_heading = QLabel("Activity Summary")
        summary_heading.setObjectName("section_title")
        main_layout.addWidget(summary_heading)

        self.period_label = QLabel()
        self.period_label.setObjectName("card_extra")
        main_layout.addWidget(self.period_label)

        self.summary_grid = QGridLayout()
        self.summary_grid.setSpacing(14)
        main_layout.addLayout(self.summary_grid)

        # TREND CHARTS
        charts_heading = QLabel("Activity Trends")
        charts_heading.setObjectName("section_title")
        main_layout.addWidget(charts_heading)

        charts_layout = QHBoxLayout()
        charts_layout.setSpacing(15)

        self.completion_chart = TrendChart("Task Completion")
        self.progress_chart = TrendChart("Collection Progress")

        charts_layout.addWidget(self.completion_chart)
        charts_layout.addWidget(self.progress_chart)

        main_layout.addLayout(charts_layout)

        # ACTIVITY TIMELINE
        timeline_header = QHBoxLayout()

        timeline_title = QLabel("Activity Timeline")
        timeline_title.setObjectName("section_title")

        self.filter_box = QComboBox()
        self.filter_box.addItems([
            "All Activity",
            "Tasks",
            "Progress"
        ])
        self.filter_box.currentTextChanged.connect(
            self.apply_filter
        )

        timeline_header.addWidget(timeline_title)
        timeline_header.addStretch()
        timeline_header.addWidget(self.filter_box)

        main_layout.addLayout(timeline_header)

        self.activity_count = QLabel("")
        self.activity_count.setObjectName("card_extra")
        main_layout.addWidget(self.activity_count)

        self.activity_layout = QVBoxLayout()
        self.activity_layout.setSpacing(12)
        main_layout.addLayout(self.activity_layout)

        main_layout.addStretch()

        self.scroll.setWidget(self.content)
        outer_layout.addWidget(self.scroll)

    # ==================================================
    # DATE NAVIGATION
    # ==================================================

    def previous_day(self):
        self.change_selected_date(
            self.selected_date - timedelta(days=1)
        )

    def next_day(self):
        self.change_selected_date(
            self.selected_date + timedelta(days=1)
        )

    def go_to_today(self):
        self.change_selected_date(date.today())

    def change_selected_date(self, new_date):
        self.selected_date = new_date

        self.date_picker.blockSignals(True)
        self.date_picker.setDate(
            QDate(
                new_date.year,
                new_date.month,
                new_date.day
            )
        )
        self.date_picker.blockSignals(False)

        self.load_daily_view()
        self.load_summary()
        self.load_daily_activity()

    def on_date_changed(self, qdate):
        new_date = date(
            qdate.year(),
            qdate.month(),
            qdate.day()
        )

        self.selected_date = new_date

        self.load_daily_view()
        self.load_summary()
        self.load_daily_activity()

    # ==================================================
    # DAILY TASK VIEW
    # ==================================================

    def load_daily_view(self):
        self.clear_daily_tasks()
        self.clear_daily_summary()

        date_text = self.selected_date.strftime(
            "%A, %d %B %Y"
        )
        self.daily_date_label.setText(date_text)

        try:
            tasks = self.repository.get_tasks_for_date(
                self.selected_date.isoformat()
            )

            completed = 0
            pending = 0
            archived = 0

            for task in tasks:
                status = task.get(
                    "historical_status", "pending"
                )

                if status == "completed":
                    completed += 1
                elif status == "archived":
                    archived += 1
                else:
                    pending += 1

            for label, value in [
                ("Completed", completed),
                ("Unfinished", pending),
                ("Archived", archived)
            ]:
                self.daily_summary_layout.addWidget(
                    self.create_summary_card(label, value)
                )

            if not tasks:
                message = QLabel(
                    "No tasks recorded for this day."
                )
                message.setObjectName("empty_message")
                self.daily_task_layout.addWidget(message)
                return

            for task in tasks:
                self.create_daily_task_card(task)

        except Exception as error:
            message = QLabel(
                f"Could not load daily tasks:\n{error}"
            )
            message.setObjectName("empty_message")
            message.setWordWrap(True)
            self.daily_task_layout.addWidget(message)

    def create_daily_task_card(self, task):
        card = QFrame()
        card.setObjectName("activity_card")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 15, 18, 15)
        layout.setSpacing(8)

        top_row = QHBoxLayout()

        title = QLabel(
            task.get("title") or "Untitled task"
        )
        title.setObjectName("card_title")

        status = task.get("historical_status", "pending")

        status_names = {
            "completed": "Completed",
            "pending": "Unfinished",
            "archived": "Archived"
        }

        status_label = QLabel(
            status_names.get(status, status.title())
        )
        status_label.setObjectName("activity_category")

        top_row.addWidget(title)
        top_row.addStretch()
        top_row.addWidget(status_label)

        layout.addLayout(top_row)

        description_text = task.get("description") or ""

        if description_text:
            description = QLabel(description_text)
            description.setObjectName("card_subtitle")
            description.setWordWrap(True)
            layout.addWidget(description)

        allotted = task.get("allotted_minutes")

        if allotted:
            time_label = QLabel(
                f"Allotted time: {allotted} minutes"
            )
            time_label.setObjectName("card_extra")
            layout.addWidget(time_label)

        category = task.get("category")

        if category:
            category_label = QLabel(
                f"Category: {category}"
            )
            category_label.setObjectName("card_extra")
            layout.addWidget(category_label)

        self.daily_task_layout.addWidget(card)

    def clear_daily_tasks(self):
        while self.daily_task_layout.count():
            item = self.daily_task_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def clear_daily_summary(self):
        while self.daily_summary_layout.count():
            item = self.daily_summary_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    # ==================================================
    # DATE RANGES
    # ==================================================

    def get_date_range(self):
        selected = self.selected_date
        period = self.period_box.currentText()

        if period == "Daily":
            start = selected
            end = selected

        elif period == "Weekly":
            start = selected - timedelta(days=selected.weekday())
            end = start + timedelta(days=6)

        else:
            start = selected.replace(day=1)

            last_day = calendar.monthrange(
                selected.year,
                selected.month
            )[1]

            end = selected.replace(day=last_day)

        return start.isoformat(), end.isoformat()

    # ==================================================
    # SUMMARY
    # ==================================================

    def load_summary(self, selected_period=None):
        try:
            start, end = self.get_date_range()

            summary = self.repository.get_summary(start, end)

            self.period_label.setText(
                f"{start}  —  {end}"
            )

            self.clear_summary()

            cards = [
                ("Completed Tasks", summary["tasks_completed"]),
                ("Unfinished Tasks", summary["unfinished"]),
                ("Tasks Created", summary["tasks_created"]),
                ("Progress Updates", summary["progress_updates"]),
                ("Completion Rate", f'{summary["completion_rate"]}%'),
            ]

            for index, (label, value) in enumerate(cards):
                card = self.create_summary_card(label, value)
                self.summary_grid.addWidget(
                    card,
                    index // 3,
                    index % 3
                )

            self.load_trends()

        except Exception as error:
            self.period_label.setText(
                f"Could not load summary: {error}"
            )

    def create_summary_card(self, label, value):
        card = QFrame()
        card.setObjectName("summary_card")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(9)

        name = QLabel(label)
        name.setObjectName("summary_label")

        number = QLabel(str(value))
        number.setObjectName("summary_value")

        layout.addWidget(name)
        layout.addWidget(number)

        return card

    def clear_summary(self):
        while self.summary_grid.count():
            item = self.summary_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    # ==================================================
    # TRENDS
    # ==================================================

    def load_trends(self):
        today = self.selected_date
        period = self.period_box.currentText()

        buckets = []

        if period == "Daily":
            for offset in range(6, -1, -1):
                day = today - timedelta(days=offset)
                buckets.append((day.strftime("%a"), day, day))

        elif period == "Weekly":
            current_monday = (
                today - timedelta(days=today.weekday())
            )

            for offset in range(6, -1, -1):
                start = current_monday - timedelta(weeks=offset)
                end = start + timedelta(days=6)
                buckets.append((start.strftime("%d %b"), start, end))

        else:
            current_month = today.replace(day=1)

            for offset in range(5, -1, -1):
                month_number = current_month.month - 1 - offset

                year = current_month.year + month_number // 12
                month = month_number % 12 + 1

                start = date(year, month, 1)

                last_day = calendar.monthrange(year, month)[1]
                end = date(year, month, last_day)

                buckets.append((start.strftime("%b"), start, end))

        start_date = buckets[0][1].isoformat()
        end_date = buckets[-1][2].isoformat()

        completion_dates = self.repository.get_completion_dates(
            start_date, end_date
        )

        progress_dates = self.repository.get_progress_dates(
            start_date, end_date
        )

        def count_by_bucket(dates):
            parsed_dates = [
                datetime.strptime(value, "%Y-%m-%d").date()
                for value in dates if value
            ]

            return [
                sum(
                    1 for activity_date in parsed_dates
                    if bucket_start <= activity_date <= bucket_end
                )
                for label, bucket_start, bucket_end in buckets
            ]

        labels = [bucket[0] for bucket in buckets]

        self.completion_chart.set_data(
            labels,
            count_by_bucket(completion_dates)
        )

        self.progress_chart.set_data(
            labels,
            count_by_bucket(progress_dates)
        )

    # ==================================================
    # DAILY ACTIVITY TIMELINE
    # ==================================================

    def load_daily_activity(self):
        try:
            result = self.repository.get_activity_for_date(
                self.selected_date.isoformat()
            )

            self.activities = []

            for event in result.get("tasks", []):
                event_type = event.get("event_type", "Task activity")
                details = event.get("event_details") or ""

                if event_type == "rescheduled":
                    try:
                        data = json.loads(details)

                        old_date = data.get("old_scheduled_date")
                        new_date = data.get("new_scheduled_date")

                        if old_date:
                            old_date = date.fromisoformat(
                                str(old_date)[:10]
                            ).strftime("%d %B %Y")

                        if new_date:
                            new_date = date.fromisoformat(
                                str(new_date)[:10]
                            ).strftime("%d %B %Y")

                        details = (
                            f"Previous date: {old_date or 'Not set'}\n"
                            f"New date: {new_date or 'Not set'}"
                        )

                    except (ValueError, TypeError, json.JSONDecodeError):
                        details = "Task schedule changed."

                    event_name = "Task rescheduled"

                else:
                    event_name = event_type.replace("_", " ").title()

                self.activities.append({
                    "type": "Tasks",
                    "title": event.get("task_title") or "Unknown task",
                    "event": event_name,
                    "description": details,
                    "timestamp": event.get("event_at") or ""
                })

            for event in result.get("progress", []):
                self.activities.append({
                    "type": "Progress",
                    "title": event.get("item_title") or "Unknown item",
                    "section": event.get("section_name") or "Unknown section",
                    "event": "Progress updated",
                    "description": event.get("update_description") or "",
                    "old_progress": event.get("old_progress", 0),
                    "new_progress": event.get("new_progress", 0),
                    "timestamp": event.get("updated_at") or ""
                })

            self.activities.sort(
                key=lambda activity: activity["timestamp"],
                reverse=True
            )

            self.apply_filter(self.filter_box.currentText())

        except Exception as error:
            self.show_error(error)

    def load_history(self):
        self.load_summary()
        self.load_daily_view()
        self.load_daily_activity()

    def clear_activities(self):
        while self.activity_layout.count():
            item = self.activity_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def apply_filter(self, selected_filter):
        self.clear_activities()

        if selected_filter == "All Activity":
            filtered = self.activities
        else:
            filtered = [
                activity for activity in self.activities
                if activity["type"] == selected_filter
            ]

        self.activity_count.setText(
            f"{len(filtered)} activity records"
        )

        if not filtered:
            message = QLabel(
                "No activity recorded on this day."
            )
            message.setObjectName("empty_message")
            self.activity_layout.addWidget(message)
            return

        for activity in filtered:
            self.create_activity_card(activity)

    def create_activity_card(self, activity):
        card = QFrame()
        card.setObjectName("activity_card")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 15, 18, 15)
        layout.setSpacing(8)

        top_row = QHBoxLayout()

        title = QLabel(activity["title"])
        title.setObjectName("card_title")

        category = QLabel(activity["type"])
        category.setObjectName("activity_category")

        top_row.addWidget(title)
        top_row.addStretch()
        top_row.addWidget(category)

        layout.addLayout(top_row)

        event_label = QLabel(activity["event"])
        event_label.setObjectName("card_subtitle")
        layout.addWidget(event_label)

        if activity["type"] == "Progress":
            section_label = QLabel(
                f"Collection: {activity['section']}"
            )
            section_label.setObjectName("card_extra")

            progress_label = QLabel(
                f"{activity['old_progress']}%  →  "
                f"{activity['new_progress']}%"
            )
            progress_label.setObjectName("progress_change")

            layout.addWidget(section_label)
            layout.addWidget(progress_label)

        if activity["description"]:
            description = QLabel(str(activity["description"]))
            description.setObjectName("card_subtitle")
            description.setWordWrap(True)
            layout.addWidget(description)

        timestamp = QLabel(activity["timestamp"])
        timestamp.setObjectName("card_extra")
        layout.addWidget(timestamp)

        self.activity_layout.addWidget(card)

    def show_error(self, error):
        self.clear_activities()

        message = QLabel(
            f"Could not load history:\n{error}"
        )
        message.setObjectName("empty_message")
        message.setWordWrap(True)

        self.activity_layout.addWidget(message)
