
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFrame,
    QMessageBox,
    QDialog,
    QSlider,
    QTextEdit,
    QScrollArea
)
import qtawesome as qta
from PySide6.QtCore import QSize
from PySide6.QtCore import Qt, Signal

from database.repositories.section_repository import SectionRepository
from database.repositories.progress_repository import ProgressRepository
from ui.components.item_dialog import ItemDialog


class ProgressDialog(QDialog):

    def __init__(self, parent=None, current_progress=0):
        super().__init__(parent)

        self.setWindowTitle("Update Progress")
        self.setMinimumWidth(380)

        layout = QVBoxLayout(self)
        layout.setSpacing(15)

        layout.addWidget(QLabel("Progress percentage"))

        self.value_label = QLabel(f"{current_progress}%")
        self.value_label.setAlignment(Qt.AlignCenter)
        self.value_label.setStyleSheet(
            "font-size: 28px; font-weight: bold; color: #A9B9FF;"
        )

        layout.addWidget(self.value_label)

        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, 100)
        self.slider.setValue(current_progress)
        self.slider.valueChanged.connect(
            lambda value: self.value_label.setText(f"{value}%")
        )

        layout.addWidget(self.slider)

        layout.addWidget(QLabel("What changed?"))

        self.note_input = QTextEdit()
        self.note_input.setPlaceholderText(
            "Describe your progress update..."
        )
        self.note_input.setMaximumHeight(100)

        layout.addWidget(self.note_input)

        buttons = QHBoxLayout()

        cancel_button = QPushButton("Cancel")
        save_button = QPushButton("Save Progress")
        save_button.setObjectName("primary_button")

        cancel_button.clicked.connect(self.reject)
        save_button.clicked.connect(self.accept)

        buttons.addStretch()
        buttons.addWidget(cancel_button)
        buttons.addWidget(save_button)

        layout.addLayout(buttons)

    def get_data(self):
        return {
            "progress": self.slider.value(),
            "description": self.note_input.toPlainText().strip()
        }


class ProgressHistoryDialog(QDialog):

    def __init__(self, parent=None, item_title="", history=None):
        super().__init__(parent)

        self.setWindowTitle("Progress History")
        self.resize(520, 450)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        title = QLabel(item_title)
        title.setObjectName("page_title")
        layout.addWidget(title)

        subtitle = QLabel("Previous progress updates")
        subtitle.setObjectName("page_subtitle")
        layout.addWidget(subtitle)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        content = QWidget()
        history_layout = QVBoxLayout(content)
        history_layout.setSpacing(10)

        if not history:
            empty = QLabel("No progress updates recorded yet.")
            empty.setObjectName("empty_message")
            history_layout.addWidget(empty)

        else:
            for entry in history:
                card = QFrame()
                card.setObjectName("day_card")

                card_layout = QVBoxLayout(card)
                card_layout.setContentsMargins(15, 12, 15, 12)

                change = QLabel(
                    f"{entry['old_progress']}% → "
                    f"{entry['new_progress']}%"
                )
                change.setObjectName("card_title")

                note = QLabel(
                    entry["update_description"] or "No note added."
                )
                note.setObjectName("card_subtitle")
                note.setWordWrap(True)

                date = QLabel(entry["updated_at"])
                date.setObjectName("card_extra")

                card_layout.addWidget(change)
                card_layout.addWidget(note)
                card_layout.addWidget(date)

                history_layout.addWidget(card)

        history_layout.addStretch()

        scroll.setWidget(content)
        layout.addWidget(scroll)

        close_button = QPushButton("Close")
        close_button.clicked.connect(self.accept)

        layout.addWidget(close_button)


