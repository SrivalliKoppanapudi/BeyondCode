import base64
import hmac
import re
from datetime import datetime, timedelta
from hashlib import sha256
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, StrictInt
from sqlalchemy import delete, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.errors import ApplicationError
from app.db.schema import telegram_connections, telegram_link_tokens
from app.modules.owned import OwnedService, profile
from app.modules.profiles.schemas import Input


class LinkRequest(Input):
    pass


class TelegramUser(BaseModel):
    id: StrictInt


class TelegramChat(TelegramUser):
    type: Literal["private", "group", "supergroup", "channel"]


class TelegramMessage(BaseModel):
    chat: TelegramChat
    sender: TelegramUser | None = Field(None, alias="from")
    text: str = ""


class TelegramUpdate(BaseModel):
    update_id: StrictInt = Field(ge=0, le=2147483647)
    message: TelegramMessage | None = None


def link_hash(token: str) -> bytes:
    return sha256(token.encode()).digest()


class TelegramService(OwnedService):
    def issue(
        self, owner: UUID, key: UUID, body: LinkRequest, username: str, secret: str
    ) -> dict[str, object]:
        # The replay ledger only stores expiry. The one-use token is derived from a server key.
        material = f"beyondcode.telegram-link:{owner}:{key}".encode()
        token = (
            base64.urlsafe_b64encode(hmac.digest(secret.encode(), material, "sha256"))
            .decode()
            .rstrip("=")
        )

        def operation(session: Session, _account: object, now: datetime) -> dict[str, object]:
            expiry = now + timedelta(minutes=10)
            self.revoke_tokens(session, owner, now)
            stored = session.scalar(
                insert(telegram_link_tokens)
                .values(
                    user_id=owner,
                    token_hash=link_hash(token),
                    expires_at=expiry,
                )
                .on_conflict_do_nothing()
                .returning(telegram_link_tokens.c.expires_at)
            )
            if stored is None:
                raise ApplicationError(409, "link_key_expired", "Use a new link request key.")
            return {"expires_at": expiry}

        result = self.post(owner, "telegram.link", key, body, 201, operation)
        return result | {"link_url": f"https://t.me/{username}?start={token}"}

    @staticmethod
    def revoke_tokens(session: Session, owner: UUID, now: datetime) -> None:
        session.execute(
            update(telegram_link_tokens)
            .where(
                telegram_link_tokens.c.user_id == owner,
                telegram_link_tokens.c.consumed_at.is_(None),
            )
            .values(consumed_at=now)
        )

    def connection(self, owner: UUID) -> dict[str, object]:
        with self.database.transaction(owner) as session:
            profile(session, owner)
            linked = session.scalar(
                select(telegram_connections.c.linked_at).where(
                    telegram_connections.c.user_id == owner,
                    telegram_connections.c.disabled_at.is_(None),
                )
            )
            return {"connected": linked is not None, "linked_at": linked}

    def disconnect(self, owner: UUID) -> None:
        with self.database.transaction(owner) as session:
            profile(session, owner, lock=True)
            self.revoke_tokens(session, owner, self.clock())
            session.execute(
                delete(telegram_connections).where(telegram_connections.c.user_id == owner)
            )

    def accept_update(self, update: TelegramUpdate) -> None:
        message = update.message
        if (
            message is None
            or message.chat.type != "private"
            or message.sender is None
            or not 0 < message.chat.id < 2**52
            or message.sender.id != message.chat.id
        ):
            return
        match = re.fullmatch(r"/start ([A-Za-z0-9_-]{43})", message.text)
        if not match:
            return
        try:
            with self.database.engine.begin() as connection:
                connection.execute(text("SET LOCAL statement_timeout = '3000ms'"))
                connection.execute(
                    text("SELECT beyondcode.accept_telegram_start(:update, :hash, :chat, :now)"),
                    {
                        "update": update.update_id,
                        "hash": link_hash(match[1]),
                        "chat": str(message.chat.id),
                        "now": self.clock(),
                    },
                )
        except SQLAlchemyError:
            raise ApplicationError(503) from None
