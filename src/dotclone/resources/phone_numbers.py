from __future__ import annotations

from typing import Any, Optional

from ._base import Resource, merge, seg


class PhoneNumbers(Resource):
    """The phone numbers on your account."""

    def list(self) -> Any:
        return self._req("GET", "/v1/phone-numbers")

    def get(self, phone_number_id: str) -> Any:
        return self._req("GET", f"/v1/phone-numbers/{seg(phone_number_id)}")

    def update(self, phone_number_id: str, *, workflow_id: Optional[str] = None, friendly_name: Optional[str] = None) -> Any:
        """Rename the number or attach another agent to it."""
        body = merge(dict(workflow_id=workflow_id, friendly_name=friendly_name), {})
        return self._req("PATCH", f"/v1/phone-numbers/{seg(phone_number_id)}", json=body)

    def delete(self, phone_number_id: str) -> Any:
        """Release the number. This cannot be undone."""
        return self._req("DELETE", f"/v1/phone-numbers/{seg(phone_number_id)}")

    def get_forwarding(self, phone_number_id: str) -> Any:
        return self._req("GET", f"/v1/phone-numbers/{seg(phone_number_id)}/forwarding")

    def set_forwarding(
        self,
        phone_number_id: str,
        *,
        inbound_action: str,
        forward_to_workflow_id: Optional[str] = None,
        forward_to_number: Optional[str] = None,
        forward_ring_timeout: Optional[int] = None,
    ) -> Any:
        """What happens to incoming calls. ``inbound_action``:
        ``workflow`` (this number's agent answers), ``forward_workflow`` (another
        agent, ``forward_to_workflow_id``), ``forward_number`` (a person,
        ``forward_to_number``) or ``reject``."""
        body = merge(dict(inbound_action=inbound_action, forward_to_workflow_id=forward_to_workflow_id,
                          forward_to_number=forward_to_number, forward_ring_timeout=forward_ring_timeout), {})
        return self._req("PUT", f"/v1/phone-numbers/{seg(phone_number_id)}/forwarding", json=body)

    def create_sip_trunk(
        self,
        *,
        phone_number: str,
        sip_uri: str,
        sip_username: Optional[str] = None,
        sip_password: Optional[str] = None,
        sip_protocol: Optional[str] = None,
        nickname: Optional[str] = None,
    ) -> Any:
        """Bring your own number through a SIP trunk."""
        body = merge(dict(phone_number=phone_number, sip_uri=sip_uri, sip_username=sip_username,
                          sip_password=sip_password, sip_protocol=sip_protocol, nickname=nickname), {})
        return self._req("POST", "/v1/phone-numbers/sip-trunk", json=body)


class PhoneProviders(Resource):
    """Telephony providers you can buy or connect numbers from."""

    def list(self) -> Any:
        return self._req("GET", "/v1/phone-providers")

    def get(self, provider: str) -> Any:
        return self._req("GET", f"/v1/phone-providers/{seg(provider)}")
