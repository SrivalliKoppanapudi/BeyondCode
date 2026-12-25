from typing import Literal, cast

from fastapi import APIRouter, Request, Response, status
from pydantic import BaseModel

from app.db.session import Database

router = APIRouter(prefix="/health", tags=["health"])


class Liveness(BaseModel):
    status: Literal["ok"]


class Readiness(BaseModel):
    status: Literal["ready", "not_ready"]


@router.get("")
async def health() -> Liveness:
    return Liveness(status="ok")


@router.get(
    "/ready",
    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
    responses={status.HTTP_200_OK: {"model": Readiness, "description": "Ready"}},
)
def readiness(request: Request, response: Response) -> Readiness:
    response.headers["Cache-Control"] = "no-store"
    database = cast(Database | None, request.app.state.database)
    if database is not None and database.ready():
        response.status_code = status.HTTP_200_OK
        return Readiness(status="ready")
    return Readiness(status="not_ready")
