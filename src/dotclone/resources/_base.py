from __future__ import annotations

import datetime as _dt
from typing import TYPE_CHECKING, Any, AsyncIterator, Callable, Dict, Iterator, Union
from urllib.parse import quote

if TYPE_CHECKING:
    from .._client import _BaseClient


class Resource:
    def __init__(self, client: "_BaseClient") -> None:
        self._c = client

    def _req(self, method: str, path: str, **kw: Any) -> Any:
        return self._c._call(method, path, **kw)  # a value, or a coroutine on the async client


def seg(value: Any) -> str:
    """One path segment, URL-escaped (ids never break the URL)."""
    if value is None or str(value) == "":
        raise ValueError("An id is required.")
    return quote(str(value), safe="")


def iso(value: Union[str, _dt.datetime, _dt.date, None]) -> Any:
    if isinstance(value, _dt.datetime):
        if value.tzinfo is None:
            raise ValueError("Use a timezone-aware datetime (for example datetime.now(timezone.utc)).")
        return value.isoformat()
    if isinstance(value, _dt.date):
        return value.isoformat()
    return value


def merge(base: Dict[str, Any], extra: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(base)
    out.update(extra)
    return {k: v for k, v in out.items() if v is not None}


def paged(client: Any, fetch: Callable[[int], Any], items_key: str, page_size: int) -> Union[Iterator[Any], AsyncIterator[Any]]:
    """Walk every page. ``fetch(page_number)`` returns one page."""
    if client._is_async:
        async def agen():
            page = 1
            while True:
                data = await fetch(page)
                items = data.get(items_key) or []
                for item in items:
                    yield item
                total_pages = data.get("total_pages")
                if not items or (total_pages is not None and page >= total_pages) or (total_pages is None and len(items) < page_size):
                    return
                page += 1
        return agen()

    def gen():
        page = 1
        while True:
            data = fetch(page)
            items = data.get(items_key) or []
            yield from items
            total_pages = data.get("total_pages")
            if not items or (total_pages is not None and page >= total_pages) or (total_pages is None and len(items) < page_size):
                return
            page += 1
    return gen()
