from __future__ import annotations

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError

from wuxia.api import dependencies
from wuxia.api.schemas import AgentAttributeGrowthRead, AgentDevelopmentRead, AgentWisdomRead
from wuxia.application.auth_service import Principal
from wuxia.core.api_errors import ApiError
from wuxia.domain.agents.character_development import (
    DISCOVERY_EXPEDITION_RULESET_VERSION,
    DISCOVERY_RULESET_VERSION,
    PERCEPTION_ROUTE_DETECTION_RULESET_VERSION,
)
from wuxia.domain.agents.route_detection import active_site_hazard_fact
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.infrastructure.database.orm.agent_development import AgentAttributeStateORM
from wuxia.infrastructure.database.orm.expedition_submissions import ExpeditionSubmissionORM
from wuxia.infrastructure.database.orm.exploration_routes import (
    ExplorationRouteORM,
    RouteDetectionRecordORM,
)
from wuxia.infrastructure.database.orm.historical_sites import HistoricalSiteORM
from wuxia.infrastructure.database.orm.survival_retreat import SurvivalExposureORM
from wuxia.main import app

AGENT_ID = uuid.UUID(int=3)
EVENT_ID = uuid.UUID(int=4)
NOW = datetime(2026, 12, 3, 12, tzinfo=UTC)


@pytest.mark.parametrize(
    ("status", "value"),
    [("available", None), ("not_started", 5)],
)
def test_wisdom_schema_rejects_mismatched_status_and_value(status: str, value: int | None) -> None:
    with pytest.raises(ValidationError):
        AgentWisdomRead.model_validate({"status": status, "value": value})


@pytest.mark.parametrize(
    ("status", "value"),
    [("not_started", None), ("available", 0), ("available", 100)],
)
def test_wisdom_schema_accepts_consistent_status_and_value(status: str, value: int | None) -> None:
    wisdom = AgentWisdomRead.model_validate({"status": status, "value": value})
    assert (wisdom.status, wisdom.value) == (status, value)


@pytest.mark.parametrize(
    "fields",
    [
        {"value": -1},
        {"value": 101},
        {"value": True},
        {"max_value": 0},
        {"max_value": 101},
        {"strength": 5},
    ],
)
def test_wisdom_schema_rejects_invalid_bounds_and_unsupported_fields(
    fields: dict[str, object],
) -> None:
    with pytest.raises(ValidationError):
        AgentWisdomRead.model_validate({"status": "available", "value": 5, **fields})


def test_development_schema_rejects_unsupported_attributes() -> None:
    with pytest.raises(ValidationError):
        AgentDevelopmentRead.model_validate(
            {
                "wisdom": {"status": "not_started", "value": None},
                "discovery": {"status": "not_started", "value": None},
                "endurance": {"status": "available", "value": 5},
            }
        )


@pytest.mark.parametrize(
    "fields",
    [
        {"previous_value": -1},
        {"previous_value": 100, "gained_value": 1, "new_value": 101},
        {"gained_value": 0, "new_value": 0},
        {"gained_value": True},
        {"new_value": 6},
        {"ruleset_version": ""},
        {"attribute_key": "strength"},
    ],
)
def test_growth_schema_rejects_invalid_transitions_and_unsupported_fields(
    fields: dict[str, object],
) -> None:
    with pytest.raises(ValidationError):
        AgentAttributeGrowthRead.model_validate(
            {
                "previous_value": 0,
                "gained_value": 5,
                "new_value": 5,
                "source_event_id": EVENT_ID,
                "source_occurred_at": NOW,
                "ruleset_version": "wisdom_assigned_research_v1",
                **fields,
            }
        )


class _Rows:
    def __init__(self, rows=()) -> None:
        self._rows = list(rows)

    def scalars(self):
        return self

    def all(self):
        return self._rows


