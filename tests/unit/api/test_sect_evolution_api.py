from __future__ import annotations

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from httpx import ASGITransport, AsyncClient

import wuxia.api.v1.sects as sects_api
from wuxia.api import dependencies
from wuxia.api.schemas import build_sect_evolution_read, build_sect_identity_summary
from wuxia.application.auth_service import Principal
from wuxia.domain.agents.models import RelationshipType
from wuxia.domain.sect.evidence import ConfirmedSectDiscovery
from wuxia.main import app


class _AuthServiceNoop:
    async def ensure_sect_owner(self, *, player_id: uuid.UUID, sect_id: uuid.UUID) -> None:
        return


class _SessionStub:
    def __init__(
        self, sect: SimpleNamespace | None, discovery_events: list[SimpleNamespace] | None = None
    ) -> None:
        self._sect = sect
        self._discovery_events = discovery_events or []

    async def get(self, model, key):
        return self._sect

    async def execute(self, query):
        class _Result:
            def __init__(self, rows):
                self._rows = rows

            def scalars(self):
                return self

            def all(self):
                return self._rows

        if "relationships" in str(query):
            return _Result([])
        return _Result(self._discovery_events)


@pytest.mark.asyncio
async def test_get_sect_evolution_returns_mastery_snapshot() -> None:
    owner_player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    reinforced_at = datetime(2026, 9, 4, 12, 0, tzinfo=UTC)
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
            "memory_interpretation": {
                "concept_key": "memory",
                "status": "contested",
                "candidates": [
                    {
                        "key": "living_legacy",
                        "score": 7,
                        "supporting_event_ids": [str(uuid.UUID(int=101))],
                        "contradicting_event_ids": [],
                        "supporting_character_ids": [str(uuid.UUID(int=201))],
                        "evidence_kinds": ["loss", "memory"],
                    },
                    {
                        "key": "open_knowledge",
                        "score": 8,
                        "supporting_event_ids": [str(uuid.UUID(int=102))],
                        "contradicting_event_ids": [str(uuid.UUID(int=101))],
                        "supporting_character_ids": [str(uuid.UUID(int=202))],
                        "evidence_kinds": ["knowledge", "memory"],
                    },
                ],
                "evaluated_at": reinforced_at.isoformat(),
                "schema_version": 1,
            },
        },
    )
    discovery_event = SimpleNamespace(
        id=uuid.uuid4(),
        sect_id=sect_id,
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
        sect_id=sect_id,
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
        memory = body["identity_summary"]["memory_interpretation"]
        assert memory["status"] == "contested"
        assert memory["selected_key"] is None
        assert [candidate["key"] for candidate in memory["candidates"]] == [
            "living_legacy",
            "open_knowledge",
        ]
        assert memory["candidates"][1]["contradicting_event_ids"] == [str(uuid.UUID(int=101))]
        assert body["identity_trend"]["direction"] == "revealed"
        assert body["identity_trend"]["source"] == "event"
        assert (
            body["identity_trend"]["headline"] == "Sect identity recognized as Imperial Advisors."
        )
        assert body["mastery_states"][0]["kind"] == "scholar"
        assert body["mastery_states"][0]["evolution_tier"] == "school"
        assert body["mastery_states"][1]["kind"] == "diplomacy"
        assert len(body["recent_discoveries"]) == 2
        assert (
            body["recent_discoveries"][0]["summary"]
            == "Sect identity recognized as Imperial Advisors."
        )
        assert body["recent_discoveries"][0]["composite_identity"] == "Imperial Advisors"
        assert body["recent_discoveries"][0]["mastery_tier"] == "tradition"
        assert body["recent_discoveries"][1]["is_drift"] is True
        assert body["recent_discoveries"][1]["prior_stage"] == "discovered"
        assert body["recent_discoveries"][1]["prior_mastery_tier"] == "tradition"
        assert body["recent_identity_events"][1]["discovery_type"] == "mastery_drift"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_get_sect_evolution_checks_ownership_before_loading_sect() -> None:
    owner_player_id = uuid.uuid4()
    sect_id = uuid.uuid4()

    class _DeniedAuthService:
        async def ensure_sect_owner(self, *, player_id: uuid.UUID, sect_id: uuid.UUID) -> None:
            from wuxia.core.api_errors import ApiError

            raise ApiError(code="AUTH_FORBIDDEN", message="not owner", status=403)

    class _MustNotLoadSession:
        async def get(self, *_args, **_kwargs):
            raise AssertionError("sect must not be loaded before ownership succeeds")

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_session] = _MustNotLoadSession
    app.dependency_overrides[dependencies.get_auth_service] = _DeniedAuthService
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(f"/api/v1/sects/{sect_id}/evolution")
        assert response.status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_interpretation_read_builder_derives_single_and_omits_legacy_data() -> None:
    single = build_sect_identity_summary(
        {
            "memory_interpretation": {
                "concept_key": "memory",
                "status": "single",
                "candidates": [
                    {
                        "key": "living_legacy",
                        "score": 4,
                        "supporting_event_ids": [str(uuid.UUID(int=301))],
                        "supporting_character_ids": [str(uuid.UUID(int=302))],
                    }
                ],
                "evaluated_at": "2026-10-12T12:00:00+00:00",
            }
        }
    )
    legacy = build_sect_identity_summary({"stage": "latent"})
    malformed = build_sect_identity_summary(
        {
            "memory_interpretation": {
                "concept_key": "memory",
                "status": [],
                "evaluated_at": "2026-10-12T12:00:00+00:00",
            }
        }
    )

    assert single.memory_interpretation is not None
    assert single.memory_interpretation.selected_key == "living_legacy"
    assert legacy.memory_interpretation is None
    assert malformed.memory_interpretation is None


