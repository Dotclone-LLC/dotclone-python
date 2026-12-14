from __future__ import annotations

from typing import Any, Dict, Optional

from ._base import Resource, merge, seg


class Agents(Resource):
    """Your AI agents (called workflows inside the app)."""

    def list(self, *, agent_type: Optional[str] = None, workflow_type: Optional[str] = None) -> Any:
        """All your agents. ``agent_type``: ``voice``, ``chat`` or ``voice_chat``."""
        return self._req("GET", "/v1/agents", params={"agent_type": agent_type, "workflow_type": workflow_type})

    def get(self, agent_id: str) -> Any:
        return self._req("GET", f"/v1/agents/{seg(agent_id)}")

    def create(
        self,
        *,
        agent_name: str,
        agent_type: Optional[str] = None,
        workflow_type: Optional[str] = None,
        system_prompt: Optional[str] = None,
        global_settings: Optional[Dict[str, Any]] = None,
        **extra: Any,
    ) -> Any:
        """Create an agent. ``agent_type``: ``voice`` (default), ``chat`` or ``voice_chat``;
        ``workflow_type``: ``conversation_flow`` (default) or ``single_prompt``."""
        body = merge(dict(agent_name=agent_name, agent_type=agent_type, workflow_type=workflow_type,
                          system_prompt=system_prompt, global_settings=global_settings), extra)
        return self._req("POST", "/v1/agents", json=body)

    def update(
        self,
        agent_id: str,
        *,
        agent_name: Optional[str] = None,
        system_prompt: Optional[str] = None,
        global_settings: Optional[Dict[str, Any]] = None,
        **extra: Any,
    ) -> Any:
        """Change an agent. Only the fields you pass are sent."""
        body = merge(dict(agent_name=agent_name, system_prompt=system_prompt, global_settings=global_settings), extra)
        return self._req("PUT", f"/v1/agents/{seg(agent_id)}", json=body)

    def delete(self, agent_id: str) -> Any:
        return self._req("DELETE", f"/v1/agents/{seg(agent_id)}")

    def publish(
        self,
        agent_id: str,
        *,
        phone_number_id: str,
        enable_incoming_calls: Optional[bool] = None,
        enable_sms: Optional[bool] = None,
    ) -> Any:
        """Put the agent live on one of your phone numbers."""
        body = merge(dict(phone_number_id=phone_number_id, enable_incoming_calls=enable_incoming_calls,
                          enable_sms=enable_sms), {})
        return self._req("POST", f"/v1/agents/{seg(agent_id)}/publish", json=body)
