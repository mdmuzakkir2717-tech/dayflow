
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QComboBox,
    QCheckBox,
    QPushButton,
    QFrame,
    QScrollArea,
    QSizePolicy,
    QMessageBox
)

from PySide6.QtCore import Signal, Qt

from database.settings_repository import SettingsRepository


class SettingsPage(QWidget):

    desktop_widget_changed = Signal(bool)
    appearance_changed = Signal(str, str)

    def __init__(self):
        super().__init__()

        self.settings_repository = SettingsRepository()

        self.setup_ui()
        self.load_settings()

    def create_card(self, title_text, description_text):
        card = QFrame()
        card.setObjectName("settings_card")
        card.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Minimum
        )

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(22, 20, 22, 20)
        card_layout.setSpacing(14)

        title = QLabel(title_text)
        title.setObjectName("section_title")
        title.setWordWrap(True)
        title.setMinimumHeight(28)

        description = QLabel(description_text)
        description.setObjectName("settings_description")
        description.setWordWrap(True)
        description.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Minimum
        )

        card_layout.addWidget(title)
        card_layout.addWidget(description)

        return card, card_layout

    def create_setting_row(self, label_text, combo):
        row = QHBoxLayout()
        row.setSpacing(20)

        label = QLabel(label_text)
        label.setMinimumWidth(150)
        label.setMinimumHeight(36)
        label.setWordWrap(True)
        label.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Minimum
        )

        combo.setMinimumWidth(180)
        combo.setMinimumHeight(38)
        combo.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Fixed
        )

        row.addWidget(label, 1)
        row.addWidget(combo, 1)

        return row

    def setup_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # Scroll area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff
        )

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(35, 30, 35, 30)
        content_layout.setSpacing(20)

        # Page heading
        title = QLabel("Settings")
        title.setObjectName("page_title")
        title.setMinimumHeight(40)

        subtitle = QLabel(
            "Customize your DayFlow experience."
        )
        subtitle.setObjectName("page_subtitle")
        subtitle.setWordWrap(True)
        subtitle.setMinimumHeight(28)

        content_layout.addWidget(title)
        content_layout.addWidget(subtitle)

        # Appearance
        appearance_card, appearance_layout = self.create_card(
            "Appearance",
            "Personalize the colours and overall look of DayFlow."
        )

        self.theme_input = QComboBox()
        self.theme_input.addItems([
            "Midnight Gold",
            "Dark",
            "Light"
        ])

        self.accent_input = QComboBox()
        self.accent_input.addItems([
            "Gold",
            "Blue",
            "Purple",
            "Green"
        ])

        appearance_layout.addLayout(
            self.create_setting_row(
                "Application theme",
                self.theme_input
            )
        )

        appearance_layout.addLayout(
            self.create_setting_row(
                "Accent colour",
                self.accent_input
            )
        )

        content_layout.addWidget(appearance_card)

        # Task preferences
        task_card, task_layout = self.create_card(
            "Task Preferences",
            "Choose the defaults used when creating new tasks."
        )

        self.priority_input = QComboBox()
        self.priority_input.addItems([
            "Low",
            "Normal",
            "High"
        ])

        self.repeat_input = QComboBox()
        self.repeat_input.addItem(
            "Does not repeat",
            "none"
        )
        self.repeat_input.addItem(
            "Every day",
            "daily"
        )

        task_layout.addLayout(
            self.create_setting_row(
                "Default priority",
                self.priority_input
            )
        )

        task_layout.addLayout(
            self.create_setting_row(
                "Default repeat",
                self.repeat_input
            )
        )

        content_layout.addWidget(task_card)

        # Desktop widget
        widget_card, widget_layout = self.create_card(
            "Desktop Widget",
            "Show or hide the floating DayFlow widget on your desktop."
        )

        self.widget_enabled = QCheckBox(
            "Enable floating desktop widget"
        )
        self.widget_enabled.setMinimumHeight(36)
        self.widget_enabled.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Minimum
        )

        widget_layout.addWidget(self.widget_enabled)

        content_layout.addWidget(widget_card)

        # Save button
        button_layout = QHBoxLayout()
        button_layout.addStretch()

        self.save_button = QPushButton("Save Settings")
        self.save_button.setObjectName("primary_button")
        self.save_button.setMinimumHeight(42)
        self.save_button.setMinimumWidth(150)
        self.save_button.setCursor(Qt.PointingHandCursor)
        self.save_button.clicked.connect(
            self.save_settings
        )

        button_layout.addWidget(self.save_button)
        content_layout.addLayout(button_layout)

        content_layout.addStretch()

        scroll.setWidget(content)
        root_layout.addWidget(scroll)

        # Live appearance preview
        self.theme_input.currentTextChanged.connect(
            self.preview_appearance
        )
        self.accent_input.currentTextChanged.connect(
            self.preview_appearance
        )

    def load_settings(self):
        priority = self.settings_repository.get_setting(
            "default_task_priority",
            "normal"
        )

        index = self.priority_input.findText(
            priority.capitalize()
        )

        if index >= 0:
            self.priority_input.setCurrentIndex(index)

        repeat = self.settings_repository.get_setting(
            "default_task_repeat",
            "none"
        )

        index = self.repeat_input.findData(repeat)

        if index >= 0:
            self.repeat_input.setCurrentIndex(index)

        widget_enabled = self.settings_repository.get_setting(
            "desktop_widget_enabled",
            "true"
        )

        self.widget_enabled.setChecked(
            widget_enabled.lower() == "true"
        )

        theme = self.settings_repository.get_setting(
            "appearance_theme",
            "Midnight Gold"
        )

        accent = self.settings_repository.get_setting(
            "appearance_accent",
            "Gold"
        )

        index = self.theme_input.findText(theme)

        if index >= 0:
            self.theme_input.setCurrentIndex(index)

        index = self.accent_input.findText(accent)

        if index >= 0:
            self.accent_input.setCurrentIndex(index)

        self.preview_appearance()

    def preview_appearance(self):
        self.appearance_changed.emit(
            self.theme_input.currentText(),
            self.accent_input.currentText()
        )

    def save_settings(self):
        try:
            self.settings_repository.set_setting(
                "default_task_priority",
                self.priority_input.currentText().lower()
            )

            self.settings_repository.set_setting(
                "default_task_repeat",
                self.repeat_input.currentData()
            )

            enabled = self.widget_enabled.isChecked()
            print("DEBUG - Widget checkbox:", enabled)
            self.settings_repository.set_setting(
                "desktop_widget_enabled",
                str(enabled).lower()
            )
            from database.db import DB_PATH

            print("DEBUG - Database path:", DB_PATH)
            print(
                "DEBUG - Saved value:",
                self.settings_repository.get_setting("desktop_widget_enabled")
            )

            theme = self.theme_input.currentText()
            accent = self.accent_input.currentText()

            self.settings_repository.set_setting(
                "appearance_theme",
                theme
            )

            self.settings_repository.set_setting(
                "appearance_accent",
                accent
            )

            self.desktop_widget_changed.emit(enabled)
            self.appearance_changed.emit(theme, accent)

            QMessageBox.information(
                self,
                "Settings Saved",
                "Your settings have been saved successfully."
            )

        except Exception as error:
            QMessageBox.critical(
                self,
                "Settings Error",
                f"Could not save settings:\n{error}"
            )
