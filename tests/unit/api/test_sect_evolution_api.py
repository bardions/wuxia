from __future__ import annotations

import uuid
from datetime import UTC, datetime, timezone
from types import SimpleNamespace

import pytest
from httpx import ASGITransport, AsyncClient

from wuxia.api import dependencies
from wuxia.application.auth_service import Principal
from wuxia.main import app


class _AuthServiceNoop:
    async def ensure_sect_owner(self, *, player_id: uuid.UUID, sect_id: uuid.UUID) -> None:
        return


class _SessionStub:
    def __init__(self, sect: SimpleNamespace | None, discovery_events: list[SimpleNamespace] | None = None) -> None:
        self._sect = sect
        self._discovery_events = discovery_events or []

    async def get(self, model, key):
        return self._sect

    async def execute(self, _query):
        class _Result:
            def __init__(self, rows):
                self._rows = rows

            def scalars(self):
                return self

            def all(self):
                return self._rows

        return _Result(self._discovery_events)


@pytest.mark.asyncio
async def test_get_sect_evolution_returns_mastery_snapshot() -> None:
    owner_player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    reinforced_at = datetime(2026, 9, 4, 12, 0, tzinfo=timezone.utc)
    sect = SimpleNamespace(
        id=sect_id,
        evolution_mastery_states={
            "scholar": {
                "kind": "scholar",
                "score": 48.5,
                "stage": "strong",
                "evolution_tier": "school",
                "last_reinforced_at": reinforced_at.isoformat(),
            },
            "diplomacy": {
                "kind": "diplomacy",
                "score": 44.0,
                "stage": "strong",
                "evolution_tier": "lineage",
                "last_reinforced_at": reinforced_at.isoformat(),
            },
        },
        evolution_identity_summary={
            "dominant_masteries": ["scholar", "diplomacy"],
            "composite_identity": "Imperial Advisors",
            "stage": "strong",
            "identity_key": "composite:scholar:diplomacy",
            "identity_kind": "composite",
            "identity_name": None,
            "tradition_score": 58.0,
            "support_masteries": ["scholar", "diplomacy"],
            "tradition_scores": {"scholar": 49.5, "diplomacy": 45.0},
            "mastery_focus_tier": "school",
        },
    )
    discovery_event = SimpleNamespace(
        id=uuid.uuid4(),
        occurred_at=reinforced_at,
        context={
            "system": "sect_evolution",
            "summary": "Sect identity recognized as Imperial Advisors.",
            "stage": "discovered",
            "discovery_type": "composite",
            "composite_identity": "Imperial Advisors",
            "mastery_tier": "tradition",
            "dominant_masteries": ["scholar", "diplomacy"],
        },
    )
    drift_event = SimpleNamespace(
        id=uuid.uuid4(),
        occurred_at=reinforced_at,
        context={
            "system": "sect_evolution",
            "summary": "Sect mastery in sword recedes from public recognition.",
            "stage": "strong",
            "prior_stage": "discovered",
            "is_drift": True,
            "discovery_type": "mastery_drift",
            "mastery": "sword",
            "mastery_tier": "school",
            "prior_mastery_tier": "tradition",
            "dominant_masteries": ["diplomacy", "scholar"],
        },
    )

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    async def _session_override() -> _SessionStub:
        return _SessionStub(sect=sect, discovery_events=[discovery_event, drift_event])

    def _auth_service_override() -> _AuthServiceNoop:
        return _AuthServiceNoop()

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_session] = _session_override
    app.dependency_overrides[dependencies.get_auth_service] = _auth_service_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(f"/api/v1/sects/{sect_id}/evolution")
        assert response.status_code == 200
        body = response.json()
        assert body["sect_id"] == str(sect_id)
        assert body["identity_summary"]["composite_identity"] == "Imperial Advisors"
        assert body["identity_summary"]["identity_key"] == "composite:scholar:diplomacy"
        assert body["identity_summary"]["identity_kind"] == "composite"
        assert body["identity_summary"]["tradition_score"] == 58.0
        assert body["identity_summary"]["support_masteries"] == ["scholar", "diplomacy"]
        assert body["identity_summary"]["tradition_scores"]["scholar"] == 49.5
        assert body["identity_summary"]["mastery_focus_tier"] == "school"
        assert body["identity_trend"]["direction"] == "revealed"
        assert body["identity_trend"]["source"] == "event"
        assert body["identity_trend"]["headline"] == "Sect identity recognized as Imperial Advisors."
        assert body["mastery_states"][0]["kind"] == "scholar"
        assert body["mastery_states"][0]["evolution_tier"] == "school"
        assert body["mastery_states"][1]["kind"] == "diplomacy"
        assert len(body["recent_discoveries"]) == 2
        assert body["recent_discoveries"][0]["summary"] == "Sect identity recognized as Imperial Advisors."
        assert body["recent_discoveries"][0]["composite_identity"] == "Imperial Advisors"
        assert body["recent_discoveries"][0]["mastery_tier"] == "tradition"
        assert body["recent_discoveries"][1]["is_drift"] is True
        assert body["recent_discoveries"][1]["prior_stage"] == "discovered"
        assert body["recent_discoveries"][1]["prior_mastery_tier"] == "tradition"
        assert body["recent_identity_events"][1]["discovery_type"] == "mastery_drift"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_get_sect_identity_history_returns_canonical_timeline() -> None:
    owner_player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    now = datetime(2026, 9, 4, 12, 0, tzinfo=timezone.utc)
    sect = SimpleNamespace(id=sect_id)
    discovery_event = SimpleNamespace(
        id=uuid.uuid4(),
        occurred_at=now,
        context={
            "system": "sect_evolution",
            "summary": "Sect identity recognized as Imperial Advisors.",
            "stage": "discovered",
            "prior_stage": None,
            "is_drift": False,
            "discovery_type": "composite",
            "composite_identity": "Imperial Advisors",
        },
    )
    drift_event = SimpleNamespace(
        id=uuid.uuid4(),
        occurred_at=now,
        context={
            "system": "sect_evolution",
            "summary": "Sect mastery in sword recedes from public recognition.",
            "stage": "strong",
            "prior_stage": "discovered",
            "is_drift": True,
            "discovery_type": "mastery_drift",
            "mastery": "sword",
        },
    )

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    async def _session_override() -> _SessionStub:
        return _SessionStub(sect=sect, discovery_events=[discovery_event, drift_event])

    def _auth_service_override() -> _AuthServiceNoop:
        return _AuthServiceNoop()

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_session] = _session_override
    app.dependency_overrides[dependencies.get_auth_service] = _auth_service_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(f"/api/v1/sects/{sect_id}/identity-history?limit=10")
        assert response.status_code == 200
        body = response.json()
        assert len(body) == 2
        assert body[0]["discovery_type"] == "composite"
        assert body[1]["discovery_type"] == "mastery_drift"
        assert body[1]["is_drift"] is True
        assert body[1]["prior_stage"] == "discovered"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_public_sect_dossier_aggregates_legacy_and_recall_references() -> None:
    owner_player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    now = datetime(2026, 9, 4, 12, 0, tzinfo=timezone.utc)
    sect = SimpleNamespace(
        id=sect_id,
        name="Cloud Peak Sect",
        tier="foundation",
        specialization="scholarly",
        momentum_lifetime_total=180.0,
        evolution_mastery_states={"scholar": {"score": 52}},
        evolution_identity_summary={
            "identity_name": "The Listening Tradition",
            "stage": "tradition",
            "dominant_masteries": ["scholar"],
            "discovered_traditions": ["The Listening Tradition"],
        },
    )
    events = [
        SimpleNamespace(
            id=uuid.uuid4(),
            event_type="discovery",
            occurred_at=now,
            context={"summary": "The scripture hall was discovered.", "consequence": "Scholarship now guides the sect."},
        ),
        SimpleNamespace(
            id=uuid.uuid4(),
            event_type="tournament_bout",
            occurred_at=now,
            context={"headline": "Cloud Peak won the circuit.", "winner_sect_id": str(sect_id)},
        ),
    ]

    class _DossierSession(_SessionStub):
        def __init__(self) -> None:
            super().__init__(sect=sect, discovery_events=events)

        async def scalar(self, _query):
            return None

        async def execute(self, query):
            text = str(query)

            class _Result:
                def __init__(self, rows):
                    self._rows = rows

                def scalars(self):
                    return self

                def all(self):
                    return self._rows

            if "treaties" in text or "regional_landmark_influence" in text:
                return _Result([])
            return _Result(events)

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    async def _session_override() -> _DossierSession:
        return _DossierSession()

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_session] = _session_override
    app.dependency_overrides[dependencies.get_auth_service] = _AuthServiceNoop

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(f"/api/v1/sects/{sect_id}/public-dossier")

        assert response.status_code == 200
        body = response.json()
        assert body["sect_name"] == "Cloud Peak Sect"
        assert body["identity_name"] == "The Listening Tradition"
        assert "The Listening Tradition" in body["active_traditions"]
        assert body["tournaments_won_count"] == 1
        assert len(body["long_horizon_recall_references"]) == 2
    finally:
        app.dependency_overrides.clear()