from __future__ import annotations

from typing import Any, Dict, Optional

from ._base import Resource, merge, paged, seg


class Chats(Resource):
    """Text conversations with your chat agents."""

    def start(
        self,
        *,
        workflow_id: str,
        channel: Optional[str] = None,
        customer_id: Optional[str] = None,
        customer_name: Optional[str] = None,
        customer_email: Optional[str] = None,
        customer_phone: Optional[str] = None,
        initial_message: Optional[str] = None,
        session_vars: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        **extra: Any,
    ) -> Any:
        """Start a chat. The result holds the ``session_id`` and the agent's first reply.

        ``channel``: ``api`` (default), ``web``, ``whatsapp``, ``telegram`` or
        ``messenger``. Agent replies use credit.
        """
        body = merge(dict(workflow_id=workflow_id, channel=channel, customer_id=customer_id,
                          customer_name=customer_name, customer_email=customer_email,
                          customer_phone=customer_phone, initial_message=initial_message,
                          session_vars=session_vars, metadata=metadata), extra)
        return self._req("POST", "/v1/chats/start", json=body)

    def send_message(self, session_id: str, message: str) -> Any:
        """Send the customer's message; the result holds the agent's reply."""
        return self._req("POST", f"/v1/chats/{seg(session_id)}/message", json={"message": message})

    def get(self, session_id: str) -> Any:
        """A chat with all its messages."""
        return self._req("GET", f"/v1/chats/{seg(session_id)}")

    def end(self, session_id: str, *, reason: Optional[str] = None) -> Any:
        """``reason``: ``completed``, ``user_ended``, ``agent_ended`` or ``timeout``."""
        return self._req("POST", f"/v1/chats/{seg(session_id)}/end", json=merge({"reason": reason}, {}))

    def list(
        self,
        *,
        page: Optional[int] = None,
        page_size: Optional[int] = None,
        status: Optional[str] = None,
        channel: Optional[str] = None,
        workflow_id: Optional[str] = None,
        sentiment: Optional[str] = None,
        date_range: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        search: Optional[str] = None,
        sort_by: Optional[str] = None,
        sort_order: Optional[str] = None,
    ) -> Any:
        """One page of chats: ``{"count", "page", "page_size", "total_pages", "results"}``."""
        return self._req("GET", "/v1/chats", params=dict(
            page=page, page_size=page_size, status=status, channel=channel, workflow_id=workflow_id,
            sentiment=sentiment, date_range=date_range, date_from=date_from, date_to=date_to,
            search=search, sort_by=sort_by, sort_order=sort_order))

    def list_all(self, *, page_size: int = 100, **filters: Any):
        """Every matching chat; more pages are fetched as you loop."""
        return paged(self._c, lambda p: self.list(page=p, page_size=page_size, **filters), "results", page_size)

    def stats(self, *, date_range: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None) -> Any:
        return self._req("GET", "/v1/chats/stats", params={"date_range": date_range, "date_from": date_from, "date_to": date_to})
