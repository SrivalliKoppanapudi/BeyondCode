from typing import Literal

from fastapi import APIRouter, Response, status
from pydantic import BaseModel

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
async def readiness(response: Response) -> Readiness:
    response.headers["Cache-Control"] = "no-store"
    # Recovery to ready requires the database and pgvector checks in the API contract.
    return Readiness(status="not_ready")
