"""Core simulation engine.

This file contains the main logic for:
- sensor packet generation
- relay queueing
- contact window switching
- retry / drop simulation
- ground delivery and latency metrics
- terminal dashboard output

The goal is not physical realism; it is a strong classroom / demo simulation
that clearly shows networking concepts.
"""

from __future__ import annotations

import asyncio
import random
import time
import uuid
from typing import Any, Awaitable, Callable

from logger import BG_CYAN, BG_GREEN, BG_MAGENTA, BG_YELLOW, banner, color_for_state, log
from models import AppState, FleetNode, pri_label

BroadcastFn = Callable[[], Awaitable[None]]
PushEventFn = Callable[[dict[str, Any]], Awaitable[None]]


class MissionQoSEngine:
    """Classify telemetry into a mission-aware priority.

    Higher numbers mean higher priority in the relay queue.
    """

    def classify(self, telemetry: dict[str, Any]) -> tuple[int, str]:
        state = telemetry["state"]
        msg_type = telemetry.get("msg_type", "telemetry")

        if state == "emergency":
            return 100, "P0_EMERGENCY_ALERT"
        if state == "warning":
            return 60, "P1_WARNING_TELEMETRY"
        if msg_type == "science":
            return 30, "P2_SCIENCE_DATA"
        if msg_type == "media":
            return 10, "P3_MEDIA_DATA"
        return 20, "P2_NOMINAL_TELEMETRY"

    def to_bundle(self, telemetry: dict[str, Any]) -> dict[str, Any]:
        priority, command = self.classify(telemetry)
        return {
            "bundle_id": f"{telemetry['spacecraft_id']}-{telemetry['tick']}-{uuid.uuid4().hex[:6]}",
            "command": command,
            "priority": priority,
            "raw": telemetry,
            "retry_count": 0,
            "timeline": [
                {
                    "stage": "CREATED",
                    "ts": telemetry["timestamp"],
                    "node": telemetry["spacecraft_id"],
                }
            ],
        }