def test_sect_evolution_read_exposes_provenance_profile_from_evidence_ledger() -> None:
    sect_id = uuid.UUID(int=777)
    source_event_id = uuid.UUID(int=778)
    actor_id = uuid.UUID(int=779)
    occurred_at = datetime(2026, 10, 14, 12, 0, tzinfo=UTC)
    sect = SimpleNamespace(
        id=sect_id,
        evolution_mastery_states={},
        evolution_identity_summary={
            "evidence_records": [
                {
                    "evidence_id": "research-source-1",
                    "kind": "knowledge",
                    "event_id": str(source_event_id),
                    "actor_id": str(actor_id),
                    "actor_role": "initiator",
                    "qualifier": "research",
                    "contribution": 1,
                    "occurred_at": occurred_at.isoformat(),
                    "schema_version": 1,
                }
            ]
        },
    )

    response = build_sect_evolution_read(sect)

    profile = response.profile
    metric = profile.research_profile["investigations_completed"]
    assert profile.sect_id == sect_id
    assert metric.value == 1
    assert metric.sources[0].source_id == source_event_id
    assert metric.sources[0].actor_id == actor_id
    assert profile.as_of == occurred_at
    assert "behavior_profile" in profile.unavailable_fields


def test_sect_evolution_read_exposes_discovery_projection_and_source_event_ids() -> None:
    sect_id = uuid.UUID(int=910)
    projection_id = uuid.UUID(int=911)
    source_id = uuid.UUID(int=912)
    occurred_at = datetime(2026, 10, 14, tzinfo=UTC)
    sect = SimpleNamespace(
        id=sect_id,
        evolution_mastery_states={},
        evolution_identity_summary={},
    )

    response = build_sect_evolution_read(
        sect,
        sect_discoveries=(
            ConfirmedSectDiscovery(
                event_id=projection_id,
                source_event_id=source_id,
                discovery_type="tradition",
                stage="established",
                is_drift=False,
                occurred_at=occurred_at.isoformat(),
            ),
        ),
    )

    metric = response.profile.discovery_profile["discoveries_made"]
    assert metric.value == 1
    assert metric.sources[0].source_id == projection_id
    assert metric.sources[0].source_event_id == source_id
    assert metric.sources[0].actor_id is None


