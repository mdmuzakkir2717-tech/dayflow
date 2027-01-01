
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QMessageBox
)


class SectionDialog(QDialog):

    def __init__(self, parent=None, section=None):
        super().__init__(parent)

        self.section = section
        self.is_editing = section is not None

        self.setWindowTitle(
            "Edit Section" if self.is_editing else "Add Section"
        )
        self.setMinimumWidth(350)

        self.setup_ui()

        if self.is_editing:
            self.name_input.setText(section["name"])

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(15)

        heading = QLabel(
            "Edit section" if self.is_editing
            else "Create a new section"
        )
        heading.setObjectName("dialog_title")

        layout.addWidget(heading)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText(
            "For example: Projects, Books, Learning..."
        )

        layout.addWidget(self.name_input)

        buttons = QHBoxLayout()

        cancel_button = QPushButton("Cancel")
        save_button = QPushButton(
            "Save Changes" if self.is_editing else "Create Section"
        )

        save_button.setObjectName("primary_button")

        cancel_button.clicked.connect(self.reject)
        save_button.clicked.connect(self.validate_and_accept)

        buttons.addStretch()
        buttons.addWidget(cancel_button)
        buttons.addWidget(save_button)

        layout.addLayout(buttons)

    def validate_and_accept(self):
        if not self.name_input.text().strip():
            QMessageBox.warning(
                self,
                "Missing name",
                "Please enter a section name."
            )
            return

        self.accept()

    def get_section_name(self):
        return self.name_input.text().strip()
