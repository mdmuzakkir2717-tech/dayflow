from PySide6.QtCore import QTimer

from database.db import get_connection
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QHBoxLayout,
    QStackedWidget
)

from ui.components.navigation import Navigation

from ui.pages.my_day import MyDayPage
from ui.pages.collections import CollectionsPage
from ui.pages.section_details import SectionDetailsPage
from ui.pages.history import HistoryPage
from ui.pages.settings import SettingsPage


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("DayFlow")
        self.resize(1100, 700)
        self.setMinimumSize(850, 550)

        self.setup_ui()
                # Monitor changes made by the independent widget process.
        self.sync_connection = get_connection()

        self.last_data_version = self.sync_connection.execute(
            "PRAGMA data_version"
        ).fetchone()[0]

        self.sync_timer = QTimer(self)
        self.sync_timer.timeout.connect(
            self.check_external_changes
        )
        self.sync_timer.start(1000)

    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.navigation = Navigation()
        self.pages = QStackedWidget()

        self.my_day_page = MyDayPage()
        self.collections_page = CollectionsPage()
        self.history_page = HistoryPage()
        self.settings_page = SettingsPage()
        self.section_details_page = SectionDetailsPage()

        self.pages.addWidget(self.my_day_page)
        self.pages.addWidget(self.collections_page)
        self.pages.addWidget(self.history_page)
        self.pages.addWidget(self.settings_page)
        self.pages.addWidget(self.section_details_page)

        main_layout.addWidget(self.navigation)
        main_layout.addWidget(self.pages, 1)

        self.navigation.page_changed.connect(
            self.change_page
        )

        self.collections_page.section_selected.connect(
            self.open_section
        )

        self.section_details_page.back_requested.connect(
            self.close_section
        )

        self.pages.setCurrentIndex(0)

    def change_page(self, index):
        self.pages.setCurrentIndex(index)

        # Refresh History whenever the user opens it.
        if self.pages.widget(index) is self.history_page:
            self.history_page.load_history()

    def refresh_task_views(self):
        # Refresh My Day
        self.my_day_page.load_data()

        # Refresh History
        self.history_page.load_history()

    def open_section(self, section_id):
        self.section_details_page.load_section(section_id)
        self.pages.setCurrentWidget(self.section_details_page)

    def close_section(self):
        self.pages.setCurrentWidget(self.collections_page)
    def check_external_changes(self):
        current_version = self.sync_connection.execute(
            "PRAGMA data_version"
        ).fetchone()[0]

        if current_version != self.last_data_version:
            self.last_data_version = current_version
            self.refresh_task_views()
    def closeEvent(self, event):
        self.sync_timer.stop()
        self.sync_connection.close()
        event.accept()