
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QTextEdit,
    QPushButton,
    QMessageBox
)


class ItemDialog(QDialog):

    def __init__(self, parent=None, item=None):
        super().__init__(parent)

        self.item = item
        self.is_editing = item is not None

        self.setWindowTitle(
            "Edit Item" if self.is_editing else "Add Item"
        )
        self.setMinimumWidth(400)

        self.setup_ui()

        if self.is_editing:
            self.title_input.setText(item["title"])
            self.description_input.setPlainText(
                item["description"] or ""
            )

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        heading = QLabel(
            "Edit item" if self.is_editing else "Create a new item"
        )
        heading.setObjectName("dialog_title")
        layout.addWidget(heading)

        layout.addWidget(QLabel("Name"))

        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Enter item name")
        layout.addWidget(self.title_input)

        layout.addWidget(QLabel("Description"))

        self.description_input = QTextEdit()
        self.description_input.setPlaceholderText(
            "Describe this item..."
        )
        self.description_input.setMaximumHeight(120)
        layout.addWidget(self.description_input)

        buttons = QHBoxLayout()

        cancel_button = QPushButton("Cancel")
        save_button = QPushButton(
            "Save Changes" if self.is_editing else "Add Item"
        )

        save_button.setObjectName("primary_button")

        cancel_button.clicked.connect(self.reject)
        save_button.clicked.connect(self.validate_and_accept)

        buttons.addStretch()
        buttons.addWidget(cancel_button)
        buttons.addWidget(save_button)

        layout.addLayout(buttons)

    def validate_and_accept(self):
        if not self.title_input.text().strip():
            QMessageBox.warning(
                self,
                "Missing name",
                "Please enter an item name."
            )
            return

        self.accept()

    def get_item_data(self):
        return {
            "title": self.title_input.text().strip(),
            "description": self.description_input.toPlainText().strip()
        }
