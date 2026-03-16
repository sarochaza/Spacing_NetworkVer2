"""Data models used by the backend.

Keeping models in their own file makes the core simulation easier to read.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Any


def pri_label(priority: int) -> str:
    """Human-readable label for queue priority."""
    if priority >= 100:
        return "P0"
    if priority >= 60:
        return "P1"
    if priority >= 30:
        return "P2"
    return "P3"


@dataclass
class FleetNode:
    """Represents one spacecraft sensor source in the fleet."""

    spacecraft_id: str
    paused: bool = False
    sent: int = 0
    nominal: int = 0
    warning: int = 0
    emergency: int = 0
    science: int = 0
    media: int = 0
    last_temperature: float = 0.0
    last_voltage: float = 0.0
    last_tick: int = 0
    last_type: str = "telemetry"


@dataclass
class AppState:
    """Shared runtime state for the whole simulation.

    The frontend reads this state through the API / websocket.
    The simulator mutates it while running.
    """

    running: bool = False
    window_open: bool = False
    relay_queue: list[dict[str, Any]] = field(default_factory=list)
    timeline: deque = field(default_factory=lambda: deque(maxlen=300))
    terminal_feed: deque = field(default_factory=lambda: deque(maxlen=250))
    delivered: int = 0
    forwarded: int = 0
    retried: int = 0
    dropped: int = 0
    received: int = 0
    acked: int = 0
    warnings: int = 0
    emergencies: int = 0
    avg_latency: float = 0.0
    latencies: deque = field(default_factory=lambda: deque(maxlen=200))
    loss_rate: float = 0.04
    loop_delay: float = 0.15
    contact_open_seconds: int = 10
    contact_closed_seconds: int = 15
    relay_id: str = "SAT-LEO-01"
    fleet: dict[str, FleetNode] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Serialize state for API responses and websocket snapshots."""
        return {
            "running": self.running,
            "window_open": self.window_open,
            "delivered": self.delivered,
            "forwarded": self.forwarded,
            "retried": self.retried,
            "dropped": self.dropped,
            "received": self.received,
            "acked": self.acked,
            "warnings": self.warnings,
            "emergencies": self.emergencies,
            "avg_latency": self.avg_latency,
            "queue_size": len(self.relay_queue),
            "loss_rate": self.loss_rate,
            "loop_delay": self.loop_delay,
            "fleet": [vars(v) for v in self.fleet.values()],
            "timeline": list(self.timeline),
            "terminal_feed": list(self.terminal_feed),
            "ground": {
                "received": self.received,
                "acked": self.acked,
                "delivery_health": 0 if self.received == 0 else round((self.acked / self.received) * 100, 1),
            },
        }
