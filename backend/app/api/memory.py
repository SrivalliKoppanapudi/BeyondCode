"""Explicit personal memory management. Retrieval consent never authorizes a write."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter
from pydantic import Field, StrictBool, model_validator
from sqlalchemy import delete, insert, select, update
from sqlalchemy.engine import RowMapping
from sqlalchemy.orm import Session

from app.api.core import DB, Expected, Limit
from app.api.profiles import IdempotencyKey, Owner
from app.core.errors import ApplicationError
from app.db.schema import ai_memories as memories
from app.db.schema import profiles
from app.modules.owned import (
    OwnedService,
    Page,
    Version,
    check_version,
    owned_row,
    page,
    profile,
    wire,
)
from app.modules.profiles.schemas import Input

router = APIRouter(prefix="/memories", tags=["memory"])


class Confirmation(Input):
    confirmed: StrictBool

    @model_validator(mode="after")
    def explicit(self) -> Confirmation:
        if not self.confirmed:
            raise ValueError("Confirmation required.")
        return self


class Memory(Confirmation):
    content: Annotated[str, Field(min_length=1, max_length=1000, pattern=r"\S")]


class Edit(Memory):
    expected_version: Version


def view(row: RowMapping) -> dict[str, object]:
    return wire(row, "id", "content", "active", "version", "confirmed_at")


def consent(account: RowMapping) -> None:
    if not account["memory_consent_at"]:
        raise ApplicationError(403, "consent_required", "Enable memory consent in settings first.")


@router.get("")
def inspect_memories(owner: Owner, db: DB, limit: Limit = 50, cursor: UUID | None = None) -> Page:
    with db.transaction(owner) as session:
        profile(session, owner)
        return page(
            session,
            memories,
            select(memories).where(memories.c.user_id == owner),
            limit,
            cursor,
            view,
        )


@router.post("", status_code=201)
def confirm(owner: Owner, db: DB, key: IdempotencyKey, body: Memory) -> dict[str, object]:
    def save(session: Session, account: RowMapping, now: datetime) -> dict[str, object]:
        consent(account)
        return view(
            session.execute(
                insert(memories)
                .values(user_id=owner, content=body.content, confirmed_at=now)
                .returning(memories)
            )
            .mappings()
            .one()
        )

    return OwnedService(db).post(
        owner, "memory.save", key, body, 201, save, replay_resource=(memories, view)
    )


@router.patch("/{identifier}")
def edit(owner: Owner, db: DB, identifier: UUID, body: Edit) -> dict[str, object]:
    with db.transaction(owner) as session:
        account = profile(session, owner, lock=True)
        check_version(owned_row(session, memories, owner, identifier), body.expected_version)
        consent(account)
        now = OwnedService(db).clock()
        return view(
            session.execute(
                update(memories)
                .where(memories.c.id == identifier, memories.c.user_id == owner)
                .values(
                    content=body.content,
                    version=body.expected_version + 1,
                    updated_at=now,
                    confirmed_at=now,
                )
                .returning(memories)
            )
            .mappings()
            .one()
        )


@router.delete("/{identifier}", status_code=204)
def forget(owner: Owner, db: DB, identifier: UUID, expected_version: Expected) -> None:
    with db.transaction(owner) as session:
        profile(session, owner, lock=True)
        check_version(owned_row(session, memories, owner, identifier), expected_version)
        session.execute(
            delete(memories).where(memories.c.id == identifier, memories.c.user_id == owner)
        )


@router.post("/purge")
def purge(owner: Owner, db: DB, key: IdempotencyKey, body: Confirmation) -> dict[str, object]:
    def remove(session: Session, account: RowMapping, now: datetime) -> dict[str, object]:
        ids = session.scalars(
            delete(memories).where(memories.c.user_id == owner).returning(memories.c.id)
        ).all()
        session.execute(
            update(profiles)
            .where(profiles.c.id == owner)
            .values(
                memory_retrieval_enabled=False,
                memory_consent_at=None,
                preferences_version=account["preferences_version"] + 1,
                updated_at=now,
            )
        )
        return {"deleted_count": len(ids)}

    return OwnedService(db).post(owner, "memory.purge", key, body, 200, remove)
