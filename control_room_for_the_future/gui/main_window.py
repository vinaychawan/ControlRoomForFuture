"""Main window for the Control Room for the Future dashboard."""
from __future__ import annotations

import math
import random
from typing import Dict, List

from PyQt6.QtCore import Qt, QTimer, pyqtSlot
from PyQt6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QToolBar,
    QWidget,
)

from .models import DataPoint
from .mqtt_worker import MqttWorker
from .widgets.add_data_point_dialog import AddDataPointDialog
from .widgets.data_point_card import DataPointCard

_STYLESHEET = """
QMainWindow, QWidget        { background-color: #1a1a2e; color: #e0e0e0; }
QToolBar                    { background-color: #16213e; border-bottom: 1px solid #0f3460;
                              spacing: 4px; padding: 4px 8px; }
QStatusBar                  { background-color: #16213e; border-top: 1px solid #0f3460;
                              color: #a0a0b0; }
QPushButton                 { background-color: #0f3460; color: #e0e0e0;
                              border: 1px solid #e94560; border-radius: 4px;
                              padding: 5px 12px; }
QPushButton:hover           { background-color: #e94560; }
QPushButton:checked         { background-color: #e94560; }
QLineEdit, QSpinBox         { background-color: #16213e; color: #e0e0e0;
                              border: 1px solid #0f3460; border-radius: 4px;
                              padding: 4px 8px; }
QScrollArea                 { border: none; }
QLabel                      { color: #e0e0e0; }
QScrollBar:vertical         { background: #16213e; width: 8px; }
QScrollBar::handle:vertical { background: #0f3460; border-radius: 4px; }
QMessageBox                 { background-color: #1a1a2e; }
QDialogButtonBox QPushButton { min-width: 70px; }
"""

_DEFAULT_SENSORS: List[DataPoint] = [
    DataPoint("Temperature", "sensors/temperature", "\u00b0C"),
    DataPoint("Humidity", "sensors/humidity", "%"),
    DataPoint("Pressure", "sensors/pressure", "hPa"),
    DataPoint("CO\u2082", "sensors/co2", "ppm"),
    DataPoint("Wind Speed", "sensors/wind_speed", "m/s"),
    DataPoint("Power Draw", "sensors/power", "kW"),
]

