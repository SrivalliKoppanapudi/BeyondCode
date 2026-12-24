import re
from typing import Annotated, Literal, Self

from pydantic import AfterValidator, AnyHttpUrl, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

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
    )

    environment: Literal["development", "testing", "production"] = "development"
    allowed_origins: tuple[Origin, ...] = ()

    @model_validator(mode="after")
    def require_https_in_production(self) -> Self:
        if self.environment == "production" and any(
            not origin.startswith("https://") for origin in self.allowed_origins
        ):
            raise ValueError("Production CORS origins must use HTTPS.")
        return self
