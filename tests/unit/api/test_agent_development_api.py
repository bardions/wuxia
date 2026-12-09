from __future__ import annotations

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from httpx import ASGITransport, AsyncClient

from wuxia.api import dependencies
from wuxia.application.auth_service import Principal
from wuxia.core.api_errors import ApiError
from wuxia.main import app

AGENT_ID = uuid.UUID(int=3)
EVENT_ID = uuid.UUID(int=4)
NOW = datetime(2026, 12, 3, 12, tzinfo=UTC)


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
    ) -> None:
        self.state = state
        self.growth_records = list(growth_records)
        self.action_focus = action_focus
        self.event_focus = event_focus
        self.missing_source = missing_source
        self.statements: list[str] = []

    async def scalar(self, statement):
        self.statements.append(str(statement))
        return self.state

    async def execute(self, statement):
        self.statements.append(str(statement))
        assert "agent_attribute_growth_records" in str(statement)
        source_sect_id = uuid.UUID(int=5)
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
                    {"research_focus": self.event_focus}
                    if self.event_focus is not None
                    else {}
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
    assert response.headers["cache-control"] == "private, no-store"
    assert len(session.statements) == 1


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
