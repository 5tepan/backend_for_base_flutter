from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Optional

from jose import JWTError, jwt

from app.core.config import AppConfig


@dataclass
class AuthError(Exception):
    message: str
    invalid_access_token: bool = False


def create_access_token(
    *,
    config: AppConfig,
    subject: str,
    now_ts: Optional[float] = None,
) -> str:
    now_ts = now_ts if now_ts is not None else time.time()
    exp_ts = int(now_ts) + int(config.access_token_ttl_seconds)

    payload = {
        "sub": subject,
        "type": "access",
        "iat": int(now_ts),
        "exp": exp_ts,
    }

    return jwt.encode(payload, config.jwt_secret, algorithm="HS256")


def verify_access_token(*, config: AppConfig, token: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(token, config.jwt_secret, algorithms=["HS256"])
        if payload.get("type") != "access":
            raise AuthError("invalidAccessToken", invalid_access_token=True)
        sub = payload.get("sub")
        if not isinstance(sub, str) or not sub:
            raise AuthError("invalidAccessToken", invalid_access_token=True)
        return payload
    except JWTError as e:
        # Includes expiration and signature issues.
        raise AuthError("invalidAccessToken", invalid_access_token=True) from e
