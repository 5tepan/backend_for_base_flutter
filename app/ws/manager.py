from __future__ import annotations

import secrets
from typing import Any, Optional

from fastapi import WebSocket


class WebSocketManager:
    """In-memory pub/sub for JSON WebSocket events."""

    def __init__(self) -> None:
        self._connections: dict[WebSocket, dict[str, Any]] = {}
        self._channels: dict[str, set[WebSocket]] = {}

    @staticmethod
    def _normalize_channel(channel: str) -> str:
        if channel.startswith("private-"):
            return channel.removeprefix("private-")
        return channel

    def create_socket_id(self) -> str:
        return secrets.token_hex(12)

    async def connect(self, websocket: WebSocket, *, user_id: str, socket_id: str) -> None:
        await websocket.accept()
        self._connections[websocket] = {
            "user_id": user_id,
            "socket_id": socket_id,
            "channels": set(),
        }

    async def disconnect(self, websocket: WebSocket) -> None:
        meta = self._connections.pop(websocket, None)
        if meta is None:
            return

        for channel in list(meta["channels"]):
            subscribers = self._channels.get(channel)
            if subscribers is None:
                continue
            subscribers.discard(websocket)
            if not subscribers:
                self._channels.pop(channel, None)

    def get_socket_id(self, websocket: WebSocket) -> Optional[str]:
        meta = self._connections.get(websocket)
        if meta is None:
            return None
        socket_id = meta.get("socket_id")
        return socket_id if isinstance(socket_id, str) else None

    def get_user_id(self, websocket: WebSocket) -> Optional[str]:
        meta = self._connections.get(websocket)
        if meta is None:
            return None
        user_id = meta.get("user_id")
        return user_id if isinstance(user_id, str) else None

    async def subscribe(self, websocket: WebSocket, channel: str) -> str:
        normalized = self._normalize_channel(channel)
        meta = self._connections.get(websocket)
        if meta is None:
            raise RuntimeError("WebSocket is not connected")

        meta["channels"].add(normalized)
        self._channels.setdefault(normalized, set()).add(websocket)
        return normalized

    async def unsubscribe(self, websocket: WebSocket, channel: str) -> str:
        normalized = self._normalize_channel(channel)
        meta = self._connections.get(websocket)
        if meta is not None:
            meta["channels"].discard(normalized)

        subscribers = self._channels.get(normalized)
        if subscribers is not None:
            subscribers.discard(websocket)
            if not subscribers:
                self._channels.pop(normalized, None)
        return normalized

    async def send_json(self, websocket: WebSocket, payload: dict[str, Any]) -> None:
        if websocket not in self._connections:
            return
        await websocket.send_json(payload)

    async def broadcast(
        self,
        *,
        channel: str,
        event: str,
        data: dict[str, Any],
        exclude_user_id: Optional[str] = None,
    ) -> None:
        normalized = self._normalize_channel(channel)
        subscribers = list(self._channels.get(normalized, set()))
        payload = {
            "type": "event",
            "channel": normalized,
            "event": event,
            "data": data,
        }

        for websocket in subscribers:
            if exclude_user_id is not None:
                user_id = self.get_user_id(websocket)
                if user_id == exclude_user_id:
                    continue
            await self.send_json(websocket, payload)


ws_manager = WebSocketManager()
