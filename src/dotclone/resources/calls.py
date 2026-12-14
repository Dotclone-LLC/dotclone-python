from __future__ import annotations

import datetime as _dt
from typing import Any, List, Optional, Union

from ._base import Resource, iso, merge, paged, seg

When = Union[str, _dt.datetime, None]


class Campaigns(Resource):
    """Bulk call campaigns: one agent calls a list of numbers."""

    def list(self, *, status: Optional[str] = None, limit: Optional[int] = None, offset: Optional[int] = None) -> Any:
        """One page of campaigns: ``{"campaigns": [...], "total": n}``."""
        return self._req("GET", "/v1/calls/campaigns", params={"status": status, "limit": limit, "offset": offset})

    def list_all(self, *, status: Optional[str] = None, page_size: int = 50):
        """Every campaign, fetching more pages as you loop."""
        def fetch(page: int):
            r = self.list(status=status, limit=page_size, offset=(page - 1) * page_size)
            if self._c._is_async:
                async def wrap():
                    d = await r
                    return _as_paged(d, page, page_size)
                return wrap()
            return _as_paged(r, page, page_size)
        return paged(self._c, fetch, "campaigns", page_size)

    def get(self, campaign_id: str) -> Any:
        return self._req("GET", f"/v1/calls/campaigns/{seg(campaign_id)}")

    def create(
        self,
        *,
        name: str,
        workflow_id: str,
        phone_numbers: List[Any],
        max_concurrent_calls: Optional[int] = None,
        max_duration_seconds: Optional[int] = None,
        scheduled_at: When = None,
        retry_enabled: Optional[bool] = None,
        max_retries: Optional[int] = None,
        retry_interval_minutes: Optional[int] = None,
        retry_on_statuses: Optional[List[str]] = None,
        **extra: Any,
    ) -> Any:
        """Create a campaign (it does not start until you call ``start``).

        ``phone_numbers``: a list of numbers (``"+14155551234"``) or of objects
        ``{"phone": "+14155551234", "variables": {"name": "Ana"}}``.
        """
        body = merge(dict(name=name, workflow_id=workflow_id, phone_numbers=phone_numbers,
                          max_concurrent_calls=max_concurrent_calls, max_duration_seconds=max_duration_seconds,
                          scheduled_at=iso(scheduled_at), retry_enabled=retry_enabled, max_retries=max_retries,
                          retry_interval_minutes=retry_interval_minutes, retry_on_statuses=retry_on_statuses), extra)
        return self._req("POST", "/v1/calls/campaigns", json=body)

    def update(self, campaign_id: str, **fields: Any) -> Any:
        """Change a campaign that has not finished. Pass only the fields to change."""
        if "scheduled_at" in fields:
            fields["scheduled_at"] = iso(fields["scheduled_at"])
        return self._req("PATCH", f"/v1/calls/campaigns/{seg(campaign_id)}", json=merge({}, fields))

    def delete(self, campaign_id: str) -> Any:
        return self._req("DELETE", f"/v1/calls/campaigns/{seg(campaign_id)}")

    def start(self, campaign_id: str) -> Any:
        """Start (or resume) the campaign. This places real calls and uses credit."""
        return self._req("POST", f"/v1/calls/campaigns/{seg(campaign_id)}/start")

    def pause(self, campaign_id: str) -> Any:
        return self._req("POST", f"/v1/calls/campaigns/{seg(campaign_id)}/pause")

    def cancel(self, campaign_id: str, *, reason: Optional[str] = None) -> Any:
        return self._req("POST", f"/v1/calls/campaigns/{seg(campaign_id)}/cancel", json=merge({"reason": reason}, {}))


def _as_paged(d: Any, page: int, page_size: int) -> Any:
    total = d.get("total")
    d = dict(d)
    if total is not None:
        d["total_pages"] = max(1, -(-int(total) // page_size))
    return d


class Calls(Resource):
    """Phone calls made or received by your agents."""

    def __init__(self, client: Any) -> None:
        super().__init__(client)
        self.campaigns = Campaigns(client)

    def create(
        self,
        *,
        workflow_id: str,
        to_number: str,
        max_duration_seconds: Optional[int] = None,
        scheduled_at: When = None,
        **extra: Any,
    ) -> Any:
        """Place an outbound call with a published agent.

        ``to_number`` in E.164 format (``+14155551234``). Pass ``scheduled_at``
        to call later instead of now. This places a real call and uses credit.
        """
        body = merge(dict(workflow_id=workflow_id, to_number=to_number, max_duration_seconds=max_duration_seconds,
                          scheduled_at=iso(scheduled_at)), extra)
        return self._req("POST", "/v1/calls/create", json=body)

    def list(
        self,
        *,
        page: Optional[int] = None,
        page_size: Optional[int] = None,
        status: Optional[str] = None,
        call_type: Optional[str] = None,
        agent_id: Optional[str] = None,
        sentiment: Optional[str] = None,
        date_range: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        search: Optional[str] = None,
        ordering: Optional[str] = None,
    ) -> Any:
        """One page of calls: ``{"count", "page", "page_size", "total_pages", "results"}``.

        ``page_size`` is at most 100. ``call_type``: ``inbound`` / ``outbound``;
        ``status``: ``completed``, ``in_progress``, ``failed``, ``no_answer``, ``busy``.
        """
        return self._req("GET", "/v1/calls", params=dict(
            page=page, page_size=page_size, status=status, call_type=call_type, agent_id=agent_id,
            sentiment=sentiment, date_range=date_range, date_from=date_from, date_to=date_to,
            search=search, ordering=ordering))

    def list_all(self, *, page_size: int = 100, **filters: Any):
        """Every matching call; more pages are fetched as you loop."""
        return paged(self._c, lambda p: self.list(page=p, page_size=page_size, **filters), "results", page_size)

    def get(self, call_id: str) -> Any:
        """A call with its transcript, recording and cost."""
        return self._req("GET", f"/v1/calls/{seg(call_id)}")

    def end(self, call_id: str, *, reason: Optional[str] = None) -> Any:
        """Hang up a call that is in progress."""
        return self._req("POST", f"/v1/calls/{seg(call_id)}/end", json=merge({"reason": reason}, {}))

    def delete(self, call_id: str) -> Any:
        return self._req("DELETE", f"/v1/calls/{seg(call_id)}")

    def stats(self, *, date_range: Optional[str] = None) -> Any:
        """Totals. ``date_range``: ``today``, ``yesterday``, ``last_7_days``,
        ``last_30_days`` (default) or ``this_month``."""
        return self._req("GET", "/v1/calls/stats", params={"date_range": date_range})
