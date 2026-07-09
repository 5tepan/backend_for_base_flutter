from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.core.config import AppConfig
from app.core.security import AuthError, verify_access_token
from app.ws.auth import private_channel_name, verify_channel_auth
from app.ws.manager import ws_manager

router = APIRouter()


def _get_config(websocket: WebSocket) -> AppConfig:
    return websocket.app.state.config  # type: ignore[no-any-return]


async def _send_error(websocket: WebSocket, message: str) -> None:
    await ws_manager.send_json(websocket, {"type": "error", "message": message})


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: Optional[str] = Query(default=None),
) -> None:
    config = _get_config(websocket)
    if token is None or not token.strip():
        await websocket.close(code=4401)
        return

    try:
        payload = verify_access_token(config=config, token=token.strip())
        user_id = payload["sub"]
        if not isinstance(user_id, str) or not user_id:
            raise AuthError("invalidAccessToken", invalid_access_token=True)
    except AuthError:
        await websocket.close(code=4401)
        return

    socket_id = ws_manager.create_socket_id()
    await ws_manager.connect(websocket, user_id=user_id, socket_id=socket_id)
    await ws_manager.send_json(
        websocket,
        {"type": "connected", "socket_id": socket_id},
    )

    try:
        while True:
            message = await websocket.receive_json()
            if not isinstance(message, dict):
                await _send_error(websocket, "invalidMessage")
                continue

            action = message.get("action")
            if action == "ping":
                await ws_manager.send_json(websocket, {"type": "pong"})
                continue

            if action == "subscribe":
                await _handle_subscribe(websocket, config=config, message=message)
                continue

            if action == "unsubscribe":
                await _handle_unsubscribe(websocket, message=message)
                continue

            await _send_error(websocket, "unknownAction")
    except WebSocketDisconnect:
        pass
    finally:
        await ws_manager.disconnect(websocket)


async def _handle_subscribe(
    websocket: WebSocket,
    *,
    config: AppConfig,
    message: dict[str, Any],
) -> None:
    channel = message.get("channel")
    if not isinstance(channel, str) or not channel.strip():
        await _send_error(websocket, "channelRequired")
        return

    channel = channel.strip()
    is_private = channel.startswith("private-") or message.get("private") is True
    if is_private:
        auth = message.get("auth")
        socket_id = ws_manager.get_socket_id(websocket)
        if not isinstance(auth, str) or not socket_id:
            await _send_error(websocket, "channelAuthRequired")
            return

        private_name = private_channel_name(channel)
        if not verify_channel_auth(
            config=config,
            socket_id=socket_id,
            channel_name=private_name,
            auth=auth,
        ):
            await _send_error(websocket, "channelAuthFailed")
            return

    normalized = await ws_manager.subscribe(websocket, channel)
    await ws_manager.send_json(websocket, {"type": "subscribed", "channel": normalized})


async def _handle_unsubscribe(websocket: WebSocket, *, message: dict[str, Any]) -> None:
    channel = message.get("channel")
    if not isinstance(channel, str) or not channel.strip():
        await _send_error(websocket, "channelRequired")
        return

    normalized = await ws_manager.unsubscribe(websocket, channel.strip())
    await ws_manager.send_json(websocket, {"type": "unsubscribed", "channel": normalized})
