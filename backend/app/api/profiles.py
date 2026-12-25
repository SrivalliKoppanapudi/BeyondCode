from typing import Annotated, cast
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request, status
from starlette.exceptions import HTTPException

from app.core.auth import require_owner
from app.db.session import Database
from app.modules.profiles.schemas import (
    Onboarding,
    OnboardingResult,
    PreviewRequest,
    Profile,
    SettingsPreview,
    UpdateRequest,
)
from app.modules.profiles.service import ProfileService

router = APIRouter(tags=["profile"])
Owner = Annotated[UUID, Depends(require_owner)]
IdempotencyKey = Annotated[UUID, Header(alias="Idempotency-Key")]


def profile_service(request: Request) -> ProfileService:
    database = cast(Database | None, request.app.state.database)
    if database is None:
        raise HTTPException(503)
    return ProfileService(database)


Service = Annotated[ProfileService, Depends(profile_service)]


@router.get("/me")
def get_profile(owner: Owner, service: Service) -> Profile:
    return service.get(owner)


@router.post("/onboarding", status_code=status.HTTP_201_CREATED)
def onboard(
    body: Onboarding, owner: Owner, key: IdempotencyKey, service: Service
) -> OnboardingResult:
    return service.onboard(owner, key, body)


@router.post("/settings/previews")
def preview_settings(
    body: PreviewRequest,
    owner: Owner,
    key: IdempotencyKey,
    service: Service,
) -> SettingsPreview:
    return service.preview(owner, key, body)


@router.patch("/me")
def update_profile(body: UpdateRequest, owner: Owner, service: Service) -> Profile:
    return service.update(owner, body)