class _Session:
    def __init__(
        self,
        *,
        state=None,
        growth_records=(),
        action_focus: str | None = None,
        event_focus: str | None = None,
        missing_source: bool = False,
        discovery_state=None,
        discovery_growth_records=(),
        discovery_context=None,
        discovery_role=EventParticipantRole.WITNESS,
        exploration_state=None,
        exploration_growth_records=(),
        exploration_context=None,
        exploration_role=EventParticipantRole.WITNESS,
    ) -> None:
        self.state = state
        self.growth_records = list(growth_records)
        self.action_focus = action_focus
        self.event_focus = event_focus
        self.missing_source = missing_source
        self.discovery_state = discovery_state
        self.discovery_growth_records = list(discovery_growth_records)
        self.discovery_context = discovery_context
        self.discovery_role = discovery_role
        self.exploration_state = exploration_state
        self.exploration_growth_records = list(exploration_growth_records)
        self.exploration_context = exploration_context
        self.exploration_role = exploration_role
        self.statements: list[str] = []

    async def scalar(self, statement):
        self.statements.append(str(statement))
        return self.state

    async def execute(self, statement):
        self.statements.append(str(statement))
        assert "agent_attribute_growth_records" in str(statement)
        if "world_events" in str(statement) and "exploration_routes" not in str(statement):
            return _Rows()
        source_sect_id = uuid.UUID(int=5)
        if "exploration_routes" in str(statement):
            rows = []
            for record in self.exploration_growth_records:
                context = {
                    "system": "exploration_route_traversal",
                    "source": "authored_route_traversal",
                    "outcome": "completed",
                    "actual_traverser_ids": [str(AGENT_ID)],
                    "novel_traverser_ids": [str(AGENT_ID)],
                    "exploration_growth": [
                        {
                            "agent_id": str(AGENT_ID),
                            "previous_value": record.previous_value,
                            "gained_value": record.gained_value,
                            "new_value": record.new_value,
                        }
                    ],
                    "route_id": str(uuid.UUID(int=8)),
                    "route_version": 1,
                    "site_id": str(uuid.UUID(int=9)),
                    "site_source_event_id": str(uuid.UUID(int=10)),
                }
                if self.exploration_context is not None:
                    context.update(self.exploration_context)
                event = SimpleNamespace(
                    id=record.source_event_id,
                    sect_id=source_sect_id,
                    event_type=EventType.EXPLORATION,
                    context=context,
                )
                participant = SimpleNamespace(
                    event_id=record.source_event_id,
                    agent_id=AGENT_ID,
                    role=self.exploration_role,
                )
                familiarity = SimpleNamespace(
                    first_traversal_event_id=record.source_event_id,
                    route_version=1,
                )
                route = SimpleNamespace(
                    id=uuid.UUID(int=8),
                    sect_id=source_sect_id,
                    site_id=uuid.UUID(int=9),
                )
                site = SimpleNamespace(
                    id=uuid.UUID(int=9),
                    source_event_id=uuid.UUID(int=10),
                    origin_sect_id=source_sect_id,
                    visibility_scope="private",
                )
                source_event = SimpleNamespace(
                    event_id=uuid.UUID(int=10),
                    sect_id=source_sect_id,
                )
                rows.append(
                    (
                        source_sect_id,
                        self.exploration_state,
                        record,
                        event,
                        participant,
                        familiarity,
                        route,
                        site,
                        source_event,
                    )
                )
            if not rows:
                rows = [
                    (
                        source_sect_id,
                        self.exploration_state,
                        None,
                        None,
                        None,
                        None,
                        None,
                        None,
                        None,
                    )
                ]
            return _Rows(rows)
        if "event_participants" in str(statement):
            rows = []
            for record in self.discovery_growth_records:
                context = {
                    "source": "expedition_artifact_recovery",
                    "outcome": "successful_artifact_recovery",
                    "artifact_ids": [str(uuid.UUID(int=6))],
                    "recovery_contributor_agent_ids": [str(AGENT_ID)],
                    "power_sources": {str(AGENT_ID): {"combat_power": 200.0}},
                }
                if self.discovery_context is not None:
                    context.update(self.discovery_context)
                event = SimpleNamespace(
                    id=record.source_event_id,
                    sect_id=source_sect_id,
                    event_type=EventType.DISCOVERY,
                    context=context,
                )
                participant = SimpleNamespace(
                    event_id=record.source_event_id,
                    agent_id=AGENT_ID,
                    role=self.discovery_role,
                )
                rows.append((source_sect_id, self.discovery_state, record, event, participant))
            if not rows:
                rows = [(source_sect_id, self.discovery_state, None, None, None)]
            return _Rows(rows)
        rows = []
        for record in self.growth_records:
            action = SimpleNamespace(
                status="resolved",
                resolution_event_id=record.source_event_id,
                sect_id=source_sect_id,
                response_payload={
                    "action": "research",
                    "acting_agent_id": str(AGENT_ID),
                    **(
                        {"research_focus": self.action_focus}
                        if self.action_focus is not None
                        else {}
                    ),
                },
            )
            event = SimpleNamespace(
                sect_id=source_sect_id,
                context=(
                    {"research_focus": self.event_focus} if self.event_focus is not None else {}
                ),
            )
            if self.missing_source:
                action = None
            rows.append((self.state, record, action, event))
        if not rows:
            rows = [(self.state, None, None, None)]
        return _Rows(rows)

    def add(self, *_):
        raise AssertionError("development reads must not write")

    async def get(self, _model, identity):
        assert identity in {
            (AGENT_ID, "survival"),
            (AGENT_ID, "perception"),
            (AGENT_ID, "strength"),
        }
        return None