@pytest.mark.asyncio
async def test_confirmed_mentorship_requires_reciprocal_event_backed_rows() -> None:
    sect_id = uuid.UUID(int=880)
    mentor_id = uuid.UUID(int=881)
    disciple_id = uuid.UUID(int=882)
    event_id = uuid.UUID(int=883)
    mentor_relationship_id = uuid.UUID(int=884)
    occurred_at = datetime(2026, 10, 14, tzinfo=UTC)
    rows = [
        (
            mentor_relationship_id,
            mentor_id,
            disciple_id,
            RelationshipType.MENTOR,
            event_id,
            occurred_at,
        ),
        (
            uuid.UUID(int=885),
            disciple_id,
            mentor_id,
            RelationshipType.DISCIPLE,
            event_id,
            occurred_at,
        ),
        (
            uuid.UUID(int=886),
            mentor_id,
            uuid.UUID(int=887),
            RelationshipType.MENTOR,
            event_id,
            occurred_at,
        ),
        (
            uuid.UUID(int=888),
            uuid.UUID(int=889),
            uuid.UUID(int=890),
            RelationshipType.MENTOR,
            None,
            occurred_at,
        ),
    ]

    class _Rows:
        def all(self):
            return rows

    class _Session:
        async def execute(self, _query):
            return _Rows()

    mentorships = await sects_api._confirmed_mentorships(_Session(), sect_id)
    assert len(mentorships) == 1
    assert mentorships[0].relationship_id == mentor_relationship_id
    assert mentorships[0].source_event_id == event_id
    assert mentorships[0].mentor_id == mentor_id
    assert mentorships[0].disciple_id == disciple_id


@pytest.mark.asyncio
async def test_profile_discovery_loader_requires_structured_sect_evolution_source() -> None:
    sect_id = uuid.UUID(int=901)
    source_id = uuid.UUID(int=902)
    occurred_at = datetime(2026, 10, 14, tzinfo=UTC)
    events = [
        SimpleNamespace(
            id=uuid.UUID(int=903),
            occurred_at=occurred_at,
            context={
                "system": "sect_evolution",
                "source_event_id": str(source_id),
                "discovery_type": "school",
                "stage": "established",
                "is_drift": False,
            },
        ),
        SimpleNamespace(
            id=uuid.UUID(int=904),
            occurred_at=occurred_at,
            context={"system": "arrival", "discovery_type": "arrival", "stage": "discovered"},
        ),
    ]

    class _Rows:
        def scalars(self):
            return self

        def all(self):
            return events

    class _Session:
        async def execute(self, _query):
            return _Rows()

    loaded = await sects_api._profile_sect_discoveries(_Session(), sect_id)
    assert len(loaded) == 1
    assert loaded[0].event_id == uuid.UUID(int=903)
    assert loaded[0].source_event_id == source_id
    assert loaded[0].discovery_type == "school"


@pytest.mark.asyncio
async def test_profile_treaty_loader_accepts_only_owned_fulfillment_events() -> None:
    sect_id = uuid.UUID(int=920)
    counterpart_id = uuid.UUID(int=921)
    treaty_id = uuid.UUID(int=922)
    event_id = uuid.UUID(int=923)
    now = datetime(2026, 10, 15, tzinfo=UTC)
    events = [
        SimpleNamespace(
            id=event_id,
            sect_id=sect_id,
            occurred_at=now,
            context={
                "system": "diplomacy",
                "transition": "treaty_fulfilled",
                "treaty_id": str(treaty_id),
                "counterpart_sect_id": str(counterpart_id),
                "treaty_kind": "research_union",
            },
        ),
        SimpleNamespace(
            id=uuid.UUID(int=924),
            sect_id=sect_id,
            occurred_at=now,
            context={
                "system": "diplomacy",
                "transition": "treaty_proposed",
                "treaty_id": str(uuid.UUID(int=925)),
                "counterpart_sect_id": str(counterpart_id),
                "treaty_kind": "trade_agreement",
            },
        ),
        SimpleNamespace(
            id=uuid.UUID(int=926),
            sect_id=uuid.UUID(int=927),
            occurred_at=now,
            context={
                "system": "diplomacy",
                "transition": "treaty_fulfilled",
                "treaty_id": str(uuid.UUID(int=928)),
                "counterpart_sect_id": str(counterpart_id),
                "treaty_kind": "trade_agreement",
            },
        ),
    ]

    class _Rows:
        def scalars(self):
            return self

        def all(self):
            return events

    class _Session:
        async def execute(self, _query):
            return _Rows()

    fulfillments = await sects_api._profile_treaty_fulfillments(_Session(), sect_id)
    assert len(fulfillments) == 1
    assert fulfillments[0].treaty_id == treaty_id
    assert fulfillments[0].event_id == event_id
    assert fulfillments[0].sect_id == sect_id
    assert fulfillments[0].counterpart_sect_id == counterpart_id


