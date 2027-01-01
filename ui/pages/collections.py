
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QFrame,
    QMessageBox,
    QSizePolicy,
    QScrollArea
)
from PySide6.QtCore import Qt, Signal, QSize

import qtawesome as qta

from database.repositories.section_repository import SectionRepository
from ui.components.section_dialog import SectionDialog


class CollectionsPage(QWidget):

    section_selected = Signal(int)

    def __init__(self):
        super().__init__()

        self.repository = SectionRepository()

        self.setup_ui()
        self.load_sections()

    # ==================================================
    # UI SETUP
    # ==================================================

    
    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(35, 30, 35, 30)
        main_layout.setSpacing(25)

        header = QHBoxLayout()

        title_layout = QVBoxLayout()
        title_layout.setSpacing(5)

        title = QLabel("Collections")
        title.setObjectName("page_title")

        subtitle = QLabel(
            "Organize your projects, books, learning and more."
        )
        subtitle.setObjectName("page_subtitle")

        title_layout.addWidget(title)
        title_layout.addWidget(subtitle)

        header.addLayout(title_layout)
        header.addStretch()

        self.add_button = QPushButton("+ Add Section")
        self.add_button.setObjectName("primary_button")
        self.add_button.setCursor(Qt.PointingHandCursor)
        self.add_button.clicked.connect(self.add_section)

        header.addWidget(self.add_button)

        main_layout.addLayout(header)

        # Scrollable collections area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)

        self.sections_grid = QGridLayout()
        self.sections_grid.setHorizontalSpacing(16)
        self.sections_grid.setVerticalSpacing(16)

        for column in range(2):
            self.sections_grid.setColumnStretch(column, 1)

        content_layout.addLayout(self.sections_grid)
        content_layout.addStretch()

        scroll.setWidget(content)
        main_layout.addWidget(scroll, 1)


    # ==================================================
    # LOAD SECTIONS
    # ==================================================

    def clear_grid(self):
        while self.sections_grid.count():
            item = self.sections_grid.takeAt(0)

            widget = item.widget()

            if widget:
                widget.deleteLater()

    def load_sections(self):
        self.clear_grid()

        sections = self.repository.get_all_sections()

        if not sections:
            message = QLabel(
                "No collections yet. Create your first section!"
            )
            message.setObjectName("empty_message")

            self.sections_grid.addWidget(message, 0, 0)
            return

        columns = 2

        for index, section in enumerate(sections):
            card = self.create_section_card(section)

            row = index // columns
            column = index % columns

            self.sections_grid.addWidget(card, row, column)

    # ==================================================
    # ICON BUTTON
    # ==================================================

    def create_icon_button(self, icon_name, tooltip, callback):
        button = QPushButton()

        button.setObjectName("collection_icon_button")
        button.setFixedSize(29, 29)
        button.setIcon(
            qta.icon(icon_name, color="#AAB5CA")
        )
        button.setIconSize(QSize(15, 15))
        button.setToolTip(tooltip)
        button.setCursor(Qt.PointingHandCursor)

        button.clicked.connect(callback)

        return button

    # ==================================================
    # SECTION CARD
    # ==================================================

    def create_section_card(self, section):
        card = QFrame()
        card.setObjectName("section_card")
        card.setCursor(Qt.PointingHandCursor)
        card.setMinimumHeight(85)
        card.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Fixed
        )

        layout = QHBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(10)

        # Section initial
        icon = QLabel(section["icon_letter"])
        icon.setObjectName("section_icon")
        icon.setAlignment(Qt.AlignCenter)
        icon.setFixedSize(45, 45)

        # Section information
        info = QVBoxLayout()
        info.setSpacing(4)

        name = QLabel(section["name"])
        name.setObjectName("card_title")
        name.setWordWrap(True)
        name.setMinimumWidth(0)
        name.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Preferred
        )

        subtitle = QLabel("Open collection")
        subtitle.setObjectName("card_extra")

        info.addWidget(name)
        info.addWidget(subtitle)

        layout.addWidget(icon)
        layout.addLayout(info, 1)

        section_id = section["id"]

        # Edit
        edit_button = self.create_icon_button(
            "fa5s.edit",
            "Edit section",
            lambda checked=False, current=section:
                self.edit_section(current)
        )

        # Archive
        archive_button = self.create_icon_button(
            "fa5s.archive",
            "Archive section",
            lambda checked=False, sid=section_id:
                self.archive_section(sid)
        )

        # Permanent delete
        delete_button = self.create_icon_button(
            "fa5s.trash-alt",
            "Permanently delete section",
            lambda checked=False, current=section:
                self.delete_section(current)
        )

        # Open
        open_button = self.create_icon_button(
            "fa5s.folder-open",
            "Open collection",
            lambda checked=False, sid=section_id:
                self.section_selected.emit(sid)
        )

        layout.addWidget(edit_button)
        layout.addWidget(archive_button)
        layout.addWidget(delete_button)
        layout.addWidget(open_button)

        # Clicking the card opens the collection.
        card.mousePressEvent = (
            lambda event, sid=section_id:
                self.section_selected.emit(sid)
            if event.button() == Qt.LeftButton else None
        )

        return card

    # ==================================================
    # ADD SECTION
    # ==================================================

    def add_section(self):
        dialog = SectionDialog(self)

        if dialog.exec():
            try:
                self.repository.add_section(
                    dialog.get_section_name()
                )

                self.load_sections()

            except Exception as error:
                QMessageBox.critical(
                    self,
                    "Error",
                    f"Could not create section:\n{error}"
                )

    # ==================================================
    # EDIT SECTION
    # ==================================================

    def edit_section(self, section):
        dialog = SectionDialog(self, section)

        if dialog.exec():
            try:
                self.repository.update_section(
                    section["id"],
                    name=dialog.get_section_name()
                )

                self.load_sections()

            except Exception as error:
                QMessageBox.critical(
                    self,
                    "Error",
                    f"Could not update section:\n{error}"
                )

    # ==================================================
    # ARCHIVE SECTION
    # ==================================================

    def archive_section(self, section_id):
        answer = QMessageBox.question(
            self,
            "Archive Section",
            (
                "Are you sure you want to archive this section?\n\n"
                "Its items and progress history will be preserved."
            ),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if answer != QMessageBox.Yes:
            return

        try:
            self.repository.archive_section(section_id)
            self.load_sections()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Error",
                f"Could not archive section:\n{error}"
            )

    # ==================================================
    # PERMANENT DELETE
    # ==================================================

    def delete_section(self, section):
        answer = QMessageBox.question(
            self,
            "Permanently Delete Section",
            (
                f"Are you sure you want to permanently delete "
                f"'{section['name']}'?\n\n"
                "All items inside this section and their progress "
                "history will also be permanently deleted.\n\n"
                "This action cannot be undone."
            ),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if answer != QMessageBox.Yes:
            return

        try:
            self.repository.delete_section(section["id"])
            self.load_sections()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Deletion Failed",
                f"Could not permanently delete section:\n{error}"
            )
