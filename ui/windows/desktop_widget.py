from datetime import date
from pathlib import Path
import sys
import subprocess
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFrame,
    QScrollArea,
    QSizePolicy,
    QMessageBox,
    QStackedWidget
)
from database.settings_repository import SettingsRepository
from PySide6.QtCore import Qt, Signal, QSize, QRect, QTimer
from PySide6.QtGui import (
    QIcon, QRegion, QPixmap, QPainter, QPainterPath, QColor
)

from database.repositories.task_repository import TaskRepository
from database.repositories.schedule_repository import ScheduleRepository
from database.repositories.section_repository import SectionRepository


def get_logo_path(accent="Gold"):
    """Return the halo logo that matches the accent colour."""
    name = str(accent).lower()
    if name not in ("blue", "gold", "green", "purple"):
        name = "gold"

    file_name = f"dayflow_{name}.png"

    for folder in Path(__file__).resolve().parents:
        path = folder / "assets" / "branding" / file_name
        if path.exists():
            return path

    return Path("assets") / "branding" / file_name


def get_launcher_icon(accent="Gold"):
    """Draw the halo logo on top of a black circle."""
    size = 256
    canvas = QPixmap(size, size)
    canvas.fill(Qt.transparent)

    circle = QPainterPath()
    circle.addEllipse(0, 0, size, size)

    painter = QPainter(canvas)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setRenderHint(QPainter.SmoothPixmapTransform)
    painter.fillPath(circle, QColor("black"))
    painter.setClipPath(circle)

    logo = QPixmap(str(get_logo_path(accent)))
    margin = 8
    painter.drawPixmap(
        QRect(margin, margin, size - 2 * margin, size - 2 * margin),
        logo
    )
    painter.end()

    return QIcon(canvas)


def get_logo_pixmap(accent="Gold", size=42):
    """Return the logo scaled smoothly, sharp on high-DPI screens."""
    screen = QApplication.primaryScreen()
    ratio = screen.devicePixelRatio() if screen else 1.0
    pixels = round(size * ratio)

    pixmap = QPixmap(str(get_logo_path(accent)))
    if pixmap.isNull():
        return pixmap

    pixmap = pixmap.scaled(
        pixels, pixels, Qt.KeepAspectRatio, Qt.SmoothTransformation
    )
    pixmap.setDevicePixelRatio(ratio)
    return pixmap