_COLS = 3  # cards per row


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self._data_points: List[DataPoint] = []
        self._cards: Dict[str, DataPointCard] = {}
        self._mqtt_worker: MqttWorker | None = None

        self._demo_timer = QTimer(self)
        self._demo_timer.timeout.connect(self._generate_demo_data)

        self._setup_ui()

        # Seed with default sensors and start demo
        for dp in _DEFAULT_SENSORS:
            self._register_data_point(dp)
        self._demo_timer.start(1000)

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _setup_ui(self) -> None:
        self.setWindowTitle("Control Room for the Future")
        self.setMinimumSize(900, 600)
        self.resize(1200, 760)
        self.setStyleSheet(_STYLESHEET)

        self._build_toolbar()

        # Scrollable card grid
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._grid_widget = QWidget()
        self._grid = QGridLayout(self._grid_widget)
        self._grid.setSpacing(14)
        self._grid.setContentsMargins(16, 16, 16, 16)
        self._grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        scroll.setWidget(self._grid_widget)
        self.setCentralWidget(scroll)

        # Status bar
        self._status_lbl = QLabel("Demo Mode \u2014 MQTT: Disconnected")
        self.statusBar().addWidget(self._status_lbl)
        self._conn_dot = QLabel("\u25cf")
        self._conn_dot.setStyleSheet("color: #e94560; font-size: 16px; padding-right: 6px;")
        self.statusBar().addPermanentWidget(self._conn_dot)

    def _build_toolbar(self) -> None:
        bar = QToolBar("Main", self)
        bar.setMovable(False)
        self.addToolBar(bar)

        def lbl(text: str) -> QLabel:
            w = QLabel(text)
            w.setStyleSheet("color: #808098; padding: 0 4px;")
            return w

        self._host_edit = QLineEdit("localhost")
        self._host_edit.setFixedWidth(130)
        self._host_edit.setPlaceholderText("MQTT host")

        self._port_spin = QSpinBox()
        self._port_spin.setRange(1, 65535)
        self._port_spin.setValue(1883)
        self._port_spin.setFixedWidth(72)

        self._connect_btn = QPushButton("Connect MQTT")
        self._connect_btn.setCheckable(True)
        self._connect_btn.clicked.connect(self._toggle_mqtt)

        self._demo_btn = QPushButton("Demo: ON")
        self._demo_btn.setCheckable(True)
        self._demo_btn.setChecked(True)
        self._demo_btn.setToolTip("Toggle simulated sensor data")
        self._demo_btn.clicked.connect(self._toggle_demo)

        add_btn = QPushButton("+ Add Data Point")
        add_btn.clicked.connect(self._show_add_dialog)

        clear_btn = QPushButton("Clear All")
        clear_btn.clicked.connect(self._clear_all)

        sep = QWidget()
        sep.setFixedWidth(12)

        for w in [
            lbl("Host:"), self._host_edit,
            lbl("Port:"), self._port_spin,
            self._connect_btn, sep,
            self._demo_btn, sep,
            add_btn, clear_btn,
        ]:
            bar.addWidget(w)

    # ------------------------------------------------------------------
    # Card management
    # ------------------------------------------------------------------

    def _register_data_point(self, dp: DataPoint) -> None:
        if dp.topic in self._cards:
            return
        self._data_points.append(dp)
        card = DataPointCard(dp)
        self._cards[dp.topic] = card
        idx = len(self._cards) - 1
        self._grid.addWidget(card, idx // _COLS, idx % _COLS)

    def _rebuild_grid(self) -> None:
        for i in reversed(range(self._grid.count())):
            item = self._grid.itemAt(i)
            if item and item.widget():
                self._grid.removeWidget(item.widget())
        for idx, dp in enumerate(self._data_points):
            self._grid.addWidget(self._cards[dp.topic], idx // _COLS, idx % _COLS)

    # ------------------------------------------------------------------
    # Demo mode
    # ------------------------------------------------------------------

    @pyqtSlot()
    def _generate_demo_data(self) -> None:
        t = self._demo_timer.remainingTime()  # use timer phase for variation
        import time
        t = time.monotonic()
        _demo = {
            "sensors/temperature": 22.0 + 5 * math.sin(t / 10),
            "sensors/humidity":    55.0 + 10 * math.sin(t / 15 + 1),
            "sensors/pressure":  1013.0 + 3 * math.sin(t / 20),
            "sensors/co2":        420.0 + 50 * abs(math.sin(t / 8)),
            "sensors/wind_speed":   4.0 + 3 * abs(math.sin(t / 6 + 0.5)),
            "sensors/power":       85.0 + 15 * math.sin(t / 12 + 2),
        }
        for topic, card in self._cards.items():
            base = _demo.get(topic, 50.0)
            card.update_value(base + random.gauss(0, 0.3))

    def _toggle_demo(self, checked: bool) -> None:
        if checked:
            self._demo_btn.setText("Demo: ON")
            self._demo_timer.start(1000)
        else:
            self._demo_btn.setText("Demo: OFF")
            self._demo_timer.stop()

    # ------------------------------------------------------------------
    # MQTT
    # ------------------------------------------------------------------

    def _toggle_mqtt(self, checked: bool) -> None:
        if checked:
            self._connect_mqtt()
        else:
            self._disconnect_mqtt()

    def _connect_mqtt(self) -> None:
        host = self._host_edit.text().strip() or "localhost"
        port = self._port_spin.value()
        topics = [dp.topic for dp in self._data_points]

        if self._mqtt_worker and self._mqtt_worker.isRunning():
            self._mqtt_worker.stop()
            self._mqtt_worker.wait()

        self._mqtt_worker = MqttWorker(host, port, topics)
        self._mqtt_worker.message_received.connect(self._on_mqtt_message)
        self._mqtt_worker.connected.connect(self._on_mqtt_connected)
        self._mqtt_worker.disconnected.connect(self._on_mqtt_disconnected)
        self._mqtt_worker.error.connect(self._on_mqtt_error)
        self._mqtt_worker.start()
        self._status_lbl.setText(f"Connecting to {host}:{port}\u2026")

    def _disconnect_mqtt(self) -> None:
        if self._mqtt_worker:
            self._mqtt_worker.stop()
            self._mqtt_worker.wait()
            self._mqtt_worker = None
        self._connect_btn.setChecked(False)
        self._connect_btn.setText("Connect MQTT")
        self._conn_dot.setStyleSheet("color: #e94560; font-size: 16px; padding-right: 6px;")
        self._status_lbl.setText("Demo Mode \u2014 MQTT: Disconnected")

    @pyqtSlot(str, float)
    def _on_mqtt_message(self, topic: str, value: float) -> None:
        if topic in self._cards:
            self._cards[topic].update_value(value)

    @pyqtSlot()
    def _on_mqtt_connected(self) -> None:
        host = self._host_edit.text().strip() or "localhost"
        self._connect_btn.setText("Disconnect MQTT")
        self._conn_dot.setStyleSheet("color: #4caf50; font-size: 16px; padding-right: 6px;")
        self._status_lbl.setText(f"MQTT: Connected \u2192 {host}:{self._port_spin.value()}")

    @pyqtSlot()
    def _on_mqtt_disconnected(self) -> None:
        self._connect_btn.setChecked(False)
        self._connect_btn.setText("Connect MQTT")
        self._conn_dot.setStyleSheet("color: #e94560; font-size: 16px; padding-right: 6px;")
        self._status_lbl.setText("MQTT: Disconnected")

    @pyqtSlot(str)
    def _on_mqtt_error(self, message: str) -> None:
        self._connect_btn.setChecked(False)
        self._connect_btn.setText("Connect MQTT")
        self._conn_dot.setStyleSheet("color: #ff9800; font-size: 16px; padding-right: 6px;")
        self._status_lbl.setText(f"MQTT Error: {message}")

    # ------------------------------------------------------------------
    # Toolbar actions
    # ------------------------------------------------------------------

    def _show_add_dialog(self) -> None:
        dlg = AddDataPointDialog(self)
        if dlg.exec():
            name, topic, unit = dlg.get_values()
            dp = DataPoint(name, topic, unit)
            self._register_data_point(dp)
            if self._mqtt_worker and self._mqtt_worker.isRunning():
                self._mqtt_worker.subscribe(topic)

    def _clear_all(self) -> None:
        reply = QMessageBox.question(
            self,
            "Clear All",
            "Remove all data point cards?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            for card in self._cards.values():
                self._grid.removeWidget(card)
                card.deleteLater()
            self._cards.clear()
            self._data_points.clear()

    # ------------------------------------------------------------------

    def closeEvent(self, event) -> None:  # noqa: N802
        self._demo_timer.stop()
        self._disconnect_mqtt()
        super().closeEvent(event)