class _Auth:
    def __init__(self, *, owns: bool = True) -> None:
        self.owns = owns

    async def ensure_agent_owner(self, *, player_id, agent_id) -> None:
        if not self.owns:
            raise ApiError(
                code="AUTH_OWNERSHIP_VIOLATION",
                message="You do not own this agent.",
                status=403,
            )


async def _get_development(session: _Session, *, owns: bool = True):
    async def _session():
        yield session

    async def _principal() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=uuid.uuid4(),
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    app.dependency_overrides[dependencies.get_session] = _session
    app.dependency_overrides[dependencies.get_current_principal] = _principal
    app.dependency_overrides[dependencies.get_auth_service] = lambda: _Auth(owns=owns)
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            return await client.get(f"/api/v1/agents/{AGENT_ID}/development")
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_development_read_distinguishes_not_started_from_zero() -> None:
    session = _Session()

    response = await _get_development(session)

    assert response.status_code == 200
    assert response.json()["wisdom"] == {
        "status": "not_started",
        "value": None,
        "max_value": 100,
        "recent_changes": [],
        "history_truncated": False,
    }
    assert response.json()["discovery"]["status"] == "not_started"
    assert response.json()["discovery"]["value"] is None
    for attribute in ("perception", "strength"):
        assert response.json()[attribute]["status"] == "not_started"
        assert response.json()[attribute]["value"] is None
    assert response.headers["cache-control"] == "private, no-store"
    assert len(session.statements) == 5


