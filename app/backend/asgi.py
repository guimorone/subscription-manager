"""
ASGI config for backend project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/6.0/howto/deployment/asgi/
"""

import os
from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from typing import Any

import structlog
from asgiref.typing import ASGIApplication
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "backend.settings")

logger = structlog.get_logger(__name__)

django_asgi_app = get_asgi_application()


@asynccontextmanager
async def lifespan(app: Any) -> AsyncGenerator[None]:
    logger.info("ASGI application startup")
    yield
    logger.info("ASGI application shutdown")


class LifespanWrapper:
    def __init__(
        self, app: ASGIApplication, lifespan_handler: Callable[[Any], AbstractAsyncContextManager[None]]
    ) -> None:
        self.app: ASGIApplication = app
        self.lifespan_handler = lifespan_handler

    async def __call__(
        self,
        scope: dict[str, Any],
        receive: Callable[[], Awaitable[dict[str, Any]]],
        send: Callable[[dict[str, Any]], Awaitable[None]],
    ) -> None:
        if scope["type"] == "lifespan":
            async with self.lifespan_handler(None):
                while True:
                    message = await receive()
                    if message["type"] == "lifespan.startup":
                        await send({"type": "lifespan.startup.complete"})
                    elif message["type"] == "lifespan.shutdown":
                        await send({"type": "lifespan.shutdown.complete"})
                        break
        else:
            app_callable: Callable[
                [dict[str, Any], Callable[[], Awaitable[dict[str, Any]]], Callable[[dict[str, Any]], Awaitable[None]]],
                Awaitable[None],
            ] = self.app  # ty: ignore[invalid-assignment]
            await app_callable(scope, receive, send)


application = LifespanWrapper(django_asgi_app, lifespan)  # ty: ignore[invalid-argument-type]