class SectionDetailsPage(QWidget):

    back_requested = Signal()

    def __init__(self):
        super().__init__()

        self.repository = SectionRepository()
        self.progress_repository = ProgressRepository()

        self.section_id = None

        self.setup_ui()

    
    def setup_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(35, 30, 35, 30)
        self.main_layout.setSpacing(20)

        header = QHBoxLayout()

        self.back_button = QPushButton("← Collections")
        self.back_button.setObjectName("nav_button")
        self.back_button.setCursor(Qt.PointingHandCursor)
        self.back_button.clicked.connect(self.back_requested.emit)

        header.addWidget(self.back_button)
        header.addStretch()

        self.add_button = QPushButton("+ Add Item")
        self.add_button.setObjectName("primary_button")
        self.add_button.setCursor(Qt.PointingHandCursor)
        self.add_button.clicked.connect(self.add_item)

        header.addWidget(self.add_button)

        self.main_layout.addLayout(header)

        self.title = QLabel("Section")
        self.title.setObjectName("page_title")

        self.subtitle = QLabel("Items in this collection")
        self.subtitle.setObjectName("page_subtitle")

        self.main_layout.addWidget(self.title)
        self.main_layout.addWidget(self.subtitle)

        # Scrollable collection items
        self.items_scroll = QScrollArea()
        self.items_scroll.setWidgetResizable(True)
        self.items_scroll.setFrameShape(QFrame.NoFrame)
        self.items_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff
        )
        self.items_scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarAsNeeded
        )

        content = QWidget()
        self.items_layout = QVBoxLayout(content)
        self.items_layout.setSpacing(12)
        self.items_layout.setContentsMargins(0, 5, 10, 5)

        self.items_layout.addStretch()

        self.items_scroll.setWidget(content)
        self.main_layout.addWidget(self.items_scroll, 1)


    def load_section(self, section_id):
        self.section_id = section_id

        section = self.repository.get_section_by_id(section_id)

        if not section:
            self.title.setText("Section not found")
            self.subtitle.setText("")
            self.load_items()
            return

        self.title.setText(section["name"])
        self.subtitle.setText("Manage the items in this collection")

        self.load_items()

    def clear_items(self):
        while self.items_layout.count():
            item = self.items_layout.takeAt(0)
            widget = item.widget()

            if widget:
                widget.deleteLater()

    
    def load_items(self):
        self.clear_items()

        if self.section_id is None:
            return

        items = self.repository.get_items(self.section_id)

        if not items:
            message = QLabel(
                "This section is empty. Add your first item!"
            )
            message.setObjectName("empty_message")
            self.items_layout.addWidget(message)
        else:
            for item in items:
                self.create_item_card(item)

        self.items_layout.addStretch()


    def create_item_card(self, item):
        card = QFrame()
        card.setObjectName("day_card")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 15, 18, 15)
        layout.setSpacing(10)

        top_row = QHBoxLayout()

        name = QLabel(item["title"])
        name.setObjectName("card_title")

        progress_label = QLabel(f"{item['progress']}%")
        progress_label.setObjectName("card_extra")

        top_row.addWidget(name)
        top_row.addStretch()
        top_row.addWidget(progress_label)

        layout.addLayout(top_row)

        description = QLabel(
            item["description"] or "No description added."
        )
        description.setObjectName("card_subtitle")
        description.setWordWrap(True)

        layout.addWidget(description)

        progress_bar = QFrame()
        progress_bar.setFixedHeight(7)
        progress_bar.setStyleSheet(
            "background-color: #303642; border-radius: 3px;"
        )

        bar_layout = QHBoxLayout(progress_bar)
        bar_layout.setContentsMargins(0, 0, 0, 0)
        bar_layout.setSpacing(0)

        filled = QFrame()
        filled.setStyleSheet(
            "background-color: #788FF5; border-radius: 3px;"
        )
        filled.setFixedWidth(0)

        bar_layout.addWidget(filled)
        bar_layout.addStretch()

        layout.addWidget(progress_bar)

        buttons = QHBoxLayout()
        buttons.setSpacing(8)

        def create_action_button(icon_name, tooltip):
            button = QPushButton()
            button.setFixedSize(32, 32)
            button.setIcon(
                qta.icon(icon_name, color="#AAB5CA")
            )
            button.setIconSize(QSize(16, 16))
            button.setToolTip(tooltip)
            button.setCursor(Qt.PointingHandCursor)
            button.setObjectName("collection_icon_button")
            return button

        progress_button = create_action_button(
            "fa5s.chart-line", "Update Progress"
        )

        history_button = create_action_button(
            "fa5s.history", "View History"
        )

        edit_button = create_action_button(
            "fa5s.edit", "Edit Item"
        )

        archive_button = create_action_button(
            "fa5s.archive", "Archive Item"
        )

        delete_button = create_action_button(
            "fa5s.trash-alt", "Delete Permanently"
        )

        progress_button.clicked.connect(
            lambda checked=False, current=item:
                self.update_progress(current)
        )

        edit_button.clicked.connect(
            lambda checked=False, current=item:
                self.edit_item(current)
        )

        archive_button.clicked.connect(
            lambda checked=False, item_id=item["id"]:
                self.archive_item(item_id)
        )

        delete_button.clicked.connect(
            lambda checked=False, current=item:
                self.delete_item(current)
        )

        history_button.clicked.connect(
            lambda checked=False, current=item:
                self.view_progress_history(current)
        )

        buttons.addWidget(progress_button)
        buttons.addWidget(history_button)
        buttons.addStretch()
        buttons.addWidget(edit_button)
        buttons.addWidget(archive_button)
        buttons.addWidget(delete_button)

        layout.addLayout(buttons)

        self.items_layout.addWidget(card)

        def update_bar_width():
            available_width = progress_bar.width()
            filled.setFixedWidth(
                int(available_width * item["progress"] / 100)
            )

        progress_bar.showEvent = (
            lambda event: update_bar_width()
        )

    def add_item(self):
        dialog = ItemDialog(self)

        if dialog.exec():
            try:
                data = dialog.get_item_data()

                self.repository.add_item(
                    self.section_id,
                    data["title"],
                    data["description"]
                )

                self.load_items()

            except Exception as error:
                QMessageBox.critical(
                    self,
                    "Error",
                    f"Could not add item:\n{error}"
                )

    def edit_item(self, item):
        dialog = ItemDialog(self, item)

        if dialog.exec():
            try:
                data = dialog.get_item_data()

                self.repository.update_item(
                    item["id"],
                    title=data["title"],
                    description=data["description"]
                )

                self.load_items()

            except Exception as error:
                QMessageBox.critical(
                    self,
                    "Error",
                    f"Could not update item:\n{error}"
                )

    def archive_item(self, item_id):
        answer = QMessageBox.question(
            self,
            "Archive Item",
            "Are you sure you want to archive this item?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if answer != QMessageBox.Yes:
            return

        try:
            self.repository.archive_item(item_id)
            self.load_items()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Error",
                f"Could not archive item:\n{error}"
            )

    def delete_item(self, item):
        answer = QMessageBox.question(
            self,
            "Permanently Delete Item",
            (
                f"Are you sure you want to permanently delete "
                f"'{item['title']}'?\n\n"
                "This will also permanently delete all progress "
                "history associated with this item.\n\n"
                "This action cannot be undone."
            ),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if answer != QMessageBox.Yes:
            return

        try:
            self.repository.delete_item(item["id"])
            self.load_items()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Deletion Failed",
                f"Could not permanently delete item:\n{error}"
            )

    def update_progress(self, item):
        dialog = ProgressDialog(
            self,
            item["progress"]
        )

        if dialog.exec():
            try:
                data = dialog.get_data()

                self.progress_repository.update_progress(
                    item["id"],
                    data["progress"],
                    data["description"]
                )

                self.load_items()

            except Exception as error:
                QMessageBox.critical(
                    self,
                    "Error",
                    f"Could not update progress:\n{error}"
                )

    def view_progress_history(self, item):
        try:
            history = self.progress_repository.get_progress_history(
                item["id"]
            )

            dialog = ProgressHistoryDialog(
                self,
                item["title"],
                history
            )

            dialog.exec()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Error",
                f"Could not load progress history:\n{error}"
            )
