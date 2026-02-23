"""
WebSocket route — /ws/live

Broadcasts real-time anomaly events to all connected dashboard clients.
"""

import json
from typing import Set

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter(tags=["WebSocket"])

# Connected clients
_clients: Set[WebSocket] = set()


@router.websocket("/ws/live")
async def websocket_endpoint(ws: WebSocket):
    """Accept WebSocket connections for real-time anomaly feed."""
    await ws.accept()
    _clients.add(ws)
    print(f"[WS] Client connected. Total: {len(_clients)}")
    try:
        while True:
            # Keep connection alive; optionally accept client messages
            data = await ws.receive_text()
            # Echo back or ignore
    except WebSocketDisconnect:
        _clients.discard(ws)
        print(f"[WS] Client disconnected. Total: {len(_clients)}")


async def broadcast(event: dict):
    """Broadcast an event to all connected WebSocket clients."""
    global _clients
    if not _clients:
        return
    payload = json.dumps(event, default=str)
    disconnected = set()
    for ws in _clients:
        try:
            await ws.send_text(payload)
        except Exception:
            disconnected.add(ws)
    _clients -= disconnected
