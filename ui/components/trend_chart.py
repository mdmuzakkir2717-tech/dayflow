
from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter, QColor, QPen, QFont


class TrendChart(QWidget):

    def __init__(self, title, parent=None):
        super().__init__(parent)

        self.title = title
        self.labels = []
        self.values = []

        self.setMinimumHeight(220)
        self.setMinimumWidth(250)

    def set_data(self, labels, values):
        self.labels = labels
        self.values = values
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        width = self.width()
        height = self.height()

        # Background
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#1B1F28"))
        painter.drawRoundedRect(0, 0, width, height, 12, 12)

        # Chart title
        painter.setPen(QColor("#FFFFFF"))
        painter.setFont(QFont("Segoe UI", 11, QFont.Bold))
        painter.drawText(18, 28, self.title)

        if not self.values:
            painter.setPen(QColor("#858C9A"))
            painter.drawText(
                18, 65, "No data available."
            )
            painter.end()
            return

        left = 30
        right = width - 18
        top = 55
        bottom = height - 45

        chart_width = right - left
        chart_height = bottom - top

        max_value = max(self.values) if self.values else 0
        scale_max = max(max_value, 1)

        # Horizontal guide lines
        painter.setPen(QPen(QColor("#303642"), 1))

        for index in range(4):
            y = top + int(chart_height * index / 3)
            painter.drawLine(left, y, right, y)

        count = len(self.values)
        slot_width = chart_width / max(count, 1)
        bar_width = min(30, slot_width * 0.55)

        for index, value in enumerate(self.values):
            bar_height = (
                value / scale_max
            ) * (chart_height - 8)

            x = left + index * slot_width + (
                slot_width - bar_width
            ) / 2

            y = bottom - bar_height

            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor("#788FF5"))

            painter.drawRoundedRect(
                int(x),
                int(y),
                int(bar_width),
                int(bar_height),
                4,
                4
            )

            # Value above bar
            painter.setPen(QColor("#D8DCE5"))
            painter.setFont(QFont("Segoe UI", 8))

            painter.drawText(
                int(x - 5),
                int(y - 5),
                int(bar_width + 10),
                15,
                Qt.AlignCenter,
                str(value)
            )

            # Date label
            painter.setPen(QColor("#9298A5"))

            painter.drawText(
                int(index * slot_width + left - 5),
                bottom + 8,
                int(slot_width + 10),
                25,
                Qt.AlignHCenter | Qt.AlignTop,
                self.labels[index]
            )

        painter.end()
