import re
from typing import Annotated, Literal, Self

from pydantic import AfterValidator, AnyHttpUrl, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

ORIGIN_PATTERN = re.compile(r"https?://(?:[a-zA-Z0-9.-]+|\[[a-fA-F0-9:]+\])(?::[0-9]+)?")


def normalize_origin(value: str) -> str:
    if not ORIGIN_PATTERN.fullmatch(value):
        raise ValueError("Use an explicit HTTP or HTTPS origin without a path.")
    return str(AnyHttpUrl(value)).removesuffix("/")


Origin = Annotated[str, AfterValidator(normalize_origin)]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="BEYONDCODE_",
        env_file=".env",
        env_file_encoding="utf-8",
        frozen=True,
        hide_input_in_errors=True,
        extra="ignore",
    )

    environment: Literal["development", "testing", "production"] = "development"
    allowed_origins: tuple[Origin, ...] = ()
    database_url: SecretStr | None = None
    groq_api_key: SecretStr | None = None
    groq_model: str | None = None
    supabase_url: Origin | None = None
    worker_database_url: SecretStr | None = None
    telegram_bot_token: SecretStr | None = None
    telegram_bot_username: str | None = None
    telegram_webhook_secret: SecretStr | None = None
    telegram_app_url: Origin | None = None

    @model_validator(mode="after")
    def require_https_in_production(self) -> Self:
        if self.environment == "production" and any(
            not origin.startswith("https://") for origin in self.allowed_origins
        ):
            raise ValueError("Production CORS origins must use HTTPS.")
        if self.supabase_url and not self.supabase_url.startswith("https://"):
            raise ValueError("Supabase Auth must use HTTPS.")
        if self.telegram_app_url and not self.telegram_app_url.startswith("https://"):
            raise ValueError("Telegram app origin must use HTTPS.")
        if self.telegram_bot_username and not re.fullmatch(
            r"[A-Za-z0-9_]{5,32}", self.telegram_bot_username
        ):
            raise ValueError("Invalid Telegram bot username.")
        if self.telegram_bot_token and not re.fullmatch(
            r"[0-9]{1,16}:[A-Za-z0-9_-]{20,80}",
            self.telegram_bot_token.get_secret_value(),
        ):
            raise ValueError("Invalid Telegram bot token.")
        if self.telegram_webhook_secret and not re.fullmatch(
            r"[A-Za-z0-9_-]{24,256}",
            self.telegram_webhook_secret.get_secret_value(),
        ):
            raise ValueError("Invalid Telegram webhook secret.")
        for connection in (self.database_url, self.worker_database_url):
            if connection is None:
                continue
            try:
                url = make_url(connection.get_secret_value())
            except ArgumentError:
                raise ValueError("Use a valid PostgreSQL connection URL.") from None
            if url.drivername != "postgresql+psycopg":
                raise ValueError("Use the postgresql+psycopg database driver.")
            if self.environment == "production" and (
                url.query.get("sslmode") != "verify-full" or not url.query.get("sslrootcert")
            ):
                raise ValueError("Production PostgreSQL requires verify-full TLS and a root CA.")
        return self
