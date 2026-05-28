"""Card widget displaying a single monitored data point."""
from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout

from ..models import DataPoint
from .sparkline import Sparkline

_CARD_STYLE = """
DataPointCard {
    background-color: #16213e;
    border: 1px solid #0f3460;
    border-radius: 8px;
}
"""


class DataPointCard(QFrame):
    """Shows the latest sensor value, a trend arrow and a sparkline history."""

    def __init__(self, data_point: DataPoint, parent: QFrame | None = None) -> None:
        super().__init__(parent)
        self._dp = data_point
        self._prev_value: Optional[float] = None
        self._setup_ui()

    def _setup_ui(self) -> None:
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setFixedSize(260, 185)
        self.setStyleSheet(_CARD_STYLE)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(4)

        # --- Header row: name (left) + topic (right) ---
        header = QHBoxLayout()
        self._name_lbl = QLabel(self._dp.name)
        nf = QFont()
        nf.setPointSize(10)
        nf.setBold(True)
        self._name_lbl.setFont(nf)
        self._name_lbl.setStyleSheet("color: #a0c4ff;")

        self._topic_lbl = QLabel(self._dp.topic)
        self._topic_lbl.setStyleSheet("color: #505070; font-size: 8pt;")
        self._topic_lbl.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        self._topic_lbl.setWordWrap(False)

        header.addWidget(self._name_lbl)
        header.addWidget(self._topic_lbl)
        layout.addLayout(header)

        # --- Value row: big number + unit + trend arrow ---
        val_row = QHBoxLayout()
        self._value_lbl = QLabel("--")
        vf = QFont()
        vf.setPointSize(26)
        vf.setBold(True)
        self._value_lbl.setFont(vf)
        self._value_lbl.setStyleSheet("color: #e0e0e0;")

        self._unit_lbl = QLabel(self._dp.unit)
        self._unit_lbl.setStyleSheet(
            "color: #a0a0b0; font-size: 11pt; padding-top: 10px;"
        )
        self._unit_lbl.setAlignment(Qt.AlignmentFlag.AlignBottom)

        self._trend_lbl = QLabel("")
        self._trend_lbl.setAlignment(Qt.AlignmentFlag.AlignBottom)
        self._trend_lbl.setFixedWidth(22)

        val_row.addWidget(self._value_lbl)
        val_row.addWidget(self._unit_lbl)
        val_row.addStretch()
        val_row.addWidget(self._trend_lbl)
        layout.addLayout(val_row)

        # --- Sparkline ---
        self._sparkline = Sparkline(self)
        layout.addWidget(self._sparkline, 1)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def update_value(self, value: float) -> None:
        self._dp.add_reading(value)

        # Format the number
        if abs(value) >= 10_000:
            text = f"{value:.0f}"
        elif abs(value) >= 1_000:
            text = f"{value:.0f}"
        elif abs(value) >= 100:
            text = f"{value:.1f}"
        else:
            text = f"{value:.2f}"
        self._value_lbl.setText(text)

        # Trend indicator
        if self._prev_value is not None:
            delta = value - self._prev_value
            if delta > 0.05:
                self._trend_lbl.setText("▲")
                self._trend_lbl.setStyleSheet(
                    "font-size: 13pt; color: #4caf50; padding-top: 8px;"
                )
            elif delta < -0.05:
                self._trend_lbl.setText("▼")
                self._trend_lbl.setStyleSheet(
                    "font-size: 13pt; color: #e94560; padding-top: 8px;"
                )
            else:
                self._trend_lbl.setText("▶")
                self._trend_lbl.setStyleSheet(
                    "font-size: 13pt; color: #ffc107; padding-top: 8px;"
                )
        self._prev_value = value

        self._sparkline.set_values(self._dp.values)
