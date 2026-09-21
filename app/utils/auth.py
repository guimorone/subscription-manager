import secrets
import uuid
from datetime import datetime

import jwt
import structlog
from asgiref.sync import sync_to_async
from dateutil.relativedelta import relativedelta
from django.utils import timezone
from jwt import DecodeError

from utils.config import config
from utils.exceptions import JWTTokenExpired, JWTTokenIsNotValid

logger = structlog.get_logger(__name__)


def generate_api_key(length: int = 32) -> str:
    return secrets.token_urlsafe(length)


def _jwt_setting[T](key: str, fallback: T) -> T:
    from constance import config as constance_config

    return getattr(constance_config, key, None) or fallback


def jwt_secret_key() -> str:
    return _jwt_setting("JWT_SECRET_KEY", config.jwt.secret_key)


def jwt_algorithm() -> str:
    return _jwt_setting("JWT_ALGORITHM", config.jwt.algorithm)


def jwt_access_token_expire_minutes() -> int:
    return _jwt_setting("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", config.jwt.access_token_expire_minutes)


def jwt_refresh_token_expire_minutes() -> int:
    return _jwt_setting("JWT_REFRESH_TOKEN_EXPIRE_MINUTES", config.jwt.refresh_token_expire_minutes)


def encode_token(payload: dict[str, str | int]) -> str:
    return jwt.encode(payload=payload, key=jwt_secret_key(), algorithm=jwt_algorithm())


def decode_token(token: str, verify_exp: bool = True) -> dict[str, str | int]:
    try:
        return jwt.decode(
            jwt=token, key=jwt_secret_key(), algorithms=[jwt_algorithm()], options={"verify_exp": verify_exp}
        )
    except jwt.ExpiredSignatureError as e:
        logger.info("JWT Expired", error=str(e))
        raise JWTTokenExpired() from e
    except (jwt.PyJWTError, DecodeError) as e:
        logger.info("PyJWT/Decode Error", error=str(e))
        raise JWTTokenIsNotValid() from e


def generate_access_token(session_uuid: uuid.UUID, subscription_expiration_date: datetime | None) -> str:
    now = timezone.now()
    exp = now + relativedelta(minutes=jwt_access_token_expire_minutes())
    subscription_expiration_ts = int(subscription_expiration_date.timestamp()) if subscription_expiration_date else 0

    return encode_token(
        {
            "jti": secrets.token_hex(16),
            "sid": str(session_uuid),
            "iat": int(now.timestamp()),
            "exp": int(exp.timestamp()),
            "k": "a",
            "sst": 1 if subscription_expiration_date else 0,
            "sexp": subscription_expiration_ts,
        }
    )


def generate_refresh_token(session_uuid: uuid.UUID) -> str:
    now = timezone.now()
    exp = now + relativedelta(minutes=jwt_refresh_token_expire_minutes())

    return encode_token(
        {
            "jti": secrets.token_hex(16),
            "sid": str(session_uuid),
            "iat": int(now.timestamp()),
            "exp": int(exp.timestamp()),
            "k": "r",
        }
    )


async def agenerate_access_token(session_uuid: uuid.UUID, subscription_expiration_date: datetime | None) -> str:
    """Async-safe twin: the JWT settings come from Constance, whose reads must leave the event loop."""
    return await sync_to_async(generate_access_token)(session_uuid, subscription_expiration_date)


async def agenerate_refresh_token(session_uuid: uuid.UUID) -> str:
    """Async-safe twin: the JWT settings come from Constance, whose reads must leave the event loop."""
    return await sync_to_async(generate_refresh_token)(session_uuid)


async def adecode_token(token: str, verify_exp: bool = True) -> dict[str, str | int]:
    """Async-safe twin: the JWT settings come from Constance, whose reads must leave the event loop."""
    return await sync_to_async(decode_token)(token, verify_exp)