class _AttributeSession(_Session):
    def __init__(self, attribute: str, ruleset: str = "physical_weighted_form_v3") -> None:
        super().__init__()
        self.attribute = attribute
        sect_id = uuid.UUID(int=5)
        self.attribute_state = SimpleNamespace(current_value=1)
        expected = {
            "agent_id": str(AGENT_ID),
            "previous_value": 0,
            "gained_value": 1,
            "new_value": 1,
        }
        self.growth = SimpleNamespace(
            **{key: expected[key] for key in ("previous_value", "gained_value", "new_value")},
            source_event_id=EVENT_ID,
            source_action_id=None,
            source_occurred_at=NOW,
            ruleset_version=ruleset
            if attribute == "strength"
            else PERCEPTION_ROUTE_DETECTION_RULESET_VERSION,
        )
        self.related = {}
        if attribute == "strength":
            result = {
                "id": str(uuid.UUID(int=20)),
                "event_id": str(EVENT_ID),
                "performer_agent_id": str(AGENT_ID),
                "challenge_id": "weighted_form_foundation",
                "ruleset_version": ruleset,
                "strength_snapshot": 0,
                "base_force": 50,
                "required_force": 50,
                "achieved_force": 50,
                "strength_effect": 0,
                "outcome": "success",
                "growth": expected,
            }
            if ruleset != "physical_weighted_form_v1":
                result.update(growth_qualified=True, growth_status="earned")
            self.run = SimpleNamespace(
                id=uuid.UUID(int=20),
                sect_id=sect_id,
                performer_agent_id=AGENT_ID,
                result=result,
                input_snapshot={"strength_snapshot": 0, "ruleset_version": ruleset},
            )
            context = {"system": "physical_challenge", **result}
        else:
            route_id, site_id, submission_id, source_id = [uuid.UUID(int=n) for n in range(21, 25)]
            site = SimpleNamespace(
                id=site_id,
                source_event_id=uuid.UUID(int=28),
                source_subject_id=uuid.UUID(int=25),
                region_id=uuid.UUID(int=26),
                visibility_scope="private",
            )
            self.source = SimpleNamespace(
                event_id=source_id,
                kind="historical_site.hazard_recorded",
                sect_id=sect_id,
                payload={
                    "site_hazard_facts": {
                        "site_id": str(site_id),
                        "subject_id": str(site.source_subject_id),
                        "region_id": str(site.region_id),
                        "origin_sect_id": str(sect_id),
                        "visibility_scope": "private",
                        "hazard_type": "unstable_passage",
                        "active": True,
                        "public_exposure": False,
                        "perception_difficulty": 0,
                    }
                },
            )
            fact = active_site_hazard_fact(
                source_event_id=source_id,
                source_event_kind=self.source.kind,
                source_sect_id=sect_id,
                source_payload=self.source.payload,
                sect_id=sect_id,
                site_id=site_id,
                subject_id=site.source_subject_id,
                region_id=site.region_id,
                visibility_scope="private",
            )
            fact_id = uuid.UUID(int=27)
            context = {
                "system": "exploration_route_traversal",
                "source": "authored_route_traversal",
                "outcome": "completed",
                "route_id": str(route_id),
                "site_id": str(site_id),
                "site_source_event_id": str(site.source_event_id),
                "submission_id": str(submission_id),
                "actual_traverser_ids": [str(AGENT_ID)],
                "route_detection": {
                    "status": "detected",
                    "detector_agent_id": str(AGENT_ID),
                    "perception_growth": expected,
                    "perception_snapshot": 0,
                    "perception_state": "missing",
                    "detection_kind": "hazard",
                    "detection_fact_id": str(fact_id),
                    "detection_threshold": 0,
                    "detection_fact": fact,
                },
            }
            self.related = {
                ExplorationRouteORM: SimpleNamespace(
                    id=route_id,
                    sect_id=sect_id,
                    site_id=site_id,
                    detection_fact_id=fact_id,
                    detection_kind="hazard",
                    detection_threshold=0,
                    detection_fact=fact,
                ),
                RouteDetectionRecordORM: SimpleNamespace(
                    detector_agent_id=AGENT_ID,
                    first_detection_event_id=EVENT_ID,
                    detection_fact_id=fact_id,
                    detection_kind="hazard",
                ),
                ExpeditionSubmissionORM: SimpleNamespace(
                    sect_id=sect_id,
                    site_id=site_id,
                    route_id=route_id,
                    traversal_event_id=EVENT_ID,
                    leader_agent_id=AGENT_ID,
                    detector_agent_id=AGENT_ID,
                ),
                HistoricalSiteORM: site,
            }
        self.event = SimpleNamespace(
            id=EVENT_ID,
            sect_id=sect_id,
            context=context,
            occurred_at=NOW,
            event_type=EventType.TRAINING if attribute == "strength" else EventType.EXPLORATION,
        )
        self.canonical = SimpleNamespace(
            event_id=EVENT_ID,
            sect_id=sect_id,
            stream_id=sect_id,
            actor_id=AGENT_ID,
            kind="training.physical_challenge.resolved"
            if attribute == "strength"
            else "exploration",
            payload=context,
            occurred_at=NOW,
        )
        self.participant = SimpleNamespace(
            agent_id=AGENT_ID,
            event_id=EVENT_ID,
            role=EventParticipantRole.INITIATOR
            if attribute == "strength"
            else EventParticipantRole.TRAVERSER,
        )
        self.attribute_rows: list[
            tuple[SimpleNamespace, SimpleNamespace, SimpleNamespace | None, SimpleNamespace | None]
        ] = [(self.growth, self.event, self.canonical, self.participant)]

    async def execute(self, statement: Any) -> _Rows:
        if "world_events" in str(statement) and "exploration_routes" not in str(statement):
            if f"'{self.attribute}'" in str(
                statement.compile(compile_kwargs={"literal_binds": True})
            ):
                return _Rows(self.attribute_rows)
            return _Rows()
        return await super().execute(statement)  # type: ignore[no-untyped-call]

    async def scalar(self, statement: Any) -> Any:
        if "physical_challenge_runs" in str(statement):
            return self.run
        if "world_events" in str(statement):
            return self.source
        return await super().scalar(statement)  # type: ignore[no-untyped-call]

    async def get(self, model: Any, identity: Any) -> Any:
        if model is AgentAttributeStateORM:
            return self.attribute_state if identity == (AGENT_ID, self.attribute) else None
        return self.related.get(model)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "ruleset",
    ["physical_weighted_form_v1", "physical_weighted_form_v2", "physical_weighted_form_v3"],
)
async def test_strength_development_accepts_committed_versioned_growth(ruleset: str) -> None:
    response = await _get_development(_AttributeSession("strength", ruleset))
    assert response.status_code == 200, response.text
    read = response.json()["strength"]
    assert read["value"] == 1
    assert read["recent_changes"][0]["source_event_id"] == str(EVENT_ID)
    assert read["recent_changes"][0]["ruleset_version"] == ruleset


