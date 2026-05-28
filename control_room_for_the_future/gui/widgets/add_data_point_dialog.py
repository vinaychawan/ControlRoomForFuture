"""Dialog to configure a new data point to monitor."""
from __future__ import annotations

from typing import Tuple

from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
)


class AddDataPointDialog(QDialog):
    """Collects name, MQTT topic and optional unit from the user."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Add Data Point")
        self.setModal(True)
        self.setMinimumWidth(380)
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        hint = QLabel("Configure a new sensor data point to monitor.")
        hint.setStyleSheet("color: #a0a0b0; font-size: 9pt;")
        layout.addWidget(hint)

        form = QFormLayout()
        form.setSpacing(8)

        self._name_edit = QLineEdit()
        self._name_edit.setPlaceholderText("e.g. Temperature")

        self._topic_edit = QLineEdit()
        self._topic_edit.setPlaceholderText("e.g. sensors/temperature")

        self._unit_edit = QLineEdit()
        self._unit_edit.setPlaceholderText("e.g. \u00b0C  (optional)")

        form.addRow("Name *", self._name_edit)
        form.addRow("MQTT Topic *", self._topic_edit)
        form.addRow("Unit", self._unit_edit)
        layout.addLayout(form)

        self._error_lbl = QLabel("")
        self._error_lbl.setStyleSheet("color: #e94560; font-size: 9pt;")
        layout.addWidget(self._error_lbl)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _validate_and_accept(self) -> None:
        if not self._name_edit.text().strip():
            self._error_lbl.setText("Name is required.")
            return
        if not self._topic_edit.text().strip():
            self._error_lbl.setText("MQTT Topic is required.")
            return
        self.accept()

    def get_values(self) -> Tuple[str, str, str]:
        """Return (name, topic, unit) after the dialog is accepted."""
        return (
            self._name_edit.text().strip(),
            self._topic_edit.text().strip(),
            self._unit_edit.text().strip(),
        )
