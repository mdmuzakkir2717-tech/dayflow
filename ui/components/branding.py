from pathlib import Path

from PySide6.QtGui import QPixmap
from PySide6.QtCore import Qt


_ACCENT_LOGOS = {
    "gold": "dayflow_gold.png",
    "blue": "dayflow_blue.png",
    "purple": "dayflow_purple.png",
    "green": "dayflow_green.png",
}


def get_logo_path(accent="Gold"):
    """Return the DayFlow logo path matching the selected accent colour."""
    filename = _ACCENT_LOGOS.get(str(accent).lower(), _ACCENT_LOGOS["gold"])
    project_root = Path(__file__).resolve().parents[2]
    return project_root / "assets" / "branding" / filename


def get_logo_pixmap(accent="Gold", size=40):
    """Load a smoothly scaled DayFlow logo for a Qt label."""
    pixmap = QPixmap(str(get_logo_path(accent)))
    if pixmap.isNull():
        return QPixmap()
    return pixmap.scaled(
        size,
        size,
        aspectMode=Qt.KeepAspectRatio,
        mode=Qt.SmoothTransformation,
    )
