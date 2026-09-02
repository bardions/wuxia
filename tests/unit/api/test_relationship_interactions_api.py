from __future__ import annotations

import uuid
from datetime import datetime

import pytest
from httpx import ASGITransport, AsyncClient

from wuxia.api import dependencies
from wuxia.application.auth_service import Principal
from wuxia.application.relationship_service import RelationshipUpdateResult
from wuxia.domain.agents.models import RelationshipType
from wuxia.domain.agents.relationship_interactions import (
    RelationshipInteractionKind,
    RelationshipStoryOpportunity,
)
from wuxia.main import app


class _AuthServiceStub:
    async def ensure_sect_owner(self, *, player_id: uuid.UUID, sect_id: uuid.UUID) -> None:
        return None

    async def ensure_agent_owner(self, *, player_id: uuid.UUID, agent_id: uuid.UUID) -> None:
        return None


class _RelationshipServiceStub:
    async def apply_interaction(
        self,
        *,
        sect_id: uuid.UUID,
        source_agent_id: uuid.UUID,
        target_agent_id: uuid.UUID,
        interaction_kind: RelationshipInteractionKind,
        occurred_at: datetime,
    ) -> RelationshipUpdateResult:
        _ = (sect_id, source_agent_id, target_agent_id, interaction_kind, occurred_at)
        event_id = uuid.uuid4()
        return RelationshipUpdateResult(
            event_id=event_id,
            opportunities=(
                RelationshipStoryOpportunity(
                    source_agent_id=source_agent_id,
                    target_agent_id=target_agent_id,
                    old_type=RelationshipType.NEUTRAL,
                    new_type=RelationshipType.FRIEND,
                    score_before=18,
                    score_after=26,
                    delta=8,
                    hook="bond shifted from neutral to friend",
                ),
            ),
        )


@pytest.mark.asyncio
async def test_relationship_interaction_endpoint_is_authenticated_and_returns_opportunities(
) -> None:
    owner_player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    source_agent_id = uuid.uuid4()
    target_agent_id = uuid.uuid4()

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    def _auth_service_override() -> _AuthServiceStub:
        return _AuthServiceStub()

    def _relationship_service_override() -> _RelationshipServiceStub:
        return _RelationshipServiceStub()

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_auth_service] = _auth_service_override
    app.dependency_overrides[dependencies.get_relationship_service] = _relationship_service_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/v1/relationships/interactions",
                json={
                    "sect_id": str(sect_id),
                    "source_agent_id": str(source_agent_id),
                    "target_agent_id": str(target_agent_id),
                    "interaction_kind": "shared_training",
                },
            )

        assert response.status_code == 201
        body = response.json()
        assert "event_id" in body
        assert len(body["opportunities"]) == 1
        assert body["opportunities"][0]["new_type"] == "friend"
    finally:
        app.dependency_overrides.clear()
