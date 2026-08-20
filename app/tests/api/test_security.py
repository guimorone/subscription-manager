from unittest.mock import AsyncMock, patch

import pytest
from django.http import HttpRequest

from api.security import jwt_auth


@pytest.mark.asyncio
async def test_jwt_auth_no_header_returns_none() -> None:
    request = HttpRequest()
    request.META = {}
    result = await jwt_auth(request)
    assert result is None


@pytest.mark.asyncio
async def test_jwt_auth_malformed_authorization_returns_none() -> None:
    request = HttpRequest()
    request.META = {"HTTP_AUTHORIZATION": "invalid"}
    result = await jwt_auth(request)
    assert result is None


@pytest.mark.asyncio
async def test_jwt_auth_non_bearer_returns_none() -> None:
    request = HttpRequest()
    request.META = {"HTTP_AUTHORIZATION": "Basic abc123"}
    result = await jwt_auth(request)
    assert result is None


@pytest.mark.asyncio
async def test_jwt_auth_bearer_invalid_token_returns_none() -> None:
    request = HttpRequest()
    request.META = {"HTTP_AUTHORIZATION": "Bearer bad-token"}
    with patch("api.security.AuthenticationService.get_user_by_token", new_callable=AsyncMock, return_value=None):
        result = await jwt_auth(request)
    assert result is None


@pytest.mark.asyncio
async def test_jwt_auth_bearer_valid_token_returns_user() -> None:
    request = HttpRequest()
    request.META = {"HTTP_AUTHORIZATION": "Bearer valid-token"}
    user = object()
    with patch("api.security.AuthenticationService.get_user_by_token", new_callable=AsyncMock, return_value=user):
        result = await jwt_auth(request)
    assert result is user
