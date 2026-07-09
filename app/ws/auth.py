from __future__ import annotations

import hashlib
import hmac

from app.core.config import AppConfig


def private_channel_name(channel: str) -> str:
    if channel.startswith("private-"):
        return channel
    return f"private-{channel}"


def sign_channel_auth(*, config: AppConfig, socket_id: str, channel_name: str) -> str:
    message = f"{socket_id}:{channel_name}".encode()
    digest = hmac.new(
        config.jwt_secret.encode(),
        message,
        hashlib.sha256,
    ).hexdigest()
    return f"{config.ws_app_key}:{digest}"


def verify_channel_auth(
    *,
    config: AppConfig,
    socket_id: str,
    channel_name: str,
    auth: str,
) -> bool:
    expected = sign_channel_auth(config=config, socket_id=socket_id, channel_name=channel_name)
    return hmac.compare_digest(expected, auth)
