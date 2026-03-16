"""FastAPI entry point for the Spacetime Networking Deluxe backend.

This file is the bridge between:
- frontend controls (HTTP endpoints)
- live frontend updates (websocket)
- simulation engine (Simulator)

Read this file top-to-bottom and you will see the full application flow.
"""

from __future__ import annotations

import json
import time
from collections import deque

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from logger import BG_GREEN, color_for_state, log
from models import AppState, FleetNode
from schemas import ConfigPayload, TogglePayload
from simulator import Simulator

app = FastAPI(title="Spacetime Networking Deluxe API")

# Allow the Vite frontend to call the API during local development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Shared application state used by both HTTP routes and the simulator.
state = AppState(
    fleet={
        "SC-ALPHA": FleetNode("SC-ALPHA"),
        "SC-BETA": FleetNode("SC-BETA"),
        "SC-GAMMA": FleetNode("SC-GAMMA"),
    }
)

# All currently connected websocket clients.
clients: set[WebSocket] = set()


def now_ts() -> float:
    return time.time()


async def broadcast_snapshot() -> None:
    """Push the latest state snapshot to every websocket client."""
    dead: list[WebSocket] = []
    payload = json.dumps({"type": "snapshot", "data": state.to_dict()})

    for ws in list(clients):
        try:
            await ws.send_text(payload)
        except Exception:
            dead.append(ws)

    for ws in dead:
        clients.discard(ws)


async def push_event(event: dict) -> None:
    """Append one event to the live timeline and notify the frontend."""
    state.timeline.appendleft(event)
    await broadcast_snapshot()


simulator = Simulator(state=state, broadcast_snapshot=broadcast_snapshot, push_event=push_event)


@app.get("/api/state")
async def get_state():
    """Return the current dashboard state."""
    return state.to_dict()


@app.post("/api/start")
async def start_system():
    """Enable the simulation loops without restarting the server."""
    state.running = True
    await push_event({
        "stage": "SYSTEM",
        "message": "System started",
        "ts": now_ts(),
        "node": "CONTROL",
    })
    await simulator.terminal_event("SYSTEM", "Simulation set to RUNNING", BG_GREEN)
    return {"ok": True}


@app.post("/api/stop")
async def stop_system():
    """Pause runtime activity while keeping the UI connected."""
    state.running = False
    await push_event({
        "stage": "SYSTEM",
        "message": "System stopped",
        "ts": now_ts(),
        "node": "CONTROL",
    })
    await simulator.terminal_event("SYSTEM", "Simulation set to STOPPED", color_for_state("warning"))
    return {"ok": True}


@app.post("/api/config")
async def apply_config(payload: ConfigPayload):
    """Update adjustable simulation parameters from the frontend."""
    if payload.loss_rate is not None:
        state.loss_rate = max(0.0, min(1.0, payload.loss_rate))
    if payload.loop_delay is not None:
        state.loop_delay = max(0.05, min(2.0, payload.loop_delay))

    await push_event({
        "stage": "CONFIG",
        "message": f"Applied config loss={state.loss_rate:.2f}, loop={state.loop_delay:.2f}",
        "ts": now_ts(),
        "node": "CONTROL",
    })
    await simulator.terminal_event(
        "CONFIG",
        f"loss_rate={state.loss_rate:.2f} loop_delay={state.loop_delay:.2f}",
        color_for_state("science"),
    )
    return {"ok": True, "state": state.to_dict()}


@app.post("/api/fleet/toggle")
async def toggle_fleet(payload: TogglePayload):
    """Pause or resume one spacecraft source."""
    node = state.fleet.get(payload.spacecraft_id)
    if not node:
        return {"ok": False, "error": "Spacecraft not found"}

    node.paused = not node.paused
    await push_event({
        "stage": "FLEET",
        "message": f"{node.spacecraft_id} {'paused' if node.paused else 'resumed'}",
        "ts": now_ts(),
        "node": node.spacecraft_id,
    })
    await simulator.terminal_event(
        "FLEET",
        f"{node.spacecraft_id} {'paused' if node.paused else 'resumed'}",
        color_for_state("media"),
    )
    return {"ok": True, "paused": node.paused}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Realtime channel used by the frontend dashboard."""
    await websocket.accept()
    clients.add(websocket)
    await websocket.send_text(json.dumps({"type": "snapshot", "data": state.to_dict()}))
    try:
        while True:
            # The frontend currently keeps the socket open without sending messages.
            # We still read so we can detect disconnects cleanly.
            await websocket.receive_text()
    except WebSocketDisconnect:
        clients.discard(websocket)


@app.on_event("startup")
async def startup_event():
    """Start background tasks once the API server boots."""
    await simulator.start_background_tasks()
    log("SYSTEM", "FastAPI startup complete", BG_GREEN)


@app.on_event("shutdown")
async def shutdown_event():
    """Stop background tasks when the API server exits."""
    await simulator.stop_background_tasks()
    log("SYSTEM", "FastAPI shutdown complete", color_for_state("warning"))
