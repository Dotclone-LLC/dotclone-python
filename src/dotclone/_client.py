from __future__ import annotations

import asyncio
import os
import random
import time
from typing import Any, Dict, Mapping, Optional, Union

import httpx

from ._errors import APIConnectionError, APITimeoutError, _make_status_error, _retry_after
from ._models import _wrap
from ._version import __version__

DEFAULT_BASE_URL = "https://api.dotclone.com"
DEFAULT_TIMEOUT = 60.0
DEFAULT_MAX_RETRIES = 2

_RETRY_STATUS = {408, 429, 500, 502, 503, 504}
# Requests that are safe to send twice. A POST (create a call, start a chat,
# generate speech) is only retried when the server says "too many requests",
# because a repeat could place a second call or charge twice.
_IDEMPOTENT = {"GET", "HEAD", "PUT", "DELETE", "OPTIONS"}

Timeout = Union[float, httpx.Timeout, None]


def _clean(data: Optional[Mapping[str, Any]]) -> Optional[Dict[str, Any]]:
    """Drop unset (None) values so the API applies its own defaults."""
    if data is None:
        return None
    return {k: v for k, v in data.items() if v is not None}


def _parse(response: httpx.Response) -> Any:
    if not response.content:
        return None
    ctype = response.headers.get("content-type", "")
    if "json" in ctype:
        try:
            return response.json()
        except ValueError:
            return response.text
    if ctype.startswith("text/"):
        return response.text
    return response.content


class _BaseClient:
    _is_async = False

    def __init__(
        self,
        *,
        api_key: Optional[str],
        base_url: Optional[str],
        timeout: Timeout,
        max_retries: int,
        default_headers: Optional[Mapping[str, str]],
    ) -> None:
        api_key = api_key or os.environ.get("DOTCLONE_API_KEY")
        if not api_key:
            raise ValueError(
                "No API key. Pass api_key=... or set the DOTCLONE_API_KEY environment variable. "
                "Create a key in the Dotclone app under API Keys."
            )
        if api_key.startswith("pk_"):
            raise ValueError(
                "This is a public key (pk_...). Server SDK calls need the secret key (sk_live_...)."
            )
        self.api_key = api_key
        self.base_url = (base_url or os.environ.get("DOTCLONE_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self.timeout = timeout
        self.max_retries = max(0, int(max_retries))
        self._headers = {
            "Authorization": f"Bearer {api_key}",
            "Accept": "application/json",
            "User-Agent": f"dotclone-python/{__version__}",
            **dict(default_headers or {}),
        }

    def __repr__(self) -> str:
        return f"{type(self).__name__}(base_url={self.base_url!r})"

    # -- shared helpers -------------------------------------------------
    def _build(self, method: str, path: str, *, params=None, json=None, data=None, files=None) -> Dict[str, Any]:
        kwargs: Dict[str, Any] = {"method": method, "url": self.base_url + path, "headers": self._headers}
        if params:
            kwargs["params"] = {k: _q(v) for k, v in params.items() if v is not None}
        if files is not None:
            kwargs["files"] = files
            if data:
                kwargs["data"] = {k: _q(v) for k, v in data.items() if v is not None}
        elif json is not None:
            kwargs["json"] = json
        return kwargs

    def _should_retry(self, method: str, attempt: int, response: Optional[httpx.Response], error: Optional[Exception]) -> bool:
        if attempt >= self.max_retries:
            return False
        if error is not None:
            # A connect error means the request was never sent: always safe.
            return isinstance(error, httpx.ConnectError) or method in _IDEMPOTENT
        assert response is not None
        if response.status_code == 429:
            return True
        return method in _IDEMPOTENT and response.status_code in _RETRY_STATUS

    @staticmethod
    def _delay(attempt: int, response: Optional[httpx.Response]) -> float:
        if response is not None:
            wait = _retry_after(response)
            if wait is not None and wait <= 60:
                return wait
        return min(8.0, 0.5 * (2 ** attempt)) * (0.75 + random.random() / 2)

    @staticmethod
    def _result(response: httpx.Response) -> Any:
        body = _parse(response)
        if response.status_code >= 400:
            raise _make_status_error(response, body)
        return _wrap(body)


def _q(value: Any) -> Any:
    if isinstance(value, bool):
        return "true" if value else "false"
    return value


class SyncAPIClient(_BaseClient):
    def __init__(self, *, http_client: Optional[httpx.Client] = None, **kw: Any) -> None:
        super().__init__(**kw)
        self._own_http = http_client is None
        self._http = http_client or httpx.Client(timeout=self.timeout, follow_redirects=False)

    def _call(self, method: str, path: str, **kw: Any) -> Any:
        req = self._build(method, path, **kw)
        attempt = 0
        while True:
            response = error = None
            try:
                response = self._http.request(**req)
            except httpx.TimeoutException as e:
                error = e
            except httpx.TransportError as e:
                error = e
            if not self._should_retry(method, attempt, response, error):
                if error is not None:
                    if isinstance(error, httpx.TimeoutException):
                        raise APITimeoutError(request=getattr(error, "request", None)) from error
                    raise APIConnectionError(str(error) or "Could not connect to the Dotclone API.") from error
                return self._result(response)
            time.sleep(self._delay(attempt, response))
            attempt += 1

    def _download(self, url: str) -> bytes:
        # No Authorization header: audio files are public URLs, and the key
        # must never be sent to another host.
        r = self._http.get(url, headers={"User-Agent": self._headers["User-Agent"]}, follow_redirects=True)
        if r.status_code >= 400:
            raise _make_status_error(r, _parse(r))
        return r.content

    def close(self) -> None:
        if self._own_http:
            self._http.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()


class AsyncAPIClient(_BaseClient):
    _is_async = True

    def __init__(self, *, http_client: Optional[httpx.AsyncClient] = None, **kw: Any) -> None:
        super().__init__(**kw)
        self._own_http = http_client is None
        self._http = http_client or httpx.AsyncClient(timeout=self.timeout, follow_redirects=False)

    async def _call(self, method: str, path: str, **kw: Any) -> Any:
        req = self._build(method, path, **kw)
        attempt = 0
        while True:
            response = error = None
            try:
                response = await self._http.request(**req)
            except httpx.TimeoutException as e:
                error = e
            except httpx.TransportError as e:
                error = e
            if not self._should_retry(method, attempt, response, error):
                if error is not None:
                    if isinstance(error, httpx.TimeoutException):
                        raise APITimeoutError(request=getattr(error, "request", None)) from error
                    raise APIConnectionError(str(error) or "Could not connect to the Dotclone API.") from error
                return self._result(response)
            await asyncio.sleep(self._delay(attempt, response))
            attempt += 1

    async def _download(self, url: str) -> bytes:
        r = await self._http.get(url, headers={"User-Agent": self._headers["User-Agent"]}, follow_redirects=True)
        if r.status_code >= 400:
            raise _make_status_error(r, _parse(r))
        return r.content

    async def close(self) -> None:
        if self._own_http:
            await self._http.aclose()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc: Any) -> None:
        await self.close()
