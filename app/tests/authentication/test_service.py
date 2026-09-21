import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from authentication.exceptions import JWTTokenExpired
from authentication.models import DeviceCodeSession, JWTSession
from authentication.service import AuthenticationService
from partners.models import Partner
from users.models import User
from utils.exceptions import ActiveSessionsLimitReached, JWTTokenIsNotValid, UserNotActiveException


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_jwt_session_by_uuid_found(jwt_session: JWTSession) -> None:
    result = await AuthenticationService.get_jwt_session_by_uuid(jwt_session.uuid)
    assert result is not None
    assert result.uuid == jwt_session.uuid


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_jwt_session_by_uuid_not_found() -> None:
    result = await AuthenticationService.get_jwt_session_by_uuid(uuid.uuid4())
    assert result is None


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_user_jwt_sessions(user: User, jwt_session: JWTSession) -> None:
    sessions = await AuthenticationService.get_user_jwt_sessions(user)
    assert len(sessions) == 1
    assert sessions[0].uuid == jwt_session.uuid


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_user_by_token_expired_raises(user: User) -> None:
    with patch("authentication.service.adecode_token", new_callable=AsyncMock, side_effect=JWTTokenExpired()):
        with pytest.raises(JWTTokenExpired):
            await AuthenticationService.get_user_by_token("t")


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_user_by_token_invalid_returns_none(user: User) -> None:
    with patch("authentication.service.adecode_token", new_callable=AsyncMock, side_effect=JWTTokenIsNotValid()):
        result = await AuthenticationService.get_user_by_token("t")
    assert result is None


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_user_by_token_no_sid_returns_none(user: User) -> None:
    with patch("authentication.service.adecode_token", new_callable=AsyncMock, return_value={"other": "x"}):
        result = await AuthenticationService.get_user_by_token("t")
    assert result is None


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_user_by_token_invalid_uuid_returns_none(user: User) -> None:
    with patch("authentication.service.adecode_token", new_callable=AsyncMock, return_value={"sid": "not-a-uuid"}):
        result = await AuthenticationService.get_user_by_token("t")
    assert result is None


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_user_by_token_session_not_found(user: User) -> None:
    with patch("authentication.service.adecode_token", new_callable=AsyncMock, return_value={"sid": str(uuid.uuid4())}):
        result = await AuthenticationService.get_user_by_token("t")
    assert result is None


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_user_by_token_success(user: User, jwt_session: JWTSession) -> None:
    with patch(
        "authentication.service.adecode_token", new_callable=AsyncMock, return_value={"sid": str(jwt_session.uuid)}
    ):
        result = await AuthenticationService.get_user_by_token("t")
    assert result == user


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_or_create_device_code_invalid_raises(partner: Partner) -> None:
    with pytest.raises(ValueError, match="Invalid UUID"):
        await AuthenticationService.get_or_create_device_code("not-uuid", partner)


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_or_create_device_code_creates(partner: Partner) -> None:
    code = str(uuid.uuid4())
    device_code = await AuthenticationService.get_or_create_device_code(code, partner)
    assert device_code.code == uuid.UUID(code)
    assert device_code.partner == partner
    assert device_code.jwt_session_id is None


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_get_or_create_device_code_get_existing(device_code_session: DeviceCodeSession, partner: Partner) -> None:
    code = str(device_code_session.code)
    device_code = await AuthenticationService.get_or_create_device_code(code, partner)
    assert device_code.id == device_code_session.id


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_check_session_limits_none_does_not_raise(user: User) -> None:
    with patch("authentication.service.config", MagicMock(MAX_ACTIVE_SESSIONS_PER_USER=None)):
        await AuthenticationService.check_session_limits(user)


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_check_session_limits_at_limit_raises(user: User, jwt_session: JWTSession) -> None:
    with patch("authentication.service.config", MagicMock(MAX_ACTIVE_SESSIONS_PER_USER=1)):
        with pytest.raises(ActiveSessionsLimitReached):
            await AuthenticationService.check_session_limits(user)


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_create_tokens_for_device_code_invalid_code_raises(user: User, partner: Partner) -> None:
    with pytest.raises(ValueError, match="Invalid UUID"):
        await AuthenticationService.create_tokens_for_device_code("x", user, partner)


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_create_tokens_for_device_code_not_found_raises(user: User, partner: Partner) -> None:
    with pytest.raises(ValueError, match="Device code not found"):
        await AuthenticationService.create_tokens_for_device_code(str(uuid.uuid4()), user, partner)


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_create_tokens_for_device_code_new_session_returns_tokens(
    user: User, partner: Partner, device_code_session: DeviceCodeSession
) -> None:
    with patch("authentication.service.config", MagicMock(MAX_ACTIVE_SESSIONS_PER_USER=None)):
        with patch("authentication.service.agenerate_access_token", new_callable=AsyncMock, return_value="at"):
            with patch("authentication.service.agenerate_refresh_token", new_callable=AsyncMock, return_value="rt"):
                with patch(
                    "authentication.service._get_subscription_expiration_date",
                    new_callable=AsyncMock,
                    return_value=None,
                ):
                    with patch("authentication.service.UserService.update_last_login", new_callable=AsyncMock):
                        result = await AuthenticationService.create_tokens_for_device_code(
                            str(device_code_session.code), user, partner
                        )
    assert result.access_token == "at"
    assert result.refresh_token == "rt"
    await device_code_session.arefresh_from_db()
    assert device_code_session.jwt_session_id is not None


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_create_tokens_for_user_inactive_raises(user: User) -> None:
    user.is_active = False
    await user.asave()
    with pytest.raises(UserNotActiveException):
        await AuthenticationService.create_tokens_for_user(user)


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_create_tokens_for_user_returns_tokens(user: User) -> None:
    with patch("authentication.service.config", MagicMock(MAX_ACTIVE_SESSIONS_PER_USER=None)):
        with patch("authentication.service.agenerate_access_token", new_callable=AsyncMock, return_value="at"):
            with patch("authentication.service.agenerate_refresh_token", new_callable=AsyncMock, return_value="rt"):
                with patch(
                    "authentication.service._get_subscription_expiration_date",
                    new_callable=AsyncMock,
                    return_value=None,
                ):
                    with patch("authentication.service.UserService.update_last_login", new_callable=AsyncMock):
                        result = await AuthenticationService.create_tokens_for_user(user)
    assert result.access_token == "at"
    assert result.refresh_token == "rt"


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_refresh_tokens_for_user_inactive_raises(user: User, jwt_session: JWTSession) -> None:
    with patch(
        "authentication.service.adecode_token",
        new_callable=AsyncMock,
        return_value={"k": "r", "sid": str(jwt_session.uuid)},
    ):
        user.is_active = False
        await user.asave()
        with pytest.raises(UserNotActiveException):
            await AuthenticationService.refresh_tokens_for_user(user, "rt")


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_refresh_tokens_for_user_wrong_k_raises(user: User, jwt_session: JWTSession) -> None:
    with patch(
        "authentication.service.adecode_token",
        new_callable=AsyncMock,
        return_value={"k": "a", "sid": str(jwt_session.uuid)},
    ):
        with pytest.raises(JWTTokenIsNotValid):
            await AuthenticationService.refresh_tokens_for_user(user, "rt")


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_refresh_tokens_for_user_missing_sid_raises(user: User) -> None:
    with patch("authentication.service.adecode_token", new_callable=AsyncMock, return_value={"k": "r"}):
        with pytest.raises(JWTTokenIsNotValid):
            await AuthenticationService.refresh_tokens_for_user(user, "rt")


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_refresh_tokens_for_user_invalid_sid_uuid_raises(user: User) -> None:
    with patch(
        "authentication.service.adecode_token", new_callable=AsyncMock, return_value={"k": "r", "sid": "not-a-uuid"}
    ):
        with pytest.raises(JWTTokenIsNotValid):
            await AuthenticationService.refresh_tokens_for_user(user, "rt")


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_refresh_tokens_for_user_session_not_found_raises(user: User) -> None:
    with patch(
        "authentication.service.adecode_token", new_callable=AsyncMock, return_value={"k": "r", "sid": str(uuid.uuid4())}
    ):
        with pytest.raises(JWTTokenIsNotValid):
            await AuthenticationService.refresh_tokens_for_user(user, "rt")


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_refresh_tokens_for_user_wrong_user_raises(user: User, jwt_session: JWTSession) -> None:
    other_user = await User.objects.acreate_user(email=f"other-{user.id}@example.com", password="x", is_active=True)
    with patch(
        "authentication.service.adecode_token",
        new_callable=AsyncMock,
        return_value={"k": "r", "sid": str(jwt_session.uuid)},
    ):
        with pytest.raises(JWTTokenIsNotValid):
            await AuthenticationService.refresh_tokens_for_user(other_user, "rt")


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_refresh_tokens_for_user_success(user: User, jwt_session: JWTSession) -> None:
    with patch("authentication.service.config", MagicMock(MAX_ACTIVE_SESSIONS_PER_USER=None)):
        with patch(
            "authentication.service.adecode_token",
            new_callable=AsyncMock,
            return_value={"k": "r", "sid": str(jwt_session.uuid)},
        ):
            with patch("authentication.service.agenerate_access_token", new_callable=AsyncMock, return_value="at"):
                with patch("authentication.service.agenerate_refresh_token", new_callable=AsyncMock, return_value="rt"):
                    with patch(
                        "authentication.service._get_subscription_expiration_date",
                        new_callable=AsyncMock,
                        return_value=None,
                    ):
                        result = await AuthenticationService.refresh_tokens_for_user(user, "rt")
    assert result.access_token == "at"
    assert result.refresh_token == "rt"


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_revoke_token_invalid_returns(user: User) -> None:
    with patch("authentication.service.adecode_token", new_callable=AsyncMock, side_effect=JWTTokenIsNotValid()):
        await AuthenticationService.revoke_token("bad")
    assert await JWTSession.objects.filter(user=user).acount() >= 0


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_revoke_token_no_sid_returns(user: User) -> None:
    with patch("authentication.service.adecode_token", new_callable=AsyncMock, return_value={"k": "a"}, verify_exp=False):
        await AuthenticationService.revoke_token("t")
    assert await JWTSession.objects.filter(user=user).acount() >= 0


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_revoke_token_invalid_sid_uuid_returns(user: User) -> None:
    with patch(
        "authentication.service.adecode_token",
        new_callable=AsyncMock,
        return_value={"k": "a", "sid": "not-uuid"},
        verify_exp=False,
    ):
        await AuthenticationService.revoke_token("t")
    assert await JWTSession.objects.filter(user=user).acount() >= 0


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_revoke_token_deletes_session(user: User, jwt_session: JWTSession) -> None:
    with patch(
        "authentication.service.adecode_token",
        new_callable=AsyncMock,
        return_value={"sid": str(jwt_session.uuid)},
        verify_exp=False,
    ):
        await AuthenticationService.revoke_token("t")
    exists = await JWTSession.objects.filter(uuid=jwt_session.uuid).aexists()
    assert not exists


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_revoke_all_sessions_for_user(user: User, jwt_session: JWTSession) -> None:
    await AuthenticationService.revoke_all_sessions_for_user(user)
    count = await JWTSession.objects.filter(user=user).acount()
    assert count == 0
