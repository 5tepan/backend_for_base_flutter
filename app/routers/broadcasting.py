from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.core.deps import get_config, get_current_user_id
from app.core.responses import api_error, api_ok
from app.ws.auth import private_channel_name, sign_channel_auth

router = APIRouter()


@router.post("/broadcasting/auth")
async def authorize_private_channel(
  request: Request,
  _user_id: str = Depends(get_current_user_id),
) -> dict:
  config = get_config(request)
  content_type = request.headers.get("content-type", "")

  if "application/json" in content_type:
    body = await request.json()
  else:
    form = await request.form()
    body = dict(form)

  channel_name = body.get("channel_name")
  socket_id = body.get("socket_id")

  if not isinstance(channel_name, str) or not channel_name.strip():
    return api_error(message="channelNameRequired", invalid_access_token=False)

  channel_name = channel_name.strip()
  if not channel_name.startswith("private-"):
    channel_name = private_channel_name(channel_name)

  socket_id_value = socket_id.strip() if isinstance(socket_id, str) else ""
  auth = sign_channel_auth(
    config=config,
    socket_id=socket_id_value,
    channel_name=channel_name,
  )
  return api_ok({"auth": auth})
