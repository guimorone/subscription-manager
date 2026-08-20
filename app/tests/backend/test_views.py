import asyncio
import json
from http import HTTPStatus
from unittest.mock import MagicMock, patch

import pytest
from django.test import RequestFactory

from backend.views import HealthCheckView


@pytest.mark.asyncio
async def test_health_check_get_returns_json_when_format_json() -> None:
    factory = RequestFactory()
    request = factory.get("/health/", {"format": "json"})
    view = HealthCheckView()
    view.request = request

    mock_plugin = MagicMock()
    mock_plugin.__repr__ = lambda x: "Database"  # ty: ignore[invalid-assignment]
    mock_plugin.pretty_status = lambda: "ok"

    result = MagicMock()
    result.check = mock_plugin
    result.error = None
    result.time_taken = 0.1

    # Create an async mock for get_result
    f = asyncio.Future()
    f.set_result(result)
    mock_plugin.get_result.return_value = f

    with patch.object(view, "get_checks", return_value=[mock_plugin]):
        response = await view.get(request)

    assert response.status_code == HTTPStatus.OK
    assert response["Content-Type"] == "application/json"
    assert b"Database" in response.content


@pytest.mark.asyncio
async def test_health_check_get_returns_json_when_accept_json() -> None:
    factory = RequestFactory()
    request = factory.get("/health/")
    request.META["HTTP_ACCEPT"] = "application/json"
    view = HealthCheckView()
    view.request = request

    mock_plugin = MagicMock()
    mock_plugin.__repr__ = lambda x: "Database"  # ty: ignore[invalid-assignment]
    mock_plugin.pretty_status = lambda: "ok"

    result = MagicMock()
    result.check = mock_plugin
    result.error = None
    result.time_taken = 0.1

    f = asyncio.Future()
    f.set_result(result)
    mock_plugin.get_result.return_value = f

    with patch.object(view, "get_checks", return_value=[mock_plugin]):
        response = await view.get(request)

    assert response.status_code == HTTPStatus.OK
    assert "application/json" in response["Content-Type"]


@pytest.mark.asyncio
async def test_health_check_get_returns_html_by_default() -> None:
    factory = RequestFactory()
    request = factory.get("/health/")
    view = HealthCheckView()
    view.request = request

    mock_plugin = MagicMock()
    mock_plugin.__repr__ = lambda x: "Database"  # ty: ignore[invalid-assignment]
    mock_plugin.pretty_status = lambda: "ok"

    result = MagicMock()
    result.check = mock_plugin
    result.error = None
    result.time_taken = 0.1

    f = asyncio.Future()
    f.set_result(result)
    mock_plugin.get_result.return_value = f

    with patch.object(view, "get_checks", return_value=[mock_plugin]):
        response = await view.get(request)

    assert response.status_code == HTTPStatus.OK
    assert "text/html" in response.get("Content-Type", "")


@pytest.mark.asyncio
async def test_health_check_get_returns_503_when_check_fails() -> None:
    factory = RequestFactory()
    request = factory.get("/health/", {"format": "json"})
    view = HealthCheckView()
    view.request = request

    mock_plugin = MagicMock()
    mock_plugin.__repr__ = lambda x: "Database"  # ty: ignore[invalid-assignment]
    mock_plugin.pretty_status = lambda: "ok"

    result = MagicMock()
    result.check = mock_plugin
    result.error = Exception("Fail")
    result.time_taken = 0.1

    f = asyncio.Future()
    f.set_result(result)
    mock_plugin.get_result.return_value = f

    with patch.object(view, "get_checks", return_value=[mock_plugin]):
        response = await view.get(request)

    assert response.status_code == HTTPStatus.SERVICE_UNAVAILABLE


def test_render_json_response() -> None:
    view = HealthCheckView()
    mock_plugin = MagicMock()
    mock_plugin.pretty_status.return_value = "ok"
    plugins = {"Database": mock_plugin}
    response = view._render_json_response(plugins, HTTPStatus.OK)

    assert response.status_code == HTTPStatus.OK
    assert json.loads(response.content) == {"Database": "ok"}


def test_render_html_response() -> None:
    factory = RequestFactory()
    request = factory.get("/health/")
    view = HealthCheckView()
    view.request = request
    mock_plugin = MagicMock()
    mock_plugin.pretty_status.return_value = "ok"
    mock_plugin.status = None
    mock_plugin.time_taken = None
    plugins = {"Database": mock_plugin}
    response = view._render_html_response(plugins, HTTPStatus.OK)

    assert response.status_code == HTTPStatus.OK
    assert b"Health" in response.content and b"ok" in response.content


def test_render_html_response_plugin_without_title_uses_key_prefix() -> None:
    view = HealthCheckView()
    request = RequestFactory().get("/health/")
    view.request = request
    plugin = type("Plugin", (), {"pretty_status": "degraded", "status": None, "time_taken": 2.5})()
    plugins = {"CustomCheck(extra)": plugin}
    response = view._render_html_response(plugins, HTTPStatus.OK)

    assert response.status_code == HTTPStatus.OK
    assert b"CustomCheck" in response.content
    assert b"2.50 s" in response.content


def test_render_html_response_format_timing_milliseconds() -> None:
    view = HealthCheckView()
    view.request = RequestFactory().get("/health/")
    mock_plugin = MagicMock()
    mock_plugin.pretty_status.return_value = "ok"
    mock_plugin.status = None
    mock_plugin.time_taken = 0.25
    plugins = {"Database": mock_plugin}
    response = view._render_html_response(plugins, HTTPStatus.OK)

    assert response.status_code == HTTPStatus.OK
    assert b"250.00 ms" in response.content
