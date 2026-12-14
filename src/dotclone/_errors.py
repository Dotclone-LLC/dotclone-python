from __future__ import annotations

from typing import Any, Optional

import httpx

__all__ = [
    "DotcloneError",
    "APIConnectionError",
    "APITimeoutError",
    "APIStatusError",
    "BadRequestError",
    "AuthenticationError",
    "InsufficientCreditsError",
    "PermissionDeniedError",
    "NotFoundError",
    "ConflictError",
    "RateLimitError",
    "InternalServerError",
]


class DotcloneError(Exception):
    """Base class for every error raised by this library."""


class APIConnectionError(DotcloneError):
    """The request never got a response (network down, DNS, TLS, ...)."""

    def __init__(self, message: str = "Could not connect to the Dotclone API.", *, request: Optional[httpx.Request] = None):
        super().__init__(message)
        self.request = request


class APITimeoutError(APIConnectionError):
    """The request timed out."""

    def __init__(self, *, request: Optional[httpx.Request] = None):
        super().__init__("The request to the Dotclone API timed out.", request=request)


class APIStatusError(DotcloneError):
    """The API answered with a 4xx or 5xx status.

    ``status_code`` is the HTTP status, ``body`` the parsed JSON (or text) and
    ``message`` the API's own error text when it sent one.
    """

    def __init__(self, message: str, *, response: httpx.Response, body: Any):
        super().__init__(message)
        self.message = message
        self.response = response
        self.status_code = response.status_code
        self.body = body
        self.request_id = response.headers.get("x-request-id")

    def __repr__(self) -> str:
        return f"{type(self).__name__}(status_code={self.status_code}, message={self.message!r})"


class BadRequestError(APIStatusError):
    """400 / 422: a parameter is missing or invalid. ``body`` may hold per-field errors."""


class AuthenticationError(APIStatusError):
    """401: the API key is missing, wrong or revoked."""


class InsufficientCreditsError(APIStatusError):
    """402: the account does not have enough credit for this request."""


class PermissionDeniedError(APIStatusError):
    """403: the key is valid but may not do this."""


class NotFoundError(APIStatusError):
    """404: the agent, call, chat, number or voice does not exist (or is not yours)."""


class ConflictError(APIStatusError):
    """409: the item changed meanwhile, or is in a state that does not allow this."""


class RateLimitError(APIStatusError):
    """429: too many requests. ``retry_after`` is the wait in seconds, when known."""

    @property
    def retry_after(self) -> Optional[float]:
        return _retry_after(self.response)


class InternalServerError(APIStatusError):
    """5xx: something failed on Dotclone's side."""


_BY_STATUS = {
    400: BadRequestError,
    401: AuthenticationError,
    402: InsufficientCreditsError,
    403: PermissionDeniedError,
    404: NotFoundError,
    409: ConflictError,
    422: BadRequestError,
    429: RateLimitError,
}


def _message_from(body: Any, status: int) -> str:
    if isinstance(body, dict):
        for key in ("error", "detail", "message"):
            value = body.get(key)
            if isinstance(value, str) and value:
                return value
            if isinstance(value, dict) and isinstance(value.get("message"), str):
                return value["message"]
        # serializer errors: {"field": ["msg", ...]}
        parts = []
        for key, value in body.items():
            if isinstance(value, list) and value and all(isinstance(v, str) for v in value):
                parts.append(f"{key}: {' '.join(value)}")
        if parts:
            return "; ".join(parts)
    if isinstance(body, str) and body.strip() and len(body) < 300 and not body.lstrip().startswith("<"):
        return body.strip()
    return f"Dotclone API returned HTTP {status}."


def _make_status_error(response: httpx.Response, body: Any) -> APIStatusError:
    status = response.status_code
    message = _message_from(body, status)
    cls = _BY_STATUS.get(status) or (InternalServerError if status >= 500 else APIStatusError)
    # The API currently answers a wrong / revoked key with 403 instead of 401.
    if status == 403 and _is_key_problem(message):
        cls = AuthenticationError
    return cls(message, response=response, body=body)


def _is_key_problem(message: str) -> bool:
    m = message.lower()
    return ("api key" in m and any(w in m for w in ("invalid", "revoked", "disabled", "expired"))) or (
        "authentication credentials were not provided" in m
    ) or "account is disabled" in m


def _retry_after(response: httpx.Response) -> Optional[float]:
    value = response.headers.get("retry-after")
    if not value:
        return None
    try:
        return max(0.0, float(value))
    except ValueError:
        return None
