from __future__ import annotations

import threading

from fastapi.testclient import TestClient

from app.main import app
from app.ws.auth import sign_channel_auth


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _login(client: TestClient, phone: str) -> str:
    verify = client.post("/api/auth/verify-code", json={"phone": phone, "code": "1234"})
    assert verify.json()["meta"]["success"] is True
    return verify.json()["data"]["session"]["access_token"]


def _subscribe_chat_channel(
    client: TestClient,
    ws,
    *,
    access_token: str,
    socket_id: str,
) -> None:
    auth_response = client.post(
        "/api/broadcasting/auth",
        json={
            "channel_name": "private-chat.message",
            "socket_id": socket_id,
        },
        headers=_auth_header(access_token),
    )
    auth_value = auth_response.json()["data"]["auth"]
    ws.send_json(
        {
            "action": "subscribe",
            "channel": "chat.message",
            "private": True,
            "auth": auth_value,
        }
    )
    subscribed = ws.receive_json()
    assert subscribed == {"type": "subscribed", "channel": "chat.message"}


def test_broadcasting_auth_contract():
    with TestClient(app) as client:
        access_token = _login(client, "+79990009988")
        auth = client.post(
            "/api/broadcasting/auth",
            json={"channel_name": "private-chat.message", "socket_id": "socket-1"},
            headers=_auth_header(access_token),
        )
        assert auth.status_code == 200
        body = auth.json()
        assert body["meta"]["success"] is True
        assert isinstance(body["data"]["auth"], str)


def test_websocket_subscribe_and_message_broadcast():
    with TestClient(app) as client:
        access_token = _login(client, "+79990009989")
        room_id = "room_0"
        client_message_id = "ws-msg-1"

        with client.websocket_connect(f"/ws?token={access_token}") as ws:
            connected = ws.receive_json()
            assert connected["type"] == "connected"
            _subscribe_chat_channel(
                client,
                ws,
                access_token=access_token,
                socket_id=connected["socket_id"],
            )

            sent = client.post(
                f"/api/chats/rooms/{room_id}/messages",
                json={"text": "ws hello", "client_message_id": client_message_id},
                headers=_auth_header(access_token),
            )
            assert sent.json()["meta"]["success"] is True

            event = ws.receive_json()
            assert event["type"] == "event"
            assert event["channel"] == "chat.message"
            assert event["event"] == "message.sent"
            assert event["data"]["message"]["client_message_id"] == client_message_id


def test_websocket_typing_broadcast_excludes_sender():
    with TestClient(app) as client:
        access_token = _login(client, "+79990009990")
        received: list[dict] = []

        def _reader(ws) -> None:
            received.append(ws.receive_json())

        with client.websocket_connect(f"/ws?token={access_token}") as ws:
            connected = ws.receive_json()
            config = app.state.config
            auth_value = sign_channel_auth(
                config=config,
                socket_id=connected["socket_id"],
                channel_name="private-chat.message",
            )
            ws.send_json(
                {
                    "action": "subscribe",
                    "channel": "chat.message",
                    "private": True,
                    "auth": auth_value,
                }
            )
            ws.receive_json()

            reader = threading.Thread(target=_reader, args=(ws,), daemon=True)
            reader.start()

            typing = client.post(
                "/api/chats/rooms/room_0/typing",
                json={"is_typing": True},
                headers=_auth_header(access_token),
            )
            assert typing.json()["meta"]["success"] is True

            reader.join(timeout=0.5)
            assert not received