def test_interpretation_read_builder_filters_unknown_keys_and_bounds_provenance() -> None:
    event_ids = [str(uuid.uuid4()) for _ in range(30)]
    character_ids = [str(uuid.uuid4()) for _ in range(30)]
    summary = build_sect_identity_summary(
        {
            "memory_interpretation": {
                "concept_key": "memory",
                "status": "contested",
                "selected_key": "open_knowledge",
                "candidates": [
                    {
                        "key": "invented_candidate",
                        "score": 99,
                        "supporting_event_ids": event_ids,
                    },
                    {
                        "key": "living_legacy",
                        "score": 3,
                        "supporting_event_ids": [*event_ids, "not-a-uuid"],
                        "supporting_character_ids": character_ids,
                        "evidence_kinds": [
                            "loss",
                            "memory",
                            "knowledge",
                            "preservation",
                            "unknown",
                        ],
                    },
                ],
                "evaluated_at": "2026-10-12T12:00:00+00:00",
            }
        }
    )

    interpretation = summary.memory_interpretation
    assert interpretation is not None
    assert interpretation.status == "contested"
    assert interpretation.selected_key is None
    assert [candidate.key for candidate in interpretation.candidates] == ["living_legacy"]
    assert len(interpretation.candidates[0].supporting_event_ids) == 24
    assert len(interpretation.candidates[0].supporting_character_ids) == 24
    assert interpretation.candidates[0].evidence_kinds == [
        "loss",
        "memory",
        "knowledge",
        "preservation",
    ]


@pytest.mark.asyncio
async def test_get_sect_identity_history_returns_canonical_timeline() -> None:
    owner_player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    now = datetime(2026, 9, 4, 12, 0, tzinfo=UTC)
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
    now = datetime(2026, 9, 4, 12, 0, tzinfo=UTC)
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
            context={
                "summary": "The scripture hall was discovered.",
                "consequence": "Scholarship now guides the sect.",
            },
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

        sect.evolution_identity_summary = {}
        sect.evolution_mastery_states = {}
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as absent_client:
            absent_response = await absent_client.get(
                f"/api/v1/sects/{sect_id}/public-dossier"
            )
        assert absent_response.status_code == 200
        absent_body = absent_response.json()
        assert absent_body["identity_name"] is None
        assert absent_body["historical_title"] is None
        assert absent_body["tradition_stage"] is None
        assert absent_body["dominant_masteries"] == []
        assert absent_body["active_traditions"] == []
        assert absent_body["legacy_milestones"] == [
            "Claimed 1 tournament championship laurels"
        ]
        assert (
            absent_body["world_reputation_summary"]
            == "No supported tradition lineage is recorded yet."
        )

        sect.evolution_identity_summary = {
            "discovered_halls": ["The Quiet Hall"],
            "discovered_schools": ["The Listening School"],
        }
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as lineage_client:
            lineage_response = await lineage_client.get(
                f"/api/v1/sects/{sect_id}/public-dossier"
            )
        assert lineage_response.status_code == 200
        assert lineage_response.json()["active_traditions"] == []
    finally:
        app.dependency_overrides.clear()
