from collections.abc import Callable
from http import HTTPMethod
from typing import Any

import httpx2
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential


class ResponseValidatorException(ValueError):
    pass


@retry(
    retry=retry_if_exception_type((httpx2.HTTPStatusError, httpx2.TimeoutException, ResponseValidatorException)),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=12),
    reraise=True,
)
def make_request(
    method: HTTPMethod,
    url: str,
    timeout: int = 30,
    response_validator: Callable[[httpx2.Response], Any] | None = None,
    **kwargs,
) -> httpx2.Response:
    """
    Make an HTTP request with retry logic.
    """
    with httpx2.Client(timeout=timeout) as client:
        response = client.request(method, url, **kwargs)
        response.raise_for_status()

        if response_validator:
            response_validator(response)

    return response
