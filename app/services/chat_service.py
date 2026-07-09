from __future__ import annotations

import datetime as dt
import secrets
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.models import ChatMessage as ChatMessageModel
from app.models.models import ChatMessageAttachment as ChatMessageAttachmentModel
from app.models.models import ChatRoom as ChatRoomModel
from app.schemas.chat import (
    ChatAttachmentType,
    ChatMessage,
    ChatMessageAttachment,
    ChatRoom,
)
from app.ws.manager import ws_manager

CHAT_MESSAGE_CHANNEL = "chat.message"


class ChatService:
    _TOTAL_ROOMS = 12
    _MESSAGES_PER_ROOM = 48

    _ROOM_TITLES = [
        "Поддержка",
        "Менеджер Анна",
        "Доставка",
        "Василий Петров",
        "Мария К.",
        "Отдел продаж",
    ]

    _LAST_MESSAGES = [
        "Добрый день! Чем могу помочь?",
        "Заказ уже в пути",
        "Спасибо, всё получилось",
        "Можете уточнить адрес?",
        "Хорошо, жду звонка",
        "Отправили счёт на почту",
    ]

    @staticmethod
    def _utcnow() -> dt.datetime:
        return dt.datetime.now(dt.timezone.utc)

    @staticmethod
    def _room_index(room_id: str) -> Optional[int]:
        if not room_id.startswith("room_"):
            return None
        try:
            idx = int(room_id.replace("room_", ""))
        except ValueError:
            return None
        return idx

    @staticmethod
    def _room_from_model(row: ChatRoomModel) -> ChatRoom:
        return ChatRoom(
            id=row.id,
            title=row.title,
            last_message_text=row.last_message_text,
            last_message_at=row.last_message_at,
            unread_count=row.unread_count,
            avatar_url=row.avatar_url,
        )

    @staticmethod
    def _message_from_model(row: ChatMessageModel) -> ChatMessage:
        attachments = [
            ChatMessageAttachment(
                id=att.id,
                url=att.url,
                type=ChatAttachmentType(att.type),
                thumbnail_url=att.thumbnail_url,
            )
            for att in row.attachments
        ]
        return ChatMessage(
            id=row.id,
            room_id=row.room_id,
            text=row.text,
            sender_id=row.sender_id,
            created_at=row.created_at,
            sender_name=row.sender_name,
            is_outgoing=row.is_outgoing,
            client_message_id=row.client_message_id,
            attachments=attachments,
        )

    async def ensure_rooms_seeded(self, db: AsyncSession) -> None:
        count = await db.scalar(select(func.count()).select_from(ChatRoomModel))
        if count:
            return

        now = self._utcnow()
        for idx in range(self._TOTAL_ROOMS):
            db.add(
                ChatRoomModel(
                    id=f"room_{idx}",
                    title=self._ROOM_TITLES[idx % len(self._ROOM_TITLES)],
                    last_message_text=self._LAST_MESSAGES[idx % len(self._LAST_MESSAGES)],
                    last_message_at=now - dt.timedelta(minutes=(idx * 17 + 3)),
                    unread_count=0 if idx % 2 == 0 else (idx % 4) + 1,
                    avatar_url=None,
                )
            )
        await db.commit()

    async def list_rooms(self, *, db: AsyncSession, page: int, page_size: int) -> list[ChatRoom]:
        page = max(0, page)
        page_size = max(1, page_size)

        start = page * page_size
        if start >= self._TOTAL_ROOMS:
            return []

        result = await db.execute(
            select(ChatRoomModel)
            .order_by(ChatRoomModel.id)
            .offset(start)
            .limit(page_size)
        )
        return [self._room_from_model(row) for row in result.scalars().all()]

    def _deterministic_message(
        self,
        *,
        room_id: str,
        room_index: int,
        i: int,
        now: dt.datetime,
    ) -> ChatMessage:
        is_outgoing = i % 2 == 1
        sender_id = "me" if is_outgoing else f"user_{room_index}"
        chat_title = self._ROOM_TITLES[room_index % len(self._ROOM_TITLES)]
        sender_name = "Вы" if is_outgoing else chat_title
        text = (
            f"Моё сообщение №{i + 1}"
            if is_outgoing
            else f"Ответ собеседника №{i + 1} в чате «{chat_title}»"
        )
        return ChatMessage(
            id=f"{room_id}_message_{i}",
            room_id=room_id,
            text=text,
            sender_id=sender_id,
            created_at=now - dt.timedelta(minutes=((self._MESSAGES_PER_ROOM - i) * 3)),
            sender_name=sender_name,
            is_outgoing=is_outgoing,
            client_message_id=None,
            attachments=[],
        )

    async def _load_stored_messages(self, db: AsyncSession, room_id: str) -> list[ChatMessage]:
        result = await db.execute(
            select(ChatMessageModel)
            .where(ChatMessageModel.room_id == room_id)
            .options(selectinload(ChatMessageModel.attachments))
            .order_by(ChatMessageModel.created_at)
        )
        return [self._message_from_model(row) for row in result.scalars().all()]

    async def list_messages(
        self, *, db: AsyncSession, room_id: str, page: int, page_size: int
    ) -> list[ChatMessage]:
        page = max(0, page)
        page_size = max(1, page_size)

        room_index = self._room_index(room_id)
        if room_index is None:
            return []

        stored = await self._load_stored_messages(db, room_id)
        total = self._MESSAGES_PER_ROOM + len(stored)

        offset = page * page_size
        if offset >= total:
            return []

        end = min(total, offset + page_size)
        now = self._utcnow()

        stored_latest = None
        if stored:
            stored_latest = max(
                (m.created_at for m in stored if m.created_at is not None), default=None
            )

        anchor_now = now
        if stored_latest is not None:
            anchor_now = stored_latest + dt.timedelta(minutes=3) - dt.timedelta(seconds=1)

        result: list[ChatMessage] = []
        for i in range(offset, end):
            if i < self._MESSAGES_PER_ROOM:
                result.append(
                    self._deterministic_message(
                        room_id=room_id,
                        room_index=room_index,
                        i=i,
                        now=anchor_now,
                    )
                )
            else:
                stored_index = i - self._MESSAGES_PER_ROOM
                result.append(stored[stored_index])
        return result

    async def send_typing(
        self,
        *,
        room_id: str,
        is_typing: bool,
        user_id: str,
        user_name: Optional[str] = None,
    ) -> None:
        event = "typing.start" if is_typing else "typing.stop"
        await ws_manager.broadcast(
            channel=CHAT_MESSAGE_CHANNEL,
            event=event,
            data={
                "room_id": room_id,
                "user_id": user_id,
                "user_name": user_name or user_id,
            },
            exclude_user_id=user_id,
        )

    async def send_message(
        self,
        *,
        db: AsyncSession,
        room_id: str,
        user_id: str,
        text: str,
        client_message_id: str,
        attachments: list[ChatMessageAttachment],
        stored_filenames: list[Optional[str]] | None = None,
    ) -> ChatMessage:
        _ = user_id  # `sender_id` для UI контрактно должен быть `"me"` для outgoing-сообщений
        now = self._utcnow()

        stored = await self._load_stored_messages(db, room_id)
        message_index = self._MESSAGES_PER_ROOM + len(stored)
        server_id = f"{room_id}_message_{message_index}_{secrets.token_hex(4)}"

        message_row = ChatMessageModel(
            id=server_id,
            room_id=room_id,
            text=text,
            sender_id="me",
            created_at=now,
            sender_name="Вы",
            is_outgoing=True,
            client_message_id=client_message_id,
        )
        db.add(message_row)

        stored_filenames = stored_filenames or [None] * len(attachments)
        for att, stored_filename in zip(attachments, stored_filenames):
            db.add(
                ChatMessageAttachmentModel(
                    id=att.id,
                    message_id=server_id,
                    url=att.url,
                    type=att.type.value,
                    thumbnail_url=att.thumbnail_url,
                    stored_filename=stored_filename,
                )
            )

        room = await db.get(ChatRoomModel, room_id)
        if room is not None:
            if text:
                room.last_message_text = text
            elif attachments:
                room.last_message_text = attachments[0].url
            room.last_message_at = now

        await db.commit()
        await db.refresh(message_row, attribute_names=["attachments"])

        message = self._message_from_model(message_row)
        await ws_manager.broadcast(
            channel=CHAT_MESSAGE_CHANNEL,
            event="message.sent",
            data={"message": message.model_dump(mode="json")},
        )
        return message
