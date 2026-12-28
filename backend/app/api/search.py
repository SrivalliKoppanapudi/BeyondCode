from fastapi import APIRouter

from app.api.core import DB
from app.api.profiles import Owner
from app.modules.search import Query, search

router = APIRouter(tags=["search"])


@router.post("/journal/search")
def notes(owner: Owner, db: DB, body: Query) -> dict[str, object]:
    return {"items": search(db, owner, "note", body)}


@router.post("/memories/search")
def memories(owner: Owner, db: DB, body: Query) -> dict[str, object]:
    return {"items": search(db, owner, "memory", body)}


@router.post("/resources/search")
def resources(owner: Owner, db: DB, body: Query) -> dict[str, object]:
    return {"items": search(db, owner, "resource", body)}
