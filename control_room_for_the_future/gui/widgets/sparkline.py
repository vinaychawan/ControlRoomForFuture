"""Mini line-chart (sparkline) widget."""
from __future__ import annotations

from typing import List

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QWidget


class Sparkline(QWidget):
    """Draws a small line chart from a list of float values."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._values: List[float] = []
        self._line_color = QColor("#4fc3f7")
        self._fill_color = QColor(79, 195, 247, 35)
        self.setMinimumHeight(48)

    def set_values(self, values: List[float]) -> None:
        self._values = list(values)
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        if len(self._values) < 2:
            painter.end()
            return

        w, h, pad = self.width(), self.height(), 4
        mn, mx = min(self._values), max(self._values)
        rng = mx - mn if mx != mn else 1.0
        n = len(self._values)

        def px(i: int) -> float:
            return pad + (i / (n - 1)) * (w - 2 * pad)

        def py(v: float) -> float:
            return (h - pad) - ((v - mn) / rng) * (h - 2 * pad)

        # Build the line path
        path = QPainterPath()
        path.moveTo(px(0), py(self._values[0]))
        for i in range(1, n):
            path.lineTo(px(i), py(self._values[i]))

        # Filled area beneath the line
        fill = QPainterPath(path)
        fill.lineTo(px(n - 1), h)
        fill.lineTo(px(0), h)
        fill.closeSubpath()
        painter.fillPath(fill, self._fill_color)

        # Line
        pen = QPen(self._line_color, 1.5)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.drawPath(path)

        # Dot at the latest point
        lx, ly = px(n - 1), py(self._values[-1])
        painter.setBrush(self._line_color)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(int(lx - 3), int(ly - 3), 6, 6)

        painter.end()
