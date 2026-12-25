from typing import cast

from fastapi import Request
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse

from app.core.errors import ApplicationError

HTTP_ERRORS = {
    400: ("invalid_request", "The request is invalid."),
    401: ("invalid_token", "Authentication is required."),
    403: ("forbidden", "This operation is not permitted."),
    404: ("not_found", "The resource was not found."),
    405: ("method_not_allowed", "This method is not allowed."),
    409: ("conflict", "The request conflicts with current state."),
    422: ("validation_failed", "The request did not pass validation."),
    429: ("rate_limited", "Too many requests."),
    500: ("internal_error", "An internal error occurred."),
    503: ("provider_unavailable", "The service is temporarily unavailable."),
}
PROTOCOL_HEADERS = {"allow", "retry-after", "www-authenticate"}


def error_response(
    request: Request,
    status: int,
    headers: dict[str, str] | None = None,
    public_error: tuple[str, str] | None = None,
) -> JSONResponse:
    code, message = public_error or HTTP_ERRORS.get(
        status, ("http_error", "The request could not be completed.")
    )
    request.state.error_code = code
    return JSONResponse(
        status_code=status,
        headers=headers,
        content={
            "error": {
                "code": code,
                "message": message,
                "fields": {},
                "request_id": request.state.request_id,
            }
        },
    )


async def handle_http_error(request: Request, exception: Exception) -> JSONResponse:
    # Starlette dispatches this handler only for HTTPException.
    error = cast(HTTPException, exception)
    headers = {
        name: value
        for name, value in (error.headers or {}).items()
        if name.lower() in PROTOCOL_HEADERS
    }
    return error_response(request, error.status_code, headers)


async def handle_application_error(request: Request, exception: Exception) -> JSONResponse:
    error = cast(ApplicationError, exception)
    headers = {"WWW-Authenticate": "Bearer"} if error.status == 401 else None
    return error_response(request, error.status, headers, error.public_error)


async def handle_validation_error(request: Request, _error: Exception) -> JSONResponse:
    return error_response(request, 422)
