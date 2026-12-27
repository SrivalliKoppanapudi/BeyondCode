import hmac
from typing import cast

from fastapi import APIRouter, Request, Response
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool

from app.api.core import DB
from app.api.profiles import IdempotencyKey, Owner
from app.core.config import Settings
from app.core.errors import ApplicationError
from app.modules.telegram import LinkRequest, TelegramService, TelegramUpdate

router = APIRouter(prefix="/telegram", tags=["telegram"])


@router.post("/link-tokens", status_code=201)
def link(
    request: Request, db: DB, owner: Owner, key: IdempotencyKey, body: LinkRequest
) -> dict[str, object]:
    settings = cast(Settings, request.app.state.settings)
    if not settings.telegram_bot_username or not settings.telegram_webhook_secret:
        raise ApplicationError(503)
    return TelegramService(db).issue(
        owner,
        key,
        body,
        settings.telegram_bot_username,
        settings.telegram_webhook_secret.get_secret_value(),
    )


@router.get("/connection")
def connection(owner: Owner, db: DB) -> dict[str, object]:
    return TelegramService(db).connection(owner)


@router.delete("/connection", status_code=204)
def disconnect(owner: Owner, db: DB) -> Response:
    TelegramService(db).disconnect(owner)
    return Response(status_code=204)


@router.post("/webhook", status_code=204)
async def webhook(request: Request, db: DB) -> Response:
    settings = cast(Settings, request.app.state.settings)
    supplied = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "").encode()
    secret = settings.telegram_webhook_secret
    if secret is None or not hmac.compare_digest(supplied, secret.get_secret_value().encode()):
        raise ApplicationError(403)
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > 32_768:
            raise ApplicationError(413)
        data.extend(chunk)
    try:
        payload = TelegramUpdate.model_validate_json(data)
    except ValidationError:
        raise ApplicationError(422) from None
    await run_in_threadpool(TelegramService(db).accept_update, payload)
    return Response(status_code=204)