@pytest.mark.asyncio
async def test_perception_development_requires_confirmed_source_backed_detection() -> None:
    session = _AttributeSession("perception")
    leader_id = uuid.UUID(int=29)
    session.related[ExpeditionSubmissionORM].leader_agent_id = leader_id
    session.canonical.actor_id = leader_id
    session.canonical.payload["actual_traverser_ids"].append(str(leader_id))
    response = await _get_development(session)
    assert response.status_code == 200, response.text
    read = response.json()["perception"]
    assert read["value"] == 1
    assert read["recent_changes"][0]["source_event_id"] == str(EVENT_ID)
    assert "source_facts" not in response.text


@pytest.mark.asyncio
async def test_perception_development_preserves_content_free_legacy_detection() -> None:
    session = _AttributeSession("perception")
    del session.canonical.payload["route_detection"]["detection_fact"]
    session.related[ExplorationRouteORM].detection_fact = None
    response = await _get_development(session)
    assert response.status_code == 200, response.text
    assert response.json()["perception"]["value"] == 1
    assert "detection_fact" not in response.text


def _pause_detection(session: _AttributeSession) -> None:
    context = session.canonical.payload
    exposure_id = uuid.UUID(int=30)
    roster = [str(AGENT_ID)]
    context.update(
        outcome="awaiting_response",
        actual_traverser_ids=[],
        blockers=["hazard_response_required"],
        survival_exposure={
            "id": str(exposure_id),
            "state": "active",
            "roster": roster,
            "hazard_source_event_id": str(session.source.event_id),
        },
    )
    session.participant.role = EventParticipantRole.WITNESS
    session.related[SurvivalExposureORM] = SimpleNamespace(
        id=exposure_id,
        sect_id=session.canonical.sect_id,
        submission_id=uuid.UUID(context["submission_id"]),
        state="withdrawn",
        hazard_source_event_id=session.source.event_id,
        input_snapshot={
            "roster": list(roster),
            "hazard_fact": context["route_detection"]["detection_fact"],
        },
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("invalid", [None, "roster", "participant", "exposure_owner", "source"])
async def test_perception_development_validates_paused_detection_provenance(
    invalid: str | None,
) -> None:
    session = _AttributeSession("perception")
    _pause_detection(session)
    exposure = session.related[SurvivalExposureORM]
    if invalid == "roster":
        exposure.input_snapshot["roster"] = [str(uuid.uuid4())]
    elif invalid == "participant":
        session.participant.role = EventParticipantRole.TRAVERSER
    elif invalid == "exposure_owner":
        exposure.sect_id = uuid.uuid4()
    elif invalid == "source":
        exposure.hazard_source_event_id = uuid.uuid4()
    response = await _get_development(session)
    assert response.status_code == (500 if invalid else 200), response.text
    if invalid is None:
        assert response.json()["perception"]["value"] == 1
        assert response.json()["exploration"]["status"] == "not_started"
        assert session.canonical.payload["actual_traverser_ids"] == []


@pytest.mark.asyncio
async def test_legacy_paused_detection_without_participant_uses_canonical_attribution() -> None:
    session = _AttributeSession("perception")
    _pause_detection(session)
    session.attribute_rows = [(session.growth, session.event, session.canonical, None)]
    response = await _get_development(session)
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["perception"]["value"] == 1
    assert result["perception"]["recent_changes"][0]["source_event_id"] == str(EVENT_ID)
    assert result["exploration"]["status"] == "not_started"
    assert result["wisdom"]["status"] == "not_started"


@pytest.mark.asyncio
@pytest.mark.parametrize("attribute", ["perception", "strength"])
@pytest.mark.parametrize("invalid", ["canonical", "participant", "state", "outcome", "source"])
async def test_new_development_rejects_invalid_provenance(attribute: str, invalid: str) -> None:
    session = _AttributeSession(attribute)
    if invalid == "canonical":
        session.attribute_rows = [(session.growth, session.event, None, session.participant)]
    elif invalid == "participant":
        session.participant.agent_id = uuid.uuid4()
    elif invalid == "state":
        session.attribute_state.current_value = 2
    elif invalid == "outcome":
        if attribute == "perception":
            session.canonical.payload["route_detection"]["status"] = "missed"
        else:
            session.canonical.payload["outcome"] = "failure"
    elif attribute == "perception":
        session.source.payload["site_hazard_facts"]["active"] = False
    else:
        session.canonical.actor_id = uuid.uuid4()
    response = await _get_development(session)
    assert response.status_code == 500, response.text
    assert response.json()["error"]["code"] == (
        "AGENT_DEVELOPMENT_PROJECTION_INCONSISTENT"
        if invalid == "state"
        else "AGENT_DEVELOPMENT_SOURCE_INCONSISTENT"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("attribute", ["perception", "strength"])
async def test_new_development_does_not_expose_seeded_state_without_history(attribute: str) -> None:
    session = _AttributeSession(attribute)
    session.attribute_rows = []
    response = await _get_development(session)
    assert response.status_code == 200, response.text
    assert response.json()[attribute]["status"] == "not_started"
    assert response.json()[attribute]["value"] is None


@pytest.mark.asyncio
async def test_development_read_returns_current_value_and_event_provenance() -> None:
    session = _Session(
        state=SimpleNamespace(current_value=5),
        growth_records=[
            SimpleNamespace(
                previous_value=0,
                gained_value=5,
                new_value=5,
                source_event_id=EVENT_ID,
                source_occurred_at=NOW,
                ruleset_version="wisdom_assigned_research_v1",
            )
        ],
    )

    response = await _get_development(session)

    assert response.status_code == 200
    wisdom = response.json()["wisdom"]
    assert wisdom["status"] == "available"
    assert wisdom["value"] == 5
    assert wisdom["recent_changes"][0]["source_event_id"] == str(EVENT_ID)
    assert wisdom["recent_changes"][0]["research_focus"] is None


@pytest.mark.asyncio
async def test_development_read_returns_source_linked_discovery_growth() -> None:
    discovery_event_id = uuid.UUID(int=7)
    session = _Session(
        discovery_state=SimpleNamespace(current_value=1),
        discovery_growth_records=[
            SimpleNamespace(
                previous_value=0,
                gained_value=1,
                new_value=1,
                source_event_id=discovery_event_id,
                source_occurred_at=NOW,
                ruleset_version="discovery_artifact_recovery_v1",
                source_action_id=None,
            )
        ],
    )

    response = await _get_development(session)

    assert response.status_code == 200
    discovery = response.json()["discovery"]
    assert discovery["status"] == "available"
    assert discovery["value"] == 1
    assert discovery["recent_changes"][0]["source_event_id"] == str(discovery_event_id)


@pytest.mark.asyncio
async def test_development_read_accepts_designated_investigator_growth_provenance() -> None:
    discovery_event_id = uuid.UUID(int=9)
    session = _Session(
        discovery_state=SimpleNamespace(current_value=1),
        discovery_growth_records=[
            SimpleNamespace(
                previous_value=0,
                gained_value=1,
                new_value=1,
                source_event_id=discovery_event_id,
                source_occurred_at=NOW,
                ruleset_version=DISCOVERY_RULESET_VERSION,
                source_action_id=None,
            )
        ],
        discovery_context={
            "recovery_agent_id": str(AGENT_ID),
            "recovery_contributor_agent_ids": [str(AGENT_ID)],
            "recovery_investigation": {
                "agent_id": str(AGENT_ID),
                "status": "completed",
                "evidence_artifact_ids": [str(uuid.UUID(int=6))],
            },
            "discovery_input_value": 0,
            "discovery_ruleset_version": DISCOVERY_EXPEDITION_RULESET_VERSION,
        },
        discovery_role=EventParticipantRole.INITIATOR,
    )

    response = await _get_development(session)

    assert response.status_code == 200
    discovery = response.json()["discovery"]
    assert discovery["status"] == "available"
    assert discovery["recent_changes"][0]["ruleset_version"] == DISCOVERY_RULESET_VERSION


@pytest.mark.asyncio
async def test_development_read_rejects_unresolved_investigation_provenance() -> None:
    event_id = uuid.UUID(int=10)
    session = _Session(
        discovery_state=SimpleNamespace(current_value=1),
        discovery_growth_records=[
            SimpleNamespace(
                previous_value=0,
                gained_value=1,
                new_value=1,
                source_event_id=event_id,
                source_occurred_at=NOW,
                ruleset_version=DISCOVERY_RULESET_VERSION,
                source_action_id=None,
            )
        ],
        discovery_context={
            "recovery_agent_id": str(AGENT_ID),
            "recovery_contributor_agent_ids": [str(AGENT_ID)],
            "recovery_investigation": {
                "agent_id": str(AGENT_ID),
                "status": "assigned",
                "evidence_artifact_ids": [str(uuid.UUID(int=6))],
            },
            "discovery_input_value": 0,
            "discovery_ruleset_version": DISCOVERY_EXPEDITION_RULESET_VERSION,
        },
        discovery_role=EventParticipantRole.INITIATOR,
    )

    response = await _get_development(session)

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "AGENT_DEVELOPMENT_SOURCE_INCONSISTENT"


@pytest.mark.asyncio
async def test_development_read_rejects_noncanonical_discovery_growth_rule() -> None:
    event_id = uuid.UUID(int=8)
    session = _Session(
        discovery_state=SimpleNamespace(current_value=2),
        discovery_growth_records=[
            SimpleNamespace(
                previous_value=0,
                gained_value=2,
                new_value=2,
                source_event_id=event_id,
                source_occurred_at=NOW,
                ruleset_version="discovery_artifact_recovery_v1",
                source_action_id=None,
            )
        ],
    )

    response = await _get_development(session)

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "AGENT_DEVELOPMENT_SOURCE_INCONSISTENT"


@pytest.mark.asyncio
async def test_development_read_returns_matching_declared_research_focus() -> None:
    session = _Session(
        state=SimpleNamespace(current_value=5),
        growth_records=[
            SimpleNamespace(
                previous_value=0,
                gained_value=5,
                new_value=5,
                source_event_id=EVENT_ID,
                source_occurred_at=NOW,
                ruleset_version="wisdom_assigned_research_v1",
            )
        ],
        action_focus="archive_records",
        event_focus="archive_records",
    )

    response = await _get_development(session)

    assert response.status_code == 200
    assert response.json()["wisdom"]["recent_changes"][0]["research_focus"] == "archive_records"


@pytest.mark.asyncio
async def test_development_read_rejects_mismatched_action_and_event_focus() -> None:
    session = _Session(
        state=SimpleNamespace(current_value=5),
        growth_records=[
            SimpleNamespace(
                previous_value=0,
                gained_value=5,
                new_value=5,
                source_event_id=EVENT_ID,
                source_occurred_at=NOW,
                ruleset_version="wisdom_assigned_research_v1",
            )
        ],
        action_focus="archive_records",
        event_focus="natural_observation",
    )

    response = await _get_development(session)

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "AGENT_DEVELOPMENT_SOURCE_INCONSISTENT"


@pytest.mark.asyncio
async def test_development_read_rejects_missing_growth_source() -> None:
    session = _Session(
        state=SimpleNamespace(current_value=5),
        growth_records=[
            SimpleNamespace(
                previous_value=0,
                gained_value=5,
                new_value=5,
                source_event_id=EVENT_ID,
                source_occurred_at=NOW,
                ruleset_version="wisdom_assigned_research_v1",
            )
        ],
        missing_source=True,
    )

    response = await _get_development(session)

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "AGENT_DEVELOPMENT_SOURCE_INCONSISTENT"


@pytest.mark.asyncio
async def test_development_read_rejects_non_owner_before_reading_growth() -> None:
    session = _Session()

    response = await _get_development(session, owns=False)

    assert response.status_code == 403
    assert session.statements == []


@pytest.mark.asyncio
async def test_development_read_rejects_persisted_projection_mismatch() -> None:
    session = _Session(
        state=SimpleNamespace(current_value=7),
        growth_records=[
            SimpleNamespace(
                previous_value=0,
                gained_value=5,
                new_value=5,
                source_event_id=EVENT_ID,
                source_occurred_at=NOW,
                ruleset_version="wisdom_assigned_research_v1",
            )
        ],
    )

    response = await _get_development(session)

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "AGENT_DEVELOPMENT_PROJECTION_INCONSISTENT"


@pytest.mark.asyncio
async def test_development_read_returns_source_linked_exploration_growth() -> None:
    record = SimpleNamespace(
        previous_value=0,
        gained_value=1,
        new_value=1,
        source_action_id=None,
        source_event_id=EVENT_ID,
        source_occurred_at=NOW,
        ruleset_version="exploration_route_traversal_v1",
    )
    session = _Session(
        exploration_state=SimpleNamespace(current_value=1),
        exploration_growth_records=[record],
        exploration_role=EventParticipantRole.TRAVERSER,
    )

    response = await _get_development(session)

    assert response.status_code == 200
    exploration = response.json()["exploration"]
    assert exploration["status"] == "available"
    assert exploration["value"] == 1
    assert exploration["recent_changes"][0]["source_event_id"] == str(EVENT_ID)


@pytest.mark.asyncio
async def test_development_read_rejects_malformed_exploration_participant_ids() -> None:
    record = SimpleNamespace(
        previous_value=0,
        gained_value=1,
        new_value=1,
        source_action_id=None,
        source_event_id=EVENT_ID,
        source_occurred_at=NOW,
        ruleset_version="exploration_route_traversal_v1",
    )
    session = _Session(
        exploration_state=SimpleNamespace(current_value=1),
        exploration_growth_records=[record],
        exploration_role=EventParticipantRole.TRAVERSER,
        exploration_context={"actual_traverser_ids": [{"malformed": True}]},
    )

    response = await _get_development(session)

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "AGENT_DEVELOPMENT_SOURCE_INCONSISTENT"
