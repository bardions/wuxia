from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from httpx import ASGITransport, AsyncClient

from wuxia.api import dependencies
from wuxia.application.auth_service import Principal
from wuxia.main import app


class _AuthService:
    async def ensure_sect_owner(self, *, player_id: uuid.UUID, sect_id: uuid.UUID) -> None:
        if sect_id != self.allowed_sect_id:
            raise AssertionError("unexpected ownership check")

    def __init__(self, allowed_sect_id: uuid.UUID) -> None:
        self.allowed_sect_id = allowed_sect_id


class _Result:
    def __init__(self, rows: list[object]) -> None:
        self.rows = rows

    def all(self) -> list[object]:
        return self.rows

    def scalars(self) -> _Result:
        return self

    def scalar_one_or_none(self) -> object | None:
        return self.rows[0] if self.rows else None


class _Session:
    def __init__(self, rows: dict[str, list[object]]) -> None:
        self.rows = rows

    async def scalar(self, statement) -> object | None:
        text = str(statement)
        if "sects" in text:
            return uuid.uuid4()
        return None

    async def execute(self, statement) -> _Result:
        statement_text = str(statement)
        if "treaties" in statement_text:
            return _Result(self.rows.get("treaties", []))
        if "regional_landmark_influence" in statement_text:
            return _Result(self.rows.get("influence", []))
        if "regional_landmarks" in statement_text:
            return _Result(self.rows.get("landmarks", []))
        if "rival_sect_daily_events" in statement_text:
            return _Result(self.rows.get("rival_events", []))
        if "inter_sect_relations" in statement_text:
            return _Result(self.rows.get("inter_sect_relations", []))
        if "rival_sects" in statement_text:
            return _Result(self.rows.get("rival_sects", []))
        if "events" in statement_text:
            return _Result(self.rows.get("events", []))
        return _Result(self.rows.get("snapshots", []))


class _MutationSession:
    def __init__(self, initiator, target, relation=None, existing=None) -> None:
        self.initiator = initiator
        self.target = target
        self.relation = relation
        self.existing = existing
        self.added: list[object] = []

    async def get(self, model, ident):
        if ident == self.initiator.id:
            return self.initiator
        if ident == self.target.id:
            return self.target
        return None

    async def scalar(self, statement):
        text = str(statement)
        if "treaties" in text:
            return self.existing
        if "inter_sect_relations" in text:
            return self.relation
        return None

    def add(self, obj: object) -> None:
        self.added.append(obj)

    async def flush(self) -> None:
        return None


