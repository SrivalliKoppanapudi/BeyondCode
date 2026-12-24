from starlette.requests import Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.api.errors import error_response


class UnexpectedErrorMiddleware:
    """Contain exception details before they reach the HTTP server's logger."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        started = False

        async def track_response(message: Message) -> None:
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
            await send(message)

        try:
            await self.app(scope, receive, track_response)
        except Exception:
            request = Request(scope)
            if started:
                request.state.error_code = "internal_error"
                # The server must abort the partial response without logging the original error.
                raise RuntimeError("HTTP response interrupted.") from None
            await error_response(request, 500)(scope, receive, send)
