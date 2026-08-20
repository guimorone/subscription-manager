import tomllib
from enum import StrEnum
from pathlib import Path
from typing import Any
from urllib.parse import quote

from pydantic import BaseModel, Field, HttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


def get_app_version() -> str:
    with open(BASE_DIR / "pyproject.toml", "rb") as f:
        pyproject_data = tomllib.load(f)
        return pyproject_data["project"]["version"]


class Environment(StrEnum):
    LOCAL = "local"
    STAGING = "staging"
    PRODUCTION = "production"

    @property
    def is_local(self) -> bool:
        return self == Environment.LOCAL

    @property
    def is_staging(self) -> bool:
        return self == Environment.STAGING

    @property
    def is_production(self) -> bool:
        return self == Environment.PRODUCTION


# TODO: Move to constance when we implement the API
class APIDocsConfig(BaseModel):
    title: str = Field("Subscription Manager API")
    description: str = Field("API to manage users and subscription for each partner.")


class APIConfig(BaseModel):
    docs: APIDocsConfig = Field(default_factory=APIDocsConfig)


class DatabaseConfig(BaseModel):
    host: str = Field("127.0.0.1")
    name: str
    port: int = Field(5432)
    user: str
    password: str


class CacheConfig(BaseModel):
    host: str = Field("127.0.0.1")
    port: int = Field(6379)
    password: str = Field("")
    db: int = Field(0)
    celery_db: int = Field(1)

    def url(self, db: int) -> str:
        credentials = f":{quote(self.password)}@" if self.password else ""

        return f"redis://{credentials}{self.host}:{self.port}/{db}"

    @property
    def cache_url(self) -> str:
        return self.url(self.db)

    @property
    def celery_url(self) -> str:
        return self.url(self.celery_db)


class EmailConfig(BaseModel):
    backend: str = Field("")
    host: str = Field("127.0.0.1")
    port: int = Field(587)
    host_user: str = Field("")
    host_password: str = Field("")
    use_tls: bool = Field(True)
    use_ssl: bool = Field(False)
    timeout: int = Field(15)
    default_from: str = Field("no-reply@example.com")


class LoggingConfig(BaseModel):
    level: str = Field("INFO")

    @field_validator("level", mode="before")
    @classmethod
    def normalize_level(cls, level: Any) -> Any:
        return level.upper() if isinstance(level, str) else level


class DjangoConfig(BaseModel):
    secret_key: str
    encryption_secret_key: str
    debug: bool = Field(True)
    allowed_hosts: list[HttpUrl] = Field([HttpUrl("http://127.0.0.1:8000"), HttpUrl("http://localhost:8000")])

    @field_validator("allowed_hosts", mode="before")
    @classmethod
    def parse_allowed_hosts(cls, allowed_hosts: Any) -> Any:
        if isinstance(allowed_hosts, dict):
            sorted_items = sorted(allowed_hosts.items(), key=lambda x: int(x[0]) if x[0].isdigit() else float("inf"))
            return [value for _, value in sorted_items]

        return allowed_hosts


class JWTConfig(BaseModel):
    secret_key: str
    algorithm: str = Field("HS256")
    access_token_expire_minutes: int = Field(7 * 24 * 60)  # INFO: 7 days
    refresh_token_expire_minutes: int = Field(365 * 24 * 60)  # INFO: 1 year


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", env_nested_delimiter="__", extra="ignore")

    api: APIConfig = Field(default_factory=APIConfig)
    environment: Environment = Field(Environment.LOCAL)
    version: str = Field(default_factory=get_app_version)
    django: DjangoConfig
    database: DatabaseConfig
    cache: CacheConfig = Field(default_factory=CacheConfig)
    email: EmailConfig = Field(default_factory=EmailConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    jwt: JWTConfig


config = Config()  # type: ignore[call-arg]
