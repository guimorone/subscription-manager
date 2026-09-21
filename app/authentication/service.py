import uuid
from datetime import datetime

from asgiref.sync import sync_to_async
from constance import config

from authentication.models import DeviceCodeSession, JWTSession
from authentication.schemas import TokenPair
from partners.models import Partner
from subscriptions.service import SubscriptionService
from users.models import User
from users.service import UserService
from utils.auth import adecode_token, agenerate_access_token, agenerate_refresh_token
from utils.exceptions import (
    ActiveSessionsLimitReached,
    InvalidCredentials,
    JWTTokenIsNotValid,
    UserNotActiveException,
)


def _parse_uuid(s: str | int) -> uuid.UUID:
    try:
        return uuid.UUID(str(s))
    except (ValueError, TypeError) as e:
        raise ValueError(f"Invalid UUID: {s!r}") from e


async def _get_subscription_expiration_date(user: User) -> datetime | None:
    if active_subscriptions := await SubscriptionService.get_active_subscriptions_for_user(user):
        return await active_subscriptions[0].aexpires_at()

    return None


class AuthenticationService:
    @staticmethod
    async def get_jwt_session_by_uuid(uuid: str | uuid.UUID) -> JWTSession | None:
        try:
            return await JWTSession.objects.select_related("user").aget(uuid=uuid)
        except JWTSession.DoesNotExist:
            return None

    @staticmethod
    async def get_user_jwt_sessions(user: User) -> list[JWTSession]:
        return [session async for session in JWTSession.objects.filter(user=user)]

    @staticmethod
    async def get_user_by_token(token: str) -> User | None:
        try:
            payload = await adecode_token(token)
        except JWTTokenIsNotValid:
            return None

        session_uuid_str = payload.get("sid")
        if not session_uuid_str:
            return None

        try:
            session_uuid = _parse_uuid(session_uuid_str)
        except ValueError:
            return None

        jwt_session = await AuthenticationService.get_jwt_session_by_uuid(session_uuid)
        if not jwt_session:
            return None

        return jwt_session.user

    @staticmethod
    async def authenticate_with_password(email: str, password: str) -> User:
        """Verify an email and password, failing identically whether the email or the password is wrong."""
        user = await UserService.get_user_by_email(email)
        if user is None or not await sync_to_async(user.check_password)(password):
            raise InvalidCredentials()

        if not user.is_active:
            raise UserNotActiveException()

        return user

    @staticmethod
    async def refresh(refresh_token: str) -> TokenPair:
        """Resolve the session owner from a refresh token, then rotate the pair."""
        payload = await adecode_token(refresh_token)
        if payload.get("k") != "r":
            raise JWTTokenIsNotValid("Token is not a refresh token")

        session_uuid_str = payload.get("sid")
        if not session_uuid_str:
            raise JWTTokenIsNotValid("Token missing session ID")

        try:
            session_uuid = _parse_uuid(session_uuid_str)
        except ValueError:
            raise JWTTokenIsNotValid("Invalid session UUID in token")

        jwt_session = await AuthenticationService.get_jwt_session_by_uuid(session_uuid)
        if not jwt_session:
            raise JWTTokenIsNotValid("Session not found")

        return await AuthenticationService.refresh_tokens_for_user(jwt_session.user, refresh_token)

    @staticmethod
    async def get_device_code_session(code: str) -> DeviceCodeSession | None:
        try:
            code_uuid = _parse_uuid(code)
        except ValueError:
            return None

        try:
            return await DeviceCodeSession.objects.select_related("jwt_session__user").aget(code=code_uuid)
        except DeviceCodeSession.DoesNotExist:
            return None

    @staticmethod
    async def get_or_create_device_code(code: str, partner: Partner | None) -> DeviceCodeSession:
        try:
            code_uuid = _parse_uuid(code)
        except ValueError as e:
            raise ValueError(f"Invalid UUID format for code: {code}") from e

        device_code, _ = await DeviceCodeSession.objects.aget_or_create(
            code=code_uuid, defaults={"partner": partner, "jwt_session": None}
        )

        return device_code

    @staticmethod
    async def check_session_limits(user: User) -> None:
        limit = await sync_to_async(lambda: config.MAX_ACTIVE_SESSIONS_PER_USER)()
        if limit is None:
            return

        active_sessions_count = await JWTSession.objects.filter(user=user).acount()

        if active_sessions_count >= limit:
            raise ActiveSessionsLimitReached()

    @staticmethod
    async def create_tokens_for_device_code(code: str, user: User, partner: Partner | None = None) -> TokenPair:
        try:
            code_uuid = _parse_uuid(code)
        except ValueError as e:
            raise ValueError(f"Invalid UUID format for code: {code}") from e

        try:
            device_code = await DeviceCodeSession.objects.select_related("jwt_session__user").aget(code=code_uuid)
        except DeviceCodeSession.DoesNotExist:
            raise ValueError(f"Device code not found for code: {code}")

        if device_code.jwt_session is None:
            await AuthenticationService.check_session_limits(user)

            jwt_session = await JWTSession.objects.acreate(user=user)
            device_code.jwt_session = jwt_session
            if partner is not None:
                device_code.partner = partner

            await device_code.asave()
            subscription_expiration = await _get_subscription_expiration_date(user)
        else:
            jwt_session = device_code.jwt_session
            subscription_expiration = await _get_subscription_expiration_date(jwt_session.user)

        access_token = await agenerate_access_token(jwt_session.uuid, subscription_expiration)
        refresh_token = await agenerate_refresh_token(jwt_session.uuid)
        await UserService.update_last_login(jwt_session.user)

        return TokenPair(access_token=access_token, refresh_token=refresh_token)

    @staticmethod
    async def create_tokens_for_user(user: User) -> TokenPair:
        if not user.is_active:
            raise UserNotActiveException()

        await AuthenticationService.check_session_limits(user)

        jwt_session = await JWTSession.objects.acreate(user=user)
        subscription_expiration = await _get_subscription_expiration_date(user)

        access_token = await agenerate_access_token(jwt_session.uuid, subscription_expiration)
        refresh_token = await agenerate_refresh_token(jwt_session.uuid)
        await UserService.update_last_login(user)

        return TokenPair(access_token=access_token, refresh_token=refresh_token)

    @staticmethod
    async def refresh_tokens_for_user(user: User, refresh_token: str) -> TokenPair:
        if not user.is_active:
            raise UserNotActiveException()

        payload = await adecode_token(refresh_token)

        if payload.get("k") != "r":
            raise JWTTokenIsNotValid("Token is not a refresh token")

        session_uuid_str = payload.get("sid")
        if not session_uuid_str:
            raise JWTTokenIsNotValid("Token missing session ID")

        try:
            session_uuid = _parse_uuid(session_uuid_str)
        except ValueError:
            raise JWTTokenIsNotValid("Invalid session UUID in token")

        jwt_session = await AuthenticationService.get_jwt_session_by_uuid(session_uuid)
        if not jwt_session:
            raise JWTTokenIsNotValid("Session not found")

        if jwt_session.user_id != user.id:
            raise JWTTokenIsNotValid("Token does not belong to user")

        subscription_expiration = await _get_subscription_expiration_date(user)

        access_token = await agenerate_access_token(jwt_session.uuid, subscription_expiration)
        new_refresh_token = await agenerate_refresh_token(jwt_session.uuid)

        return TokenPair(access_token=access_token, refresh_token=new_refresh_token)

    @staticmethod
    async def revoke_token(token: str) -> None:
        try:
            payload = await adecode_token(token, verify_exp=False)
        except JWTTokenIsNotValid:
            return

        session_uuid_str = payload.get("sid")
        if not session_uuid_str:
            return

        try:
            session_uuid = _parse_uuid(session_uuid_str)
        except ValueError:
            return

        await JWTSession.objects.filter(uuid=session_uuid).adelete()

    @staticmethod
    async def revoke_all_sessions_for_user(user: User) -> None:
        await JWTSession.objects.filter(user=user).adelete()
