from __future__ import annotations

import datetime as dt
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class ChatAttachmentType(str, Enum):
    photo = "photo"
    video = "video"
    file = "file"


class ChatMessageAttachment(BaseModel):
    id: str
    url: str
    type: ChatAttachmentType
    thumbnail_url: Optional[str] = None


class ChatRoom(BaseModel):
    id: str
    title: str
    last_message_text: Optional[str] = None
    last_message_at: Optional[dt.datetime] = None
    unread_count: int = 0
    avatar_url: Optional[str] = None


class ChatMessage(BaseModel):
    id: str
    room_id: str
    text: str
    sender_id: str
    created_at: Optional[dt.datetime] = None
    sender_name: Optional[str] = None
    is_outgoing: bool = False
    client_message_id: Optional[str] = None
    attachments: list[ChatMessageAttachment] = Field(default_factory=list)


class ChatTypingRequest(BaseModel):
    is_typing: bool
