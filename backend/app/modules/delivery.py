import json
from dataclasses import dataclass
from http.client import HTTPException, HTTPSConnection
from typing import Literal, Protocol


@dataclass(frozen=True)
class Delivery:
    outcome: Literal["accepted", "transient", "permanent", "unknown"]
    error: str | None = None
    provider_message_id: str | None = None
    retry_after: int = 0


class Sender(Protocol):
    def send(self, chat: str, title: str) -> Delivery: ...


class TelegramSender:
    def __init__(self, token: str, app_url: str) -> None:
        self.token = token
        self.app_url = app_url

    def send(self, chat: str, title: str) -> Delivery:
        connection = HTTPSConnection("api.telegram.org", timeout=8)
        try:
            body = json.dumps(
                {
                    "chat_id": chat,
                    "text": f"{title}\n\n{self.app_url}",
                    "link_preview_options": {"is_disabled": True},
                }
            ).encode()
            connection.request(
                "POST", f"/bot{self.token}/sendMessage", body, {"Content-Type": "application/json"}
            )
            response = connection.getresponse()
            status = response.status
            if status >= 500:
                return Delivery("transient", "provider_unavailable")
            response_bytes = response.read(32769)
            if len(response_bytes) > 32768:
                return Delivery("unknown", "invalid_provider_response")
            payload = json.loads(response_bytes)
        except OSError, HTTPException, ValueError:
            return Delivery("unknown", "provider_response_unknown")
        finally:
            connection.close()
        if not isinstance(payload, dict):
            return Delivery("unknown", "invalid_provider_response")
        if status == 429:
            parameters = payload.get("parameters")
            retry = parameters.get("retry_after") if isinstance(parameters, dict) else None
            return Delivery(
                "transient",
                "provider_rate_limited",
                retry_after=retry if type(retry) is int and retry >= 0 else 0,
            )
        if 400 <= status < 500:
            return Delivery("permanent", "provider_rejected")
        if status == 200 and payload.get("ok") is True:
            result = payload.get("result")
            message_id = result.get("message_id") if isinstance(result, dict) else None
            return Delivery(
                "accepted", provider_message_id=str(message_id) if type(message_id) is int else None
            )
        return Delivery("unknown", "invalid_provider_response")
