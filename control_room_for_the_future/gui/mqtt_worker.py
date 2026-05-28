"""MQTT background worker thread for the Control Room GUI."""
from __future__ import annotations

import json
from typing import List, Optional

from PyQt6.QtCore import QThread, pyqtSignal


class MqttWorker(QThread):
    """Subscribes to MQTT topics and emits signals for received messages."""

    message_received = pyqtSignal(str, float)  # (topic, value)
    connected = pyqtSignal()
    disconnected = pyqtSignal()
    error = pyqtSignal(str)

    def __init__(self, host: str, port: int, topics: List[str]):
        super().__init__()
        self._host = host
        self._port = port
        self._topics: List[str] = list(topics)
        self._client: Optional[object] = None

    # ------------------------------------------------------------------
    # QThread entry point
    # ------------------------------------------------------------------

    def run(self) -> None:
        try:
            import paho.mqtt.client as mqtt
        except ImportError:
            self.error.emit("paho-mqtt is not installed. Run: pip install paho-mqtt")
            return

        self._client = mqtt.Client()
        self._client.on_connect = self._on_connect
        self._client.on_message = self._on_message
        self._client.on_disconnect = self._on_disconnect

        try:
            self._client.connect(self._host, self._port, keepalive=60)
            self._client.loop_forever()
        except Exception as exc:
            self.error.emit(str(exc))
        finally:
            self._client = None

    # ------------------------------------------------------------------
    # paho callbacks
    # ------------------------------------------------------------------

    def _on_connect(self, client, userdata, flags, rc: int) -> None:
        if rc == 0:
            self.connected.emit()
            for topic in self._topics:
                client.subscribe(topic)
        else:
            _codes = {
                1: "Unacceptable protocol version",
                2: "Identifier rejected",
                3: "Server unavailable",
                4: "Bad username or password",
                5: "Not authorised",
            }
            self.error.emit(_codes.get(rc, f"Connection refused (rc={rc})"))

    def _on_message(self, client, userdata, msg) -> None:
        try:
            raw = msg.payload.decode("utf-8")
            payload = json.loads(raw)
            value = float(payload["value"] if isinstance(payload, dict) else payload)
            self.message_received.emit(msg.topic, value)
        except Exception:
            pass  # silently drop unparseable messages

    def _on_disconnect(self, client, userdata, rc: int) -> None:
        self.disconnected.emit()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def subscribe(self, topic: str) -> None:
        """Subscribe to an additional topic (safe to call from any thread)."""
        if topic not in self._topics:
            self._topics.append(topic)
        if self._client is not None:
            self._client.subscribe(topic)

    def stop(self) -> None:
        """Request the worker to disconnect and stop the loop."""
        if self._client is not None:
            self._client.disconnect()  # causes loop_forever() to exit