@pytest.mark.asyncio
async def test_realm_reads_return_owned_treaties_and_archive_rows() -> None:
    sect_id = uuid.uuid4()
    now = datetime.now(UTC)
    treaty = SimpleNamespace(
        id=uuid.uuid4(),
        kind="trade_agreement",
        initiator_sect_id=sect_id,
        target_sect_id=uuid.uuid4(),
        status="active",
        proposed_at=now,
        expires_at=now + timedelta(days=30),
        duration_days=30,
        shared_mastery="scholar",
        trade_yield_bonus=0.15,
        breach_penalty_score=50,
        notes="Shared river trade.",
    )
    treaty_row = (treaty, "Cloud Peak Sect", "Azure Crane Pavilion")
    landmark = SimpleNamespace(
        id=uuid.uuid4(),
        name="Jade Summit",
        region_name="Northern Mist",
        dominant_affinity="sword",
        base_prestige_gravity=100.0,
    )
    snapshot = SimpleNamespace(
        id=uuid.uuid4(),
        simulation_day=90,
        year=1,
        season="spring",
        sect_records=[{"sect_name": "Cloud Peak", "accumulated_prestige": 100.0}],
        landmark_influence_maps=[],
        major_milestone_headlines=["A tournament concluded."],
        realm_chronicle="Spring concluded.",
        created_at=now,
    )

    async def principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(), player_id=uuid.uuid4(), session_id=uuid.uuid4(), jti=uuid.uuid4()
        )

    def auth_override() -> _AuthService:
        return _AuthService(sect_id)

    async def session_override() -> _Session:
        return _Session(
            {
                "treaties": [treaty_row],
                "landmarks": [landmark],
                "influence": [],
                "snapshots": [snapshot],
            }
        )

    app.dependency_overrides[dependencies.get_current_principal] = principal_override
    app.dependency_overrides[dependencies.get_auth_service] = auth_override
    app.dependency_overrides[dependencies.get_session] = session_override
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            treaties = await client.get(f"/api/v1/diplomacy/treaties?sect_id={sect_id}")
            landmarks = await client.get("/api/v1/diplomacy/landmarks")
            snapshots = await client.get("/api/v1/archive/snapshots")

        assert treaties.status_code == 200
        assert treaties.json()[0]["kind"] == "trade_agreement"
        assert landmarks.status_code == 200
        assert landmarks.json()[0]["landmark_name"] == "Jade Summit"
        assert landmarks.json()[0]["status"] == "unclaimed"
        assert snapshots.status_code == 200
        assert snapshots.json()[0]["simulation_day"] == 90
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_treaty_proposal_rejects_insufficient_trust_and_requires_key() -> None:
    sect_id = uuid.uuid4()
    target_id = uuid.uuid4()
    initiator = SimpleNamespace(id=sect_id, name="Cloud Peak Sect")
    target = SimpleNamespace(id=target_id, name="Azure Crane Pavilion")
    relation = SimpleNamespace(trust_score=0)

    async def principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(), player_id=uuid.uuid4(), session_id=uuid.uuid4(), jti=uuid.uuid4()
        )

    def auth_override() -> _AuthService:
        return _AuthService(sect_id)

    async def session_override() -> _MutationSession:
        return _MutationSession(initiator, target, relation=relation)

    app.dependency_overrides[dependencies.get_current_principal] = principal_override
    app.dependency_overrides[dependencies.get_auth_service] = auth_override
    app.dependency_overrides[dependencies.get_session] = session_override
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            missing_key = await client.post(
                "/api/v1/diplomacy/treaties/propose",
                json={
                    "initiator_sect_id": str(sect_id),
                    "target_sect_id": str(target_id),
                    "kind": "trade_agreement",
                },
            )
            rejected = await client.post(
                "/api/v1/diplomacy/treaties/propose",
                headers={"Idempotency-Key": "trust-test"},
                json={
                    "initiator_sect_id": str(sect_id),
                    "target_sect_id": str(target_id),
                    "kind": "trade_agreement",
                },
            )
        assert missing_key.status_code == 400
        assert rejected.status_code == 409
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_treaty_proposal_emits_event_and_outbox_and_replays(monkeypatch) -> None:
    sect_id = uuid.uuid4()
    target_id = uuid.uuid4()
    initiator = SimpleNamespace(id=sect_id, name="Cloud Peak Sect")
    target = SimpleNamespace(id=target_id, name="Azure Crane Pavilion")
    relation = SimpleNamespace(trust_score=30)
    session = _MutationSession(initiator, target, relation=relation)

    async def principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(), player_id=uuid.uuid4(), session_id=uuid.uuid4(), jti=uuid.uuid4()
        )

    def auth_override() -> _AuthService:
        return _AuthService(sect_id)

    async def session_override() -> _MutationSession:
        return session

    app.dependency_overrides[dependencies.get_current_principal] = principal_override
    app.dependency_overrides[dependencies.get_auth_service] = auth_override
    app.dependency_overrides[dependencies.get_session] = session_override
    try:
        payload = {
            "initiator_sect_id": str(sect_id),
            "target_sect_id": str(target_id),
            "kind": "trade_agreement",
        }
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            first = await client.post(
                "/api/v1/diplomacy/treaties/propose",
                headers={"Idempotency-Key": "same-key"},
                json=payload,
            )
            treaty = next(obj for obj in session.added if obj.__class__.__name__ == "TreatyORM")
            first_payload = first.json()
            session.existing = treaty
            # Simulate the client losing the first response after the write committed.
            replay = await client.post(
                "/api/v1/diplomacy/treaties/propose",
                headers={"Idempotency-Key": "same-key"},
                json=payload,
            )
            conflict = await client.post(
                "/api/v1/diplomacy/treaties/propose",
                headers={"Idempotency-Key": "same-key"},
                json={**payload, "duration_days": 90},
            )
        assert first.status_code == 201
        assert replay.status_code == 201
        assert conflict.status_code == 409
        assert replay.json() == first_payload
        assert len([obj for obj in session.added if obj.__class__.__name__ == "TreatyORM"]) == 1
        assert len([obj for obj in session.added if obj.__class__.__name__ == "EventORM"]) == 1
        assert (
            len([obj for obj in session.added if obj.__class__.__name__ == "EventOutboxORM"]) == 1
        )
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_realm_rivals_and_world_feed_endpoints() -> None:
    sect_id = uuid.uuid4()
    now = datetime.now(UTC)

    rival = SimpleNamespace(
        id=uuid.uuid4(),
        name="Azure Crane Pavilion",
        tier="foundation",
        doctrine="Scholarly diplomacy",
        aggression=0.3,
        cunning=0.4,
        commerce=0.8,
        martial_pressure=0.3,
    )
    event = SimpleNamespace(
        id=uuid.uuid4(),
        sect_id=sect_id,
        event_type="discovery",
        occurred_at=now,
        context={
            "headline": "Ancient Scripture Uncovered",
            "scene": "A hidden chamber in Crimson Valley was revealed.",
            "system": "sect_evolution",
        },
    )

    async def principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(), player_id=uuid.uuid4(), session_id=uuid.uuid4(), jti=uuid.uuid4()
        )

    def auth_override() -> _AuthService:
        return _AuthService(sect_id)

    async def session_override() -> _Session:
        return _Session({"rival_sects": [rival], "events": [event], "treaties": []})

    app.dependency_overrides[dependencies.get_current_principal] = principal_override
    app.dependency_overrides[dependencies.get_auth_service] = auth_override
    app.dependency_overrides[dependencies.get_session] = session_override
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            rivals_res = await client.get(f"/api/v1/diplomacy/rivals?sect_id={sect_id}")
            feed_res = await client.get(f"/api/v1/realm/world-feed?sect_id={sect_id}")

        assert rivals_res.status_code == 200
        rivals_data = rivals_res.json()
        assert len(rivals_data) >= 1
        assert rivals_data[0]["rival_name"] == "Azure Crane Pavilion"

        assert feed_res.status_code == 200
        feed_data = feed_res.json()
        assert len(feed_data) >= 1
        assert feed_data[0]["title"] == "Ancient Scripture Uncovered"
        assert feed_data[0]["feed_type"] == "discovery"
    finally:
        app.dependency_overrides.clear()
