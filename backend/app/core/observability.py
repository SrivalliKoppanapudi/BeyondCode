import json
from datetime import UTC, datetime
from time import perf_counter
from uuid import uuid4

from starlette.datastructures import MutableHeaders
from starlette.routing import Route
from starlette.types import ASGIApp, Message, Receive, Scope, Send

REQUEST_ID_HEADER = "X-Request-ID"
HTTP_METHODS = {"CONNECT", "DELETE", "GET", "HEAD", "OPTIONS", "PATCH", "POST", "PUT", "TRACE"}


def emit_event(event: str, **fields: str | int | float | None) -> None:
    record = {
        "timestamp_utc": datetime.now(UTC).isoformat(),
        "level": "info",
        "event": event,
        "service_role": "api",
        **fields,
    }
    try:
        print(json.dumps(record), flush=True)
    except OSError:
        # An unavailable stdout sink must not disrupt HTTP or lifespan.
        pass


class RequestObservabilityMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        state = scope.setdefault("state", {})
        request_id = str(uuid4())
        state["request_id"] = request_id
        started = perf_counter()
        status = 500

        async def correlate(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                MutableHeaders(scope=message)[REQUEST_ID_HEADER] = request_id
            await send(message)

        try:
            await self.app(scope, receive, correlate)
        finally:
            route = scope.get("route")
            method = scope["method"]
            emit_event(
                "http_request_finished",
                request_id=request_id,
                method=method if method in HTTP_METHODS else "OTHER",
                route_template=route.path if isinstance(route, Route) else None,
                status=status,
                duration_ms=round((perf_counter() - started) * 1000, 2),
                error_code=state.get("error_code"),
            )
