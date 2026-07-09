from __future__ import annotations

from typing import Optional

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import AppConfig
from app.core.security import AuthError, verify_access_token

bearer_scheme = HTTPBearer(auto_error=False)
bearer_credentials_dep = Depends(bearer_scheme)


def get_config(request: Request) -> AppConfig:
    return request.app.state.config  # type: ignore[no-any-return]


async def get_current_user_id(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = bearer_credentials_dep,
) -> str:
    config = get_config(request)
    token = credentials.credentials if credentials else None
    if token is None or not token.strip():
        raise AuthError("invalidAccessToken", invalid_access_token=True)

    payload = verify_access_token(config=config, token=token.strip())
    sub = payload.get("sub")
    if not isinstance(sub, str) or not sub:
        raise AuthError("invalidAccessToken", invalid_access_token=True)
    return sub
