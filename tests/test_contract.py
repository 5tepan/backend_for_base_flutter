from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_auth_shop_chat_contract():
    with TestClient(app) as client:
        phone = "+79990001122"
        send = client.post("/api/auth/send-code", json={"phone": phone})
        assert send.status_code == 200
        assert send.json()["meta"]["success"] is True

        verify = client.post("/api/auth/verify-code", json={"phone": phone, "code": "1234"})
        assert verify.status_code == 200
        body = verify.json()
        assert body["meta"]["success"] is True
        session = body["data"]["session"]
        access_token = session["access_token"]

        # Shop is authorized
        products = client.get(
            "/api/shop/products?page=0&pageSize=5",
            headers=_auth_header(access_token),
        )
        assert products.status_code == 200
        assert products.json()["meta"]["success"] is True
        assert isinstance(products.json()["data"]["products"], list)

        # Invalid access token must trigger refresh
        bad = client.get(
            "/api/shop/products?page=0&pageSize=5",
            headers=_auth_header("bad_token"),
        )
        assert bad.status_code == 200
        assert bad.json()["meta"]["success"] is False
        assert bad.json()["meta"]["invalidAccessToken"] is True

        # Chat: send json message and ensure it appears later in pagination.
        room_id = "room_0"
        client_message_id = "c1"
        sent = client.post(
            f"/api/chats/rooms/{room_id}/messages",
            json={"text": "hi", "client_message_id": client_message_id},
            headers=_auth_header(access_token),
        )
        assert sent.status_code == 200
        assert sent.json()["meta"]["success"] is True
        msg = sent.json()["data"]["message"]
        assert msg["client_message_id"] == client_message_id

        # Stored messages start at deterministic_index=48, so with pageSize=30
        # they should appear on page=1.
        fetched = client.get(
            f"/api/chats/rooms/{room_id}/messages?page=1&pageSize=30",
            headers=_auth_header(access_token),
        )
        assert fetched.status_code == 200
        assert fetched.json()["meta"]["success"] is True
        messages = fetched.json()["data"]["messages"]
        assert any(m.get("client_message_id") == client_message_id for m in messages)


def test_dynamic_form_schema_contract():
    """Public GET /forms/{id}/schema — Flutter DynamicFormApiImpl contract."""
    with TestClient(app) as client:
        demo = client.get("/api/forms/demo/schema")
        assert demo.status_code == 200
        body = demo.json()
        assert body["meta"]["success"] is True
        schema = body["data"]["form_schema"]
        assert schema["version"] == 1
        assert isinstance(schema["fields"], list)
        assert len(schema["fields"]) >= 1
        names = [f["name"] for f in schema["fields"]]
        assert "full_name" in names
        assert "email" in names
        field = next(f for f in schema["fields"] if f["name"] == "country")
        assert field["type"] == "select"
        assert isinstance(field["options"], list)
        assert field["options"][0]["value"] == "ru"

        feedback = client.get("/api/forms/feedback/schema")
        assert feedback.status_code == 200
        fb = feedback.json()
        assert fb["meta"]["success"] is True
        fb_names = [f["name"] for f in fb["data"]["form_schema"]["fields"]]
        assert fb_names != names
        assert "rating" in fb_names

        missing = client.get("/api/forms/unknown/schema")
        assert missing.status_code == 200
        assert missing.json()["meta"]["success"] is False
        assert missing.json()["meta"]["error"] == "dataNotFound"


def test_chat_messages_persist_across_restarts():
    phone = "+79990001133"
    room_id = "room_1"
    client_message_id = "persist-msg-1"

    with TestClient(app) as client:
        verify = client.post("/api/auth/verify-code", json={"phone": phone, "code": "1234"})
        access_token = verify.json()["data"]["session"]["access_token"]
        sent = client.post(
            f"/api/chats/rooms/{room_id}/messages",
            json={"text": "persist me", "client_message_id": client_message_id},
            headers=_auth_header(access_token),
        )
        assert sent.json()["meta"]["success"] is True

    with TestClient(app) as client:
        verify = client.post("/api/auth/verify-code", json={"phone": phone, "code": "1234"})
        access_token = verify.json()["data"]["session"]["access_token"]
        fetched = client.get(
            f"/api/chats/rooms/{room_id}/messages?page=1&pageSize=30",
            headers=_auth_header(access_token),
        )
        messages = fetched.json()["data"]["messages"]
        assert any(m.get("client_message_id") == client_message_id for m in messages)

