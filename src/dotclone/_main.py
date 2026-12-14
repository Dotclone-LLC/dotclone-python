from __future__ import annotations

from typing import Any, Mapping, Optional

import httpx

from ._client import DEFAULT_MAX_RETRIES, DEFAULT_TIMEOUT, AsyncAPIClient, SyncAPIClient, Timeout
from .resources import TTS, Agents, Calls, Chats, PhoneNumbers, PhoneProviders, Voices


class Dotclone(SyncAPIClient):
    """Client for the Dotclone API.

    >>> from dotclone import Dotclone
    >>> client = Dotclone()            # reads DOTCLONE_API_KEY
    >>> client.calls.create(workflow_id="...", to_number="+14155551234")

    Args:
        api_key: secret key (``sk_live_...``). Defaults to ``DOTCLONE_API_KEY``.
        base_url: defaults to ``DOTCLONE_BASE_URL`` or ``https://api.dotclone.com``.
        timeout: seconds per request (default 60).
        max_retries: retries for busy / failed requests (default 2).
        http_client: your own ``httpx.Client`` (proxies, custom TLS, ...).
    """

    agents: Agents
    calls: Calls
    chats: Chats
    phone_numbers: PhoneNumbers
    phone_providers: PhoneProviders
    tts: TTS
    voices: Voices

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: Optional[str] = None,
        timeout: Timeout = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        default_headers: Optional[Mapping[str, str]] = None,
        http_client: Optional[httpx.Client] = None,
    ) -> None:
        super().__init__(api_key=api_key, base_url=base_url, timeout=timeout, max_retries=max_retries,
                         default_headers=default_headers, http_client=http_client)
        _attach(self)


class AsyncDotclone(AsyncAPIClient):
    """Async client: the same methods as :class:`Dotclone`, each awaited.

    >>> async with AsyncDotclone() as client:
    ...     call = await client.calls.create(workflow_id="...", to_number="+14155551234")
    ...     async for c in client.calls.list_all(status="completed"):
    ...         print(c["id"])
    """

    agents: Agents
    calls: Calls
    chats: Chats
    phone_numbers: PhoneNumbers
    phone_providers: PhoneProviders
    tts: TTS
    voices: Voices

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: Optional[str] = None,
        timeout: Timeout = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        default_headers: Optional[Mapping[str, str]] = None,
        http_client: Optional[httpx.AsyncClient] = None,
    ) -> None:
        super().__init__(api_key=api_key, base_url=base_url, timeout=timeout, max_retries=max_retries,
                         default_headers=default_headers, http_client=http_client)
        _attach(self)


def _attach(c: Any) -> None:
    c.agents = Agents(c)
    c.calls = Calls(c)
    c.chats = Chats(c)
    c.phone_numbers = PhoneNumbers(c)
    c.phone_providers = PhoneProviders(c)
    c.tts = TTS(c)
    c.voices = Voices(c)
