from __future__ import annotations

import datetime as dt
import mimetypes
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_config, get_current_user_id
from app.core.responses import api_error, api_ok
from app.db.session import get_db
from app.models.models import User
from app.schemas.chat import ChatAttachmentType, ChatMessageAttachment, ChatTypingRequest
from app.services.chat_service import ChatService

router = APIRouter()
service = ChatService()
db_dep = Depends(get_db)


@router.get("/chats/rooms")
async def fetch_rooms(
    page: int = 0,
    pageSize: int = 20,
    db: AsyncSession = db_dep,
    _user_id: str = Depends(get_current_user_id),
) -> dict:
    # Flutter использует query параметры `page` и `pageSize`.
    rooms = await service.list_rooms(db=db, page=page, page_size=pageSize)
    return api_ok({"rooms": [r.model_dump() for r in rooms]})


@router.get("/chats/rooms/{room_id}/messages")
async def fetch_messages(
    room_id: str,
    page: int = 0,
    pageSize: int = 30,
    db: AsyncSession = db_dep,
    _user_id: str = Depends(get_current_user_id),
) -> dict:
    messages = await service.list_messages(
        db=db, room_id=room_id, page=page, page_size=pageSize
    )
    return api_ok({"messages": [m.model_dump() for m in messages]})


@router.post("/chats/rooms/{room_id}/typing")
async def send_typing(
    room_id: str,
    body: ChatTypingRequest,
    db: AsyncSession = db_dep,
    user_id: str = Depends(get_current_user_id),
) -> dict:
    user_name = await _resolve_user_name(db=db, user_id=user_id)
    await service.send_typing(
        room_id=room_id,
        is_typing=body.is_typing,
        user_id=user_id,
        user_name=user_name,
    )
    return api_ok({})


async def _resolve_user_name(*, db: AsyncSession, user_id: str) -> str:
    user = await db.get(User, user_id)
    if user is None or not user.phone_number:
        return user_id
    return user.phone_number


def _guess_attachment_type(mime_type: Optional[str]) -> ChatAttachmentType:
    if not mime_type:
        return ChatAttachmentType.file
    if mime_type.startswith("image/"):
        return ChatAttachmentType.photo
    if mime_type.startswith("video/"):
        return ChatAttachmentType.video
    return ChatAttachmentType.file


@router.post("/chats/rooms/{room_id}/messages")
async def send_message(
    room_id: str,
    request: Request,
    db: AsyncSession = db_dep,
    _user_id: str = Depends(get_current_user_id),
) -> dict:
    config = get_config(request)
    upload_dir = Path(config.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)

    content_type = request.headers.get("content-type", "")

    try:
        stored_filenames: list[Optional[str]] = []
        if "application/json" in content_type:
            payload = await request.json()
            text = str(payload.get("text", "")).strip()
            client_message_id = str(payload.get("client_message_id", "")).strip()
            attachments: list[ChatMessageAttachment] = []
        else:
            form = await request.form()
            text = str(form.get("text") or "").strip()
            client_message_id = str(form.get("client_message_id") or "").strip()

            uploads = form.getlist("files[]")
            attachments = []
            for up in uploads:
                # Starlette returns UploadFile objects.
                mime = (
                    getattr(up, "content_type", None)
                    or mimetypes.guess_type(getattr(up, "filename", ""))[0]
                )
                att_type = _guess_attachment_type(mime)

                data = await up.read()
                original_name = Path(up.filename).name if up.filename else "upload"
                stored_name = (
                    f"{dt.datetime.now(dt.timezone.utc).timestamp()}_{original_name}"
                ).replace(" ", "_")
                stored_path = upload_dir / stored_name
                stored_path.write_bytes(data)

                url = f"{config.public_base_url}{config.api_prefix}/uploads/{stored_name}"
                attachments.append(
                    ChatMessageAttachment(
                        id=f"{client_message_id or 'att'}_{len(attachments)}",
                        url=url,
                        type=att_type,
                        thumbnail_url=None,
                    )
                )
                stored_filenames.append(stored_name)

        if not client_message_id:
            return api_error(message="clientMessageIdRequired", invalid_access_token=False)

        message = await service.send_message(
            db=db,
            room_id=room_id,
            user_id=_user_id,
            text=text,
            client_message_id=client_message_id,
            attachments=attachments,
            stored_filenames=stored_filenames,
        )
        return api_ok({"message": message.model_dump()})
    except Exception:
        return api_error(message="requestFailed", invalid_access_token=False, data={})