class DragHandle(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.drag_position = None

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.drag_position = (
                event.globalPosition().toPoint()
                - self.window().frameGeometry().topLeft()
            )
            event.accept()

    def mouseMoveEvent(self, event):
        if self.drag_position is not None:
            if event.buttons() & Qt.LeftButton:
                self.window().move(
                    event.globalPosition().toPoint()
                    - self.drag_position
                )
                event.accept()

    def mouseReleaseEvent(self, event):
        self.drag_position = None


class LauncherButton(QPushButton):

    def __init__(self, parent=None):
        super().__init__(parent)

        # A slightly larger circular launcher, with the image clipped to the
        # same round shape so transparent-window corners cannot look square.
        self.setFixedSize(68, 68)
        self.setIconSize(QSize(64, 64))
        self.setCursor(Qt.OpenHandCursor)
        self.drag_position = None
        self.press_global_position = None
        self.dragged = False
        self.setMask(QRegion(0, 0, 68, 68, QRegion.Ellipse))

        self.setStyleSheet("""
            QPushButton {
                background: transparent;
                border: none;
                padding: 0;
            }

            QPushButton:hover {
                background: rgba(255, 255, 255, 18);
                border: 1px solid rgba(255, 255, 255, 35);
                border-radius: 34px;
            }

            QPushButton:pressed {
                background: rgba(255, 255, 255, 28);
                border-radius: 34px;
            }
        """)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.drag_position = (
                event.globalPosition().toPoint()
                - self.window().frameGeometry().topLeft()
            )
            self.press_global_position = event.globalPosition().toPoint()
            self.dragged = False
            self.setCursor(Qt.ClosedHandCursor)

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if (
            self.drag_position is not None
            and event.buttons() & Qt.LeftButton
        ):
            current_position = event.globalPosition().toPoint()

            if self.press_global_position is not None:
                distance = (
                    current_position - self.press_global_position
                ).manhattanLength()
                if distance >= QApplication.startDragDistance():
                    self.dragged = True

            if self.dragged:
                self.window().move(
                    current_position - self.drag_position
                )
                self.setDown(False)
                event.accept()
                return

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        was_dragged = self.dragged
        self.drag_position = None
        self.press_global_position = None
        self.setCursor(Qt.OpenHandCursor)

        if was_dragged:
            # Do not let Qt emit clicked() after a drag; that would expand
            # the widget at the end of moving it.
            self.setDown(False)
            self.dragged = False
            event.accept()
            return

        self.dragged = False
        super().mouseReleaseEvent(event)


class DesktopWidget(QWidget):

    task_updated = Signal()

    def __init__(self, main_window=None):
        super().__init__()

        self.main_window = main_window

        self.task_repository = TaskRepository()
        self.schedule_repository = ScheduleRepository()
        self.section_repository = SectionRepository()
        self.settings_repository = SettingsRepository()
        self.expanded = False
        self.drag_position = None
        self.collapsed_position = None

        self.current_section_id = None
        self.header_logo_labels = []

        self.setWindowFlags(
            Qt.Window
            | Qt.FramelessWindowHint
            | Qt.Tool
        )

        self.setAttribute(Qt.WA_TranslucentBackground)

        self.setup_ui()

        self.setFixedSize(104, 104)

        screen = QApplication.primaryScreen()

        if screen:
            available = screen.availableGeometry()

            self.move(
                available.right() - self.width() - 25,
                available.bottom() - self.height() - 65
            )
                # Periodically synchronize with the dashboard through SQLite.
        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(
            self.check_external_changes
        )
        self.refresh_timer.start(5000)

    # --------------------------------------------------
    # APPEARANCE
    # --------------------------------------------------

    def apply_appearance(self, theme="Midnight Gold", accent="Gold"):
        """Recolour every widget using the selected DayFlow appearance."""
        from ui.styles.theme_manager import THEMES, ACCENTS

        self._appearance = (theme, accent)

        # Refresh the launcher logo and both expanded-widget header logos.
        if hasattr(self, "launcher"):
            self.launcher.setIcon(get_launcher_icon(accent))

        for logo_label in getattr(self, "header_logo_labels", []):
            logo_label.setPixmap(get_logo_pixmap(accent, 42))

        # Keep the original QSS for each widget. Every preview is generated
        # from that original, so switching themes never compounds replacements.
        accent_tokens = {
            "#F5C95D": "@ACCENT_MAIN@",
            "#FFD978": "@ACCENT_HOVER@",
            "#F5D98A": "@ACCENT_PALE@",
            "#403824": "@ACCENT_SURFACE@",
            "#49412D": "@ACCENT_SELECTION@",
            "#8B7544": "@ACCENT_BORDER@",
            "#FFE29A": "@ACCENT_PALE@",
            "#FFF0C2": "@ACCENT_HOVER@",
            "#E5B646": "@ACCENT_MAIN@",
            "#75613A": "@ACCENT_BORDER@",
            "#80683B": "@ACCENT_BORDER@",
            "#88703C": "@ACCENT_BORDER@",
        }

        extra_theme_colors = {
            "Dark": {
                "#20242E": "#1A2029",
                "#252B35": "#202832",
                "#343C49": "#414D5C",
                "#596577": "#465363",
                "#414957": "#303A47",
                "#3B414F": "#465363",
                "#4A432F": "#394453",
                "#414653": "#303A47",
            },
            "Light": {
                "#20242E": "#FFFFFF",
                "#252B35": "#F4F6FA",
                "#343C49": "#EEF1F6",
                "#596577": "#CBD3DF",
                "#414957": "#DCE2EA",
                "#3B414F": "#DCE2EA",
                "#4A432F": "#E5F5EC",
                "#414653": "#DCE2EA",
                "#F0F1F5": "#202938",
            },
        }

        accent_values = ACCENTS.get(accent, ACCENTS["Gold"])
        accent_replacements = {
            "@ACCENT_MAIN@": accent_values["main"],
            "@ACCENT_HOVER@": accent_values["hover"],
            "@ACCENT_PALE@": accent_values["pale"],
            "@ACCENT_SURFACE@": accent_values["surface"],
            "@ACCENT_SELECTION@": accent_values["selection"],
            "@ACCENT_BORDER@": accent_values["border"],
        }

        widgets = [self] + self.findChildren(QWidget)

        for widget in widgets:
            current_stylesheet = widget.styleSheet()
            if not current_stylesheet:
                continue

            if not hasattr(widget, "_dayflow_base_stylesheet"):
                widget._dayflow_base_stylesheet = current_stylesheet

            updated = widget._dayflow_base_stylesheet

            # Replace accent colours first, before the theme palette.
            for old, token in accent_tokens.items():
                updated = updated.replace(old, token)

            theme_colors = dict(THEMES.get(theme, THEMES["Midnight Gold"]))
            theme_colors.update(extra_theme_colors.get(theme, {}))

            for old, new in theme_colors.items():
                updated = updated.replace(old, new)

            for token, value in accent_replacements.items():
                updated = updated.replace(token, value)

            widget.setStyleSheet(updated)

    def refresh_appearance(self):
        """Apply the current appearance to widgets created since last preview."""
        if hasattr(self, "_appearance"):
            self.apply_appearance(*self._appearance)

    # --------------------------------------------------
    # STYLING HELPERS
    # --------------------------------------------------

    def style_compartment(self, frame):
        """
        Apply the compartment appearance directly to the frame.
        This avoids relying only on the parent page stylesheet.
        """
        frame.setObjectName("widget_compartment")
        frame.setAttribute(Qt.WA_StyledBackground, True)

        frame.setStyleSheet("""
            QFrame#widget_compartment {
                background-color: #252B35;
                border: 2px solid #75613A;
                border-radius: 14px;
            }
        """)

    def style_row(self, frame):
        frame.setObjectName("widget_row")
        frame.setAttribute(Qt.WA_StyledBackground, True)

        frame.setStyleSheet("""
            QFrame#widget_row {
                background-color: #343C49;
                border: 1px solid #596577;
                border-radius: 10px;
            }
        """)

    def create_compartment(self, heading):
        card = QFrame()
        self.style_compartment(card)

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(12, 10, 12, 11)
        card_layout.setSpacing(8)

        title = QLabel(heading)
        title.setObjectName("widget_section")
        title.setStyleSheet("""
            QLabel {
                color: #F5C95D;
                font-size: 11px;
                font-weight: bold;
                letter-spacing: 1px;
                background: transparent;
                border: none;
            }
        """)

        card_layout.addWidget(title)

        return card, card_layout

    # --------------------------------------------------
    # MAIN UI
    # --------------------------------------------------

    def setup_ui(self):
        self.root_layout = QVBoxLayout(self)
        self.root_layout.setContentsMargins(20, 20, 20, 20)
        self.root_layout.setSpacing(0)

        self.launcher = LauncherButton()
        self.launcher.clicked.connect(self.expand_widget)

        self.root_layout.addWidget(
            self.launcher,
            alignment=Qt.AlignCenter
        )

        self.expanded_page = self.create_expanded_page()

    def create_expanded_page(self):
        page = QFrame()
        page.setObjectName("desktop_widget_panel")
        page.setAttribute(Qt.WA_StyledBackground, True)

        page.setStyleSheet("""
            QFrame#desktop_widget_panel {
                background-color: #20242E;
                border: 2px solid #80683B;
                border-radius: 18px;
            }

            QLabel {
                color: #E8EAF0;
                background: transparent;
                border: none;
            }

            QLabel#widget_title {
                color: #F5C95D;
                font-size: 21px;
                font-weight: bold;
            }

            QLabel#widget_date {
                color: #A7ADBA;
                font-size: 11px;
            }

            QLabel#widget_empty {
                color: #A7ADBA;
                font-size: 11px;
                padding: 5px 2px;
            }

            QLabel#widget_subtitle {
                color: #A7ADBA;
                font-size: 11px;
            }

            QScrollArea {
                background: transparent;
                border: none;
            }

            QScrollArea QWidget#scroll_content {
                background: transparent;
            }

            QPushButton {
                color: #E8EAF0;
                background-color: #303541;
                border: 1px solid #414957;
                border-radius: 8px;
                padding: 6px 10px;
            }

            QPushButton:hover {
                background-color: #3B414F;
                border-color: #F5C95D;
            }

            QPushButton#widget_tick {
                background-color: #343A47;
                color: #F5C95D;
                border: 1px solid #80683B;
                font-size: 15px;
                font-weight: bold;
                min-width: 29px;
                max-width: 29px;
                min-height: 29px;
                max-height: 29px;
                padding: 0;
                border-radius: 9px;
            }

            QPushButton#widget_tick:hover {
                background-color: #4A432F;
                border-color: #F5C95D;
            }

            QPushButton#widget_tick[completed="true"] {
                background-color: #29483B;
                color: #85D9AC;
                border: 1px solid #47775D;
            }

            QPushButton#collection_button {
                background-color: #343C49;
                border: 1px solid #596577;
                border-radius: 10px;
                text-align: left;
                padding: 10px 12px;
                font-size: 12px;
                font-weight: bold;
            }

            QPushButton#collection_button:hover {
                background-color: #414A59;
                border: 1px solid #F5C95D;
                color: #FFE29A;
            }

            QScrollBar:vertical {
                background: transparent;
                width: 6px;
                margin: 3px 1px;
            }

            QScrollBar::handle:vertical {
                background: #88703C;
                border-radius: 3px;
                min-height: 30px;
            }

            QScrollBar::handle:vertical:hover {
                background: #F5C95D;
            }

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0px;
            }

            QScrollBar::add-page:vertical,
            QScrollBar::sub-page:vertical {
                background: transparent;
            }
        """)

        outer_layout = QVBoxLayout(page)
        outer_layout.setContentsMargins(13, 12, 13, 12)
        outer_layout.setSpacing(8)

        accent_line = QFrame()
        accent_line.setFixedHeight(3)
        accent_line.setStyleSheet("""
            background-color: #F5C95D;
            border: none;
            border-radius: 1px;
        """)

        outer_layout.addWidget(accent_line)

        self.page_stack = QStackedWidget()
        self.page_stack.setStyleSheet("""
            QStackedWidget {
                background: transparent;
                border: none;
            }
        """)

        self.overview_page = self.create_overview_page()
        self.collection_page = self.create_collection_page()

        self.page_stack.addWidget(self.overview_page)
        self.page_stack.addWidget(self.collection_page)

        outer_layout.addWidget(self.page_stack)

        return page

    # --------------------------------------------------
    # SHARED HEADER
    # --------------------------------------------------

    def create_header(self, detail_page=False):
        header = DragHandle()

        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(0, 3, 0, 3)
        header_layout.setSpacing(7)

        logo = QLabel()
        logo.setFixedSize(42, 42)

        accent = getattr(
            self, "_appearance", ("Midnight Gold", "Gold")
        )[1]

        logo.setPixmap(get_logo_pixmap(accent, 42))

        header_layout.addWidget(logo)
        self.header_logo_labels.append(logo)

        title_layout = QVBoxLayout()
        title_layout.setSpacing(3)

        title = QLabel("DayFlow")
        title.setObjectName("widget_title")

        date_label = QLabel(
            date.today().strftime("%A, %d %B")
        )
        date_label.setObjectName("widget_date")

        title_layout.addWidget(title)
        title_layout.addWidget(date_label)

        header_layout.addLayout(title_layout)
        header_layout.addStretch()

        open_button = QPushButton("Open")
        open_button.setToolTip("Open the main DayFlow dashboard")
        open_button.setStyleSheet("""
            QPushButton {
                background-color: #F5C95D;
                color: #20232B;
                border: none;
                border-radius: 8px;
                padding: 7px 12px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #FFD978;
            }
        """)
        open_button.clicked.connect(self.open_main_dashboard)

        refresh_button = QPushButton("↻")
        refresh_button.setToolTip("Refresh")
        refresh_button.setFixedSize(34, 34)
        refresh_button.clicked.connect(self.refresh_current_page)

        if detail_page:
            back_button = QPushButton("←")
            back_button.setToolTip("Back to collections")
            back_button.setFixedSize(34, 34)
            back_button.clicked.connect(self.show_overview)

            header_layout.addWidget(back_button)

        header_layout.addWidget(open_button)
        header_layout.addWidget(refresh_button)

        shrink_button = QPushButton("−")
        shrink_button.setToolTip("Collapse widget")
        shrink_button.setFixedSize(34, 34)
        shrink_button.clicked.connect(self.collapse_widget)

        header_layout.addWidget(shrink_button)

        return header

    # --------------------------------------------------
    # OVERVIEW PAGE
    # --------------------------------------------------

    def create_scroll_area(self):
        content = QWidget()
        content.setObjectName("scroll_content")

        rows = QVBoxLayout(content)
        rows.setContentsMargins(0, 0, 4, 0)
        rows.setSpacing(7)
        rows.setAlignment(Qt.AlignTop)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(content)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        # Transparent without a stylesheet, so row and button styles stay intact.
        scroll.viewport().setAutoFillBackground(False)
        content.setAutoFillBackground(False)

        return scroll, rows

    def create_overview_page(self):
        page = QWidget()
        page.setStyleSheet("background: transparent;")

        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(9)

        layout.addWidget(self.create_header())

        # SCHEDULE COMPARTMENT
        schedule_card, schedule_card_layout = (
            self.create_compartment("MY SCHEDULE")
        )
        self.schedule_scroll, self.schedule_layout = self.create_scroll_area()
        schedule_card_layout.addWidget(self.schedule_scroll)
        layout.addWidget(schedule_card)

        # COLLECTIONS COMPARTMENT
        collections_card, collections_card_layout = (
            self.create_compartment("COLLECTIONS")
        )
        self.collections_scroll, self.collections_layout = (
            self.create_scroll_area()
        )
        collections_card_layout.addWidget(self.collections_scroll)
        layout.addWidget(collections_card)

        # TASKS COMPARTMENT
        tasks_card, tasks_card_layout = (
            self.create_compartment("TODAY'S TASKS")
        )
        tasks_card.setMinimumHeight(125)

        self.tasks_scroll, self.tasks_layout = self.create_scroll_area()
        tasks_card_layout.addWidget(self.tasks_scroll, 1)
        layout.addWidget(tasks_card, 1)

        return page

    # --------------------------------------------------
    # COLLECTION DETAIL PAGE
    # --------------------------------------------------

    def create_collection_page(self):
        page = QWidget()
        page.setStyleSheet("background: transparent;")

        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        layout.addWidget(self.create_header(detail_page=True))

        self.collection_title = QLabel("Collection")
        self.collection_title.setObjectName("widget_section")
        self.collection_title.setStyleSheet("""
            color: #F5C95D;
            font-size: 17px;
            font-weight: bold;
            background: transparent;
        """)

        self.collection_subtitle = QLabel("")
        self.collection_subtitle.setObjectName("widget_subtitle")
        self.collection_subtitle.setWordWrap(True)

        layout.addWidget(self.collection_title)
        layout.addWidget(self.collection_subtitle)

        self.items_layout = QVBoxLayout()
        self.items_layout.setSpacing(9)

        content = QWidget()
        content.setObjectName("scroll_content")
        content.setStyleSheet("background: transparent;")
        content.setLayout(self.items_layout)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(content)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        scroll.viewport().setStyleSheet(
            "background: transparent; border: none;"
        )

        layout.addWidget(scroll, 1)

        return page

    def add_divider(self, layout):
        divider = QFrame()
        divider.setFixedHeight(1)
        divider.setStyleSheet("""
            background-color: #414653;
            border: none;
        """)
        layout.addWidget(divider)

    # --------------------------------------------------
    # EXPAND / COLLAPSE
    # --------------------------------------------------

    def expand_widget(self):
        self.collapsed_position = self.pos()

        self.root_layout.removeWidget(self.launcher)
        self.launcher.hide()

        self.root_layout.addWidget(self.expanded_page)
        self.expanded_page.show()

        self.expanded = True

        expanded_width = 440
        expanded_height = 390

        screen = QApplication.primaryScreen()

        if screen:
            available = screen.availableGeometry()

            if (
                self.collapsed_position.x() + 52
                > available.center().x()
            ):
                x = self.collapsed_position.x() - (
                    expanded_width - 104
                )
            else:
                x = self.collapsed_position.x()

            y = self.collapsed_position.y()

            x = max(
                available.left(),
                min(x, available.right() - expanded_width + 1)
            )

            y = max(
                available.top(),
                min(y, available.bottom() - expanded_height + 1)
            )

            self.setFixedSize(expanded_width, self.height())
            self.move(x, y)

        self.show_overview()
        self.load_data()
        self.adjust_widget_height()

        if screen:
            final_y = min(
                self.y(),
                available.bottom() - self.height() + 1
            )

            self.move(
                self.x(),
                max(available.top(), final_y)
            )

    def collapse_widget(self):
        original_position = self.collapsed_position

        self.root_layout.removeWidget(self.expanded_page)
        self.expanded_page.hide()

        self.root_layout.addWidget(
            self.launcher,
            alignment=Qt.AlignCenter
        )

        self.launcher.show()
        self.expanded = False

        self.setFixedSize(104, 104)

        if original_position is not None:
            self.move(original_position)

    # --------------------------------------------------
    # NAVIGATION
    # --------------------------------------------------

    def show_overview(self):
        self.page_stack.setCurrentWidget(self.overview_page)
        self.adjust_widget_height()

    def open_collection(self, section_id):
        section = self.section_repository.get_section_by_id(
            section_id
        )

        if not section:
            QMessageBox.warning(
                self,
                "Collection unavailable",
                "This collection could not be found."
            )
            return

        self.current_section_id = section_id

        self.collection_title.setText(
            f'{section["icon_letter"]}  {section["name"]}'
        )

        self.load_collection_items(section_id)

        self.page_stack.setCurrentWidget(self.collection_page)
        self.adjust_widget_height()

    def load_collection_items(self, section_id):
        self.clear_layout(self.items_layout)

        items = self.section_repository.get_items(section_id)

        self.collection_subtitle.setText(
            f"{len(items)} items in this collection"
        )

        if not items:
            self.add_empty_message(
                self.items_layout,
                "This collection is empty."
            )
            self.refresh_appearance()
            return

        for item in items:
            self.add_collection_item(item)

        self.refresh_appearance()

    def add_collection_item(self, item):
        card = QFrame()
        self.style_row(card)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(13, 11, 13, 11)
        layout.setSpacing(7)

        top = QHBoxLayout()

        name = QLabel(item["title"])
        name.setStyleSheet("""
            color: #F0F1F5;
            font-size: 13px;
            font-weight: bold;
            background: transparent;
        """)
        name.setWordWrap(True)

        progress = item.get("progress") or 0

        percentage = QLabel(f"{progress}%")
        percentage.setStyleSheet("""
            color: #F5C95D;
            font-size: 11px;
            font-weight: bold;
            background: transparent;
        """)

        top.addWidget(name, 1)
        top.addWidget(percentage)

        layout.addLayout(top)

        description = QLabel(
            item.get("description") or "No description added."
        )
        description.setWordWrap(True)
        description.setStyleSheet("""
            color: #A7ADBA;
            font-size: 11px;
            background: transparent;
        """)

        layout.addWidget(description)

        progress_background = QFrame()
        progress_background.setFixedHeight(6)
        progress_background.setStyleSheet("""
            background-color: #414653;
            border: none;
            border-radius: 3px;
        """)

        progress_bar_layout = QHBoxLayout(progress_background)
        progress_bar_layout.setContentsMargins(0, 0, 0, 0)
        progress_bar_layout.setSpacing(0)

        filled = QFrame()
        filled.setFixedWidth(
            max(0, int(360 * min(progress, 100) / 100))
        )
        filled.setStyleSheet("""
            background-color: #F5C95D;
            border: none;
            border-radius: 3px;
        """)

        progress_bar_layout.addWidget(filled)
        progress_bar_layout.addStretch()

        layout.addWidget(progress_background)

        self.items_layout.addWidget(card)

    def refresh_current_page(self):
        if self.page_stack.currentWidget() == self.collection_page:
            if self.current_section_id is not None:
                self.open_collection(self.current_section_id)
        else:
            self.load_data()
    def check_external_changes(self):
        # Close when disabled from dashboard settings.
        enabled = self.settings_repository.get_setting(
            "desktop_widget_enabled",
            "true"
        )

        if enabled.lower() != "true":
            from PySide6.QtWidgets import QApplication

            QApplication.quit()
            return

        # Synchronize appearance.
        theme = self.settings_repository.get_setting(
            "appearance_theme",
            "Midnight Gold"
        )

        accent = self.settings_repository.get_setting(
            "appearance_accent",
            "Gold"
        )

        if getattr(self, "_appearance", None) != (theme, accent):
            self.apply_appearance(theme, accent)

        # Refresh tasks, schedules and collections.
        self.refresh_current_page()

    def open_main_dashboard(self):
        """Launch the dashboard as a separate process."""

        if getattr(sys, "frozen", False):
            command = [sys.executable]
        else:
            from pathlib import Path

            main_script = (
                Path(__file__).resolve().parents[2] / "main.py"
            )

            command = [
                sys.executable,
                str(main_script)
            ]

        subprocess.Popen(command)

    # --------------------------------------------------
    # DATA
    # --------------------------------------------------

    def adjust_widget_height(self):
        if self.page_stack.currentWidget() == self.collection_page:
            self.setFixedHeight(460)
            return

        screen = self.screen() or QApplication.primaryScreen()
        available_height = screen.availableGeometry().height() if screen else 660

        # Use shorter scroll boxes on small screens.
        box_height = 115 if available_height >= 660 else 70

        schedule_height = box_height if self.schedule_layout.count() > 1 else 60
        collections_height = (
            box_height if self.collections_layout.count() > 1 else 60
        )

        self.schedule_scroll.setFixedHeight(schedule_height)
        self.collections_scroll.setFixedHeight(collections_height)

        tasks_height = max(78, min(self.tasks_layout.count() * 62, 150))

        # 157 = header, margins and gaps; 47 = each card's title and padding
        required_height = (
            157
            + schedule_height + 47
            + collections_height + 47
            + tasks_height + 47
        )

        self.setFixedHeight(
            max(390, min(required_height, 660, available_height))
        )

    def clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()

            if widget:
                widget.deleteLater()

    def load_data(self):
        today = date.today()

        # Remember where each list was scrolled to before rebuilding it.
        positions = [
            (scroll.verticalScrollBar(), scroll.verticalScrollBar().value())
            for scroll in (
                self.schedule_scroll,
                self.collections_scroll,
                self.tasks_scroll,
            )
        ]

        self.load_schedule(today.weekday())
        self.load_collections()
        self.load_tasks(today.isoformat())
        self.refresh_appearance()

        if self.expanded:
            self.adjust_widget_height()

        QTimer.singleShot(
            30,
            lambda: [bar.setValue(value) for bar, value in positions]
        )

    def load_schedule(self, weekday):
        self.clear_layout(self.schedule_layout)

        activities = (
            self.schedule_repository.get_activities_for_day(
                weekday
            )
        )

        if not activities:
            self.add_empty_message(
                self.schedule_layout,
                "No activities scheduled."
            )
            return

        for activity in activities:
            self.add_schedule_row(activity)

    def load_collections(self):
        self.clear_layout(self.collections_layout)

        sections = self.section_repository.get_all_sections()

        if not sections:
            self.add_empty_message(
                self.collections_layout,
                "No collections created yet."
            )
            return

        for section in sections:
            items = self.section_repository.get_items(
                section["id"]
            )

            if items:
                average_progress = round(
                    sum(
                        item.get("progress") or 0
                        for item in items
                    ) / len(items)
                )

                details = (
                    f'{len(items)} items  •  '
                    f'{average_progress}% average'
                )
            else:
                details = "No items yet"

            button = QPushButton(
                f'{section["icon_letter"]}  {section["name"]}\n'
                f'{details}     ›'
            )

            button.setObjectName("collection_button")
            button.setCursor(Qt.PointingHandCursor)
            button.setMinimumHeight(54)

            button.clicked.connect(
                lambda checked=False,
                section_id=section["id"]:
                self.open_collection(section_id)
            )

            self.collections_layout.addWidget(button)

    def load_tasks(self, today):
        self.clear_layout(self.tasks_layout)

        tasks = self.task_repository.get_tasks_for_date(today)

        if not tasks:
            self.add_empty_message(
                self.tasks_layout,
                "No tasks scheduled for today."
            )
            return

        for task in tasks:
            self.add_task_row(task)

        self.refresh_appearance()

    # --------------------------------------------------
    # ROWS
    # --------------------------------------------------

    def add_empty_message(self, layout, message):
        label = QLabel(message)
        label.setObjectName("widget_empty")
        layout.addWidget(label)

    def add_schedule_row(self, activity):
        row = QFrame()
        self.style_row(row)

        layout = QVBoxLayout(row)
        layout.setContentsMargins(12, 9, 12, 9)
        layout.setSpacing(3)

        name = QLabel(activity["activity_name"])
        name.setStyleSheet("""
            color: #F0F1F5;
            font-size: 12px;
            font-weight: bold;
            background: transparent;
        """)

        time = QLabel(
            f'{activity["start_time"]}  –  '
            f'{activity["end_time"]}'
        )
        time.setStyleSheet("""
            color: #A7ADBA;
            font-size: 11px;
            background: transparent;
        """)

        layout.addWidget(name)
        layout.addWidget(time)

        self.schedule_layout.addWidget(row)

    def add_task_row(self, task):
        row = QFrame()
        self.style_row(row)

        layout = QHBoxLayout(row)
        layout.setContentsMargins(11, 8, 11, 8)
        layout.setSpacing(10)

        completed = task["status"] == "completed"

        tick = QPushButton("✓")
        tick.setObjectName("widget_tick")
        tick.setProperty("completed", completed)
        tick.setCursor(Qt.PointingHandCursor)

        tick.clicked.connect(
            lambda checked=False,
            task_id=task["id"],
            is_completed=completed:
            self.toggle_task(task_id, is_completed)
        )

        text_layout = QVBoxLayout()
        text_layout.setSpacing(2)

        title = QLabel(task["title"])
        title.setWordWrap(True)
        title.setMinimumHeight(20)
        title.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Preferred
        )

        if completed:
            title.setStyleSheet("""
                color: #85D9AC;
                text-decoration: line-through;
                background: transparent;
            """)
        else:
            title.setStyleSheet("""
                color: #F0F1F5;
                font-size: 12px;
                font-weight: bold;
                background: transparent;
            """)

        details = []

        if task.get("category"):
            details.append(task["category"])

        if task.get("allotted_minutes"):
            details.append(
                f'{task["allotted_minutes"]} min'
            )

        text_layout.addWidget(title)

        if details:
            subtitle = QLabel(" • ".join(details))
            subtitle.setStyleSheet("""
                color: #A7ADBA;
                font-size: 10px;
                background: transparent;
            """)
            text_layout.addWidget(subtitle)

        layout.addLayout(text_layout, 1)
        layout.addWidget(tick)

        self.tasks_layout.addWidget(row)

    # --------------------------------------------------
    # TASK COMPLETION
    # --------------------------------------------------

    def toggle_task(self, task_id, was_completed):
        try:
            if was_completed:
                success = self.task_repository.undo_completion(
                    task_id
                )
            else:
                success = self.task_repository.complete_task(
                    task_id
                )

            if not success:
                raise Exception("Could not update this task.")

            self.load_tasks(date.today().isoformat())

            self.task_updated.emit()

        except Exception as error:
            QMessageBox.warning(
                self,
                "Task update failed",
                str(error)
            )

    # --------------------------------------------------
    # WINDOW DRAGGING
    # --------------------------------------------------

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.drag_position = (
                event.globalPosition().toPoint()
                - self.frameGeometry().topLeft()
            )

    def mouseMoveEvent(self, event):
        if (
            self.drag_position is not None
            and event.buttons() & Qt.LeftButton
        ):
            self.move(
                event.globalPosition().toPoint()
                - self.drag_position
            )

    def mouseReleaseEvent(self, event):
        self.drag_position = None


