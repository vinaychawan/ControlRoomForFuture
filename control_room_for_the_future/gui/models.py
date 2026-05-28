"""Data models for the Control Room GUI."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional

HISTORY_MAX = 60


@dataclass
class SensorReading:
    timestamp: datetime
    value: float


@dataclass
class DataPoint:
    name: str
    topic: str
    unit: str = ""
    readings: List[SensorReading] = field(default_factory=list)

    @property
    def current_value(self) -> Optional[float]:
        return self.readings[-1].value if self.readings else None

    @property
    def values(self) -> List[float]:
        return [r.value for r in self.readings]

    def add_reading(self, value: float) -> None:
        self.readings.append(SensorReading(datetime.now(), value))
        if len(self.readings) > HISTORY_MAX:
            self.readings = self.readings[-HISTORY_MAX:]