class Simulator:
    """Owns the whole runtime simulation and mutates shared AppState."""

    def __init__(self, state: AppState, broadcast_snapshot: BroadcastFn, push_event: PushEventFn):
        self.state = state
        self.broadcast_snapshot = broadcast_snapshot
        self.push_event = push_event
        self.qos = MissionQoSEngine()
        self._main_task: asyncio.Task | None = None
        self._dashboard_task: asyncio.Task | None = None

    def now_ts(self) -> float:
        return time.time()

    def make_telemetry(self, spacecraft_id: str, tick: int) -> dict[str, Any]:
        """Create one pseudo-random telemetry item for a spacecraft."""
        states = ["nominal", "warning", "emergency", "science", "media"]
        weights = [0.45, 0.22, 0.10, 0.15, 0.08]
        chosen = random.choices(states, weights=weights)[0]

        if chosen == "science":
            msg_type = "science"
            payload_size = random.randint(800, 2000)
        elif chosen == "media":
            msg_type = "media"
            payload_size = random.randint(2500, 5000)
        else:
            msg_type = "telemetry"
            payload_size = random.randint(80, 220)

        temp = round(random.uniform(18, 95), 2)
        voltage = round(random.uniform(10.8, 14.5), 2)

        state_value = chosen if chosen in ["nominal", "warning", "emergency"] else "nominal"
        if temp > 80:
            state_value = "emergency"
        elif temp > 65:
            state_value = "warning"

        return {
            "spacecraft_id": spacecraft_id,
            "tick": tick,
            "state": state_value,
            "msg_type": msg_type,
            "payload_size": payload_size,
            "temperature_c": temp,
            "bus_voltage_v": voltage,
            "timestamp": self.now_ts(),
        }

    def update_sensor_metrics(self, node: FleetNode, telemetry: dict[str, Any]) -> None:
        """Update per-spacecraft counters after telemetry is created."""
        node.sent += 1
        node.last_temperature = telemetry["temperature_c"]
        node.last_voltage = telemetry["bus_voltage_v"]
        node.last_tick = telemetry["tick"]
        node.last_type = telemetry["msg_type"]

        if telemetry["msg_type"] == "science":
            node.science += 1
        elif telemetry["msg_type"] == "media":
            node.media += 1
        else:
            node.__dict__[telemetry["state"]] += 1

    async def terminal_event(self, prefix: str, message: str, color: str) -> None:
        """Send one event to both terminal and frontend console feed."""
        log(prefix, message, color)
        self.state.terminal_feed.appendleft({
            "prefix": prefix,
            "message": message,
            "ts": self.now_ts(),
        })

    async def print_dashboards(self) -> None:
        """Periodic terminal summary, useful during demos."""
        while True:
            await asyncio.sleep(5)
            banner("GROUND DASHBOARD", BG_CYAN)
            print(f"Delivered:       {self.state.delivered}")
            print(f"ACKed:           {self.state.acked}")
            print(f"Warnings:        {self.state.warnings}")
            print(f"Emergencies:     {self.state.emergencies}")
            print(f"Avg Latency:     {self.state.avg_latency:.4f}s")
            print("-" * 48)

            banner("RELAY DASHBOARD", BG_MAGENTA)
            print(f"Queue Size:      {len(self.state.relay_queue)}")
            print(f"Forwarded:       {self.state.forwarded}")
            print(f"Retried:         {self.state.retried}")
            print(f"Dropped:         {self.state.dropped}")
            print(f"Window State:    {'OPEN' if self.state.window_open else 'CLOSED'}")
            print("-" * 48)

            banner("SPACECRAFT FLEET", BG_YELLOW)
            for ship in self.state.fleet.values():
                print(
                    f"{ship.spacecraft_id:<10} | active={not ship.paused:<5} | sent={ship.sent:<4} "
                    f"| nominal={ship.nominal:<3} warning={ship.warning:<3} emergency={ship.emergency:<3} "
                    f"science={ship.science:<3} media={ship.media:<3}"
                )
            print("-" * 48)

    async def loop(self) -> None:
        """Main simulation loop.

        Each iteration:
        1. Optionally toggles the contact window.
        2. Generates new telemetry from active spacecraft.
        3. Enqueues bundles in the relay.
        4. If the relay window is open, attempts forwarding.
        5. Updates metrics and pushes snapshots to the UI.
        """
        tick = 1
        phase_changed_at = self.now_ts()
        window_duration = self.state.contact_closed_seconds
        self.state.window_open = False

        banner("SPACETIME BACKEND", BG_GREEN)
        await self.terminal_event("SYSTEM", "Backend simulator loop started", BG_GREEN)

        while True:
            if self.state.running:
                now = self.now_ts()

                # 1) Contact window behavior.
                if now - phase_changed_at >= window_duration:
                    self.state.window_open = not self.state.window_open
                    phase_changed_at = now

                    backlog = len(self.state.relay_queue)
                    open_seconds = 14 if backlog > 12 else 12 if backlog > 5 else self.state.contact_open_seconds
                    closed_seconds = 8 if backlog > 12 else 10 if backlog > 5 else self.state.contact_closed_seconds
                    window_duration = open_seconds if self.state.window_open else closed_seconds

                    await self.push_event({
                        "stage": "WINDOW",
                        "message": f"Relay window {'OPEN' if self.state.window_open else 'CLOSED'}",
                        "ts": self.now_ts(),
                        "node": self.state.relay_id,
                    })
                    await self.terminal_event(
                        "WINDOW",
                        f"{'OPEN' if self.state.window_open else 'CLOSED'} duration={window_duration}s q={len(self.state.relay_queue)}",
                        BG_CYAN if self.state.window_open else color_for_state("warning"),
                    )

                # 2) Generate telemetry from each non-paused spacecraft.
                for node in self.state.fleet.values():
                    if node.paused:
                        continue
                    if random.random() < 0.55:
                        telemetry = self.make_telemetry(node.spacecraft_id, tick)
                        bundle = self.qos.to_bundle(telemetry)
                        bundle["timeline"].append({"stage": "QUEUED", "ts": self.now_ts(), "node": self.state.relay_id})
                        self.state.relay_queue.append(bundle)
                        self.update_sensor_metrics(node, telemetry)

                        await self.push_event({
                            "stage": "CREATED",
                            "message": f"{bundle['bundle_id']} queued ({pri_label(bundle['priority'])})",
                            "ts": self.now_ts(),
                            "node": node.spacecraft_id,
                        })
                        await self.terminal_event(
                            "SENSOR",
                            f"SEND {node.spacecraft_id} tick={tick} type={telemetry['msg_type'].upper()} "
                            f"state={telemetry['state'].upper()} temp={telemetry['temperature_c']}C "
                            f"volt={telemetry['bus_voltage_v']}V size={telemetry['payload_size']}B",
                            color_for_state(telemetry["state"]),
                        )
                        await self.terminal_event(
                            "RELAY",
                            f"QUEUED {bundle['bundle_id']} qos={pri_label(bundle['priority'])} queue={len(self.state.relay_queue)}",
                            color_for_state(telemetry["state"]),
                        )
                        tick += 1

                # 3) Relay forwarding when the contact window is open.
                if self.state.window_open and self.state.relay_queue:
                    self.state.relay_queue.sort(key=lambda b: (-b["priority"], b["raw"]["timestamp"]))
                    batch = self.state.relay_queue[:8]
                    self.state.relay_queue = self.state.relay_queue[8:]

                    for bundle in batch:
                        # Simulated packet loss.
                        if random.random() < self.state.loss_rate:
                            bundle["retry_count"] += 1
                            self.state.retried += 1

                            if bundle["retry_count"] <= 3:
                                self.state.relay_queue.append(bundle)
                                await self.push_event({
                                    "stage": "RETRY",
                                    "message": f"Retry {bundle['bundle_id']} ({bundle['retry_count']})",
                                    "ts": self.now_ts(),
                                    "node": self.state.relay_id,
                                })
                                await self.terminal_event(
                                    "RELAY",
                                    f"LOSS {bundle['bundle_id']} -> requeue retry={bundle['retry_count']}",
                                    color_for_state("warning"),
                                )
                            else:
                                self.state.dropped += 1
                                await self.push_event({
                                    "stage": "DROP",
                                    "message": f"Dropped {bundle['bundle_id']} after max retry",
                                    "ts": self.now_ts(),
                                    "node": self.state.relay_id,
                                })
                                await self.terminal_event(
                                    "RELAY",
                                    f"DROP {bundle['bundle_id']} after max retry",
                                    color_for_state("emergency"),
                                )
                            continue

                        # Successful forwarding path.
                        bundle["timeline"].append({"stage": "SENT", "ts": self.now_ts(), "node": self.state.relay_id})
                        bundle["timeline"].append({"stage": "RELAYED", "ts": self.now_ts(), "node": self.state.relay_id})
                        bundle["timeline"].append({"stage": "DELIVERED", "ts": self.now_ts(), "node": "GROUND"})
                        bundle["timeline"].append({"stage": "ACKED", "ts": self.now_ts(), "node": "GROUND"})

                        self.state.forwarded += 1
                        self.state.received += 1
                        self.state.delivered += 1
                        self.state.acked += 1

                        raw = bundle["raw"]
                        if raw["state"] == "warning":
                            self.state.warnings += 1
                        if raw["state"] == "emergency":
                            self.state.emergencies += 1

                        latency = self.now_ts() - raw["timestamp"]
                        self.state.latencies.append(latency)
                        self.state.avg_latency = sum(self.state.latencies) / len(self.state.latencies)

                        await self.push_event({
                            "stage": "ACKED",
                            "message": f"ACK {bundle['bundle_id']} latency={latency:.3f}s",
                            "ts": self.now_ts(),
                            "node": "GROUND",
                        })
                        await self.terminal_event(
                            "RELAY",
                            f"FORWARD {bundle['bundle_id']} qos={pri_label(bundle['priority'])} retry={bundle['retry_count']}",
                            color_for_state(raw["state"]),
                        )
                        await self.terminal_event(
                            "GROUND",
                            f"DELIVERED {bundle['bundle_id']} from={raw['spacecraft_id']} latency={latency:.3f}s",
                            color_for_state(raw["state"]),
                        )

            await self.broadcast_snapshot()
            await asyncio.sleep(self.state.loop_delay)

    async def start_background_tasks(self) -> None:
        """Start simulator tasks when FastAPI starts."""
        if self._main_task is None:
            self._main_task = asyncio.create_task(self.loop())
        if self._dashboard_task is None:
            self._dashboard_task = asyncio.create_task(self.print_dashboards())

    async def stop_background_tasks(self) -> None:
        """Cancel tasks on server shutdown."""
        for task in [self._main_task, self._dashboard_task]:
            if task is not None:
                task.cancel()
        self._main_task = None
        self._dashboard_task = None