# --------------------------------------------------
# LOGO FIX (keep at the bottom of the file)
# --------------------------------------------------

from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor
from ui.components.branding import get_logo_path, get_logo_pixmap


def _round_launcher_icon(accent):
    big = 512
    canvas = QPixmap(big, big)
    canvas.fill(Qt.transparent)

    painter = QPainter(canvas)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setRenderHint(QPainter.SmoothPixmapTransform)

    # Smooth black circle
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor("black"))
    painter.drawEllipse(2, 2, big - 4, big - 4)

    # Halo logo on top, kept inside the circle
    painter.setCompositionMode(QPainter.CompositionMode_SourceAtop)
    logo = QPixmap(str(get_logo_path(accent))).scaled(
        big - 24, big - 24,
        Qt.KeepAspectRatio, Qt.SmoothTransformation
    )
    painter.drawPixmap(
        (big - logo.width()) // 2,
        (big - logo.height()) // 2,
        logo
    )
    painter.end()

    screen = QApplication.primaryScreen()
    ratio = screen.devicePixelRatio() if screen else 1.0
    size = round(64 * ratio)

    result = canvas.scaled(
        size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation
    )
    result.setDevicePixelRatio(ratio)
    return QIcon(result)


_old_launcher_init = LauncherButton.__init__
_old_apply_appearance = DesktopWidget.apply_appearance


def _new_launcher_init(self, parent=None):
    _old_launcher_init(self, parent)
    self.clearMask()


def _new_apply_appearance(self, theme="Midnight Gold", accent="Gold"):
    _old_apply_appearance(self, theme, accent)
    if hasattr(self, "launcher"):
        self.launcher.setIcon(_round_launcher_icon(accent))


LauncherButton.__init__ = _new_launcher_init
DesktopWidget.apply_appearance = _new_apply_appearance