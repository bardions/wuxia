"""Players can read the daily chronicle, journals and an agent's memories."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from types import SimpleNamespace

import pytest
from httpx import ASGITransport, AsyncClient

from wuxia.api import dependencies
from wuxia.application.auth_service import Principal
from wuxia.core.api_errors import ApiError
from wuxia.domain.agents.models import MemoryType
from wuxia.main import app

SECT = uuid.UUID(int=1)
AGENT = uuid.UUID(int=2)
NOW = datetime(2026, 9, 2, 12, tzinfo=UTC)


class _Rows:
    def __init__(self, rows) -> None:
        self._rows = rows

    def scalars(self):
        return self

    def all(self):
        return self._rows


class _Session:
    def __init__(self, chronicles=(), journals=(), memories=()) -> None:
        self._chronicles, self._journals, self._memories = chronicles, journals, memories
        self.statements: list[str] = []

    async def execute(self, statement):
        text = str(statement)
        self.statements.append(text)
        if "FROM agent_journals" in text:
            return _Rows(list(self._journals))
        if "FROM daily_chronicles" in text:
            return _Rows(list(self._chronicles))
        if "FROM memories" in text:
            return _Rows(list(self._memories))
        raise AssertionError(text)

    def add(self, *_):
        raise AssertionError("read endpoints must not write")


class _Auth:
    def __init__(self, owns: bool = True) -> None:
        self.owns = owns

    async def ensure_sect_owner(self, *, player_id, sect_id) -> None:
        if not self.owns:
            raise ApiError(code="AUTH_OWNERSHIP_VIOLATION", message="no", status=403)

    async def ensure_agent_owner(self, *, player_id, agent_id) -> None:
        if not self.owns:
            raise ApiError(code="AUTH_OWNERSHIP_VIOLATION", message="no", status=403)


async def _get(path: str, session: _Session, *, owns: bool = True):
    async def _session():
        yield session

    async def _principal() -> Principal:
        return Principal(
            user_id=uuid.uuid4(), player_id=uuid.uuid4(), session_id=uuid.uuid4(), jti=uuid.uuid4()
        )

    app.dependency_overrides[dependencies.get_session] = _session
    app.dependency_overrides[dependencies.get_current_principal] = _principal
    app.dependency_overrides[dependencies.get_auth_service] = lambda: _Auth(owns)
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(path)
    finally:
        app.dependency_overrides.clear()
    return response


def _chronicle(n: int, text: str, *, fallback: bool = False, mode: str = "llm"):
    return SimpleNamespace(
        id=uuid.UUID(int=100 + n),
        sect_id=SECT,
        simulation_date=date(2026, 9, n),
        narrative=text,
        generation_mode=mode,
        used_fallback=fallback,
        generated_at=NOW,
    )


def _journal(chronicle_n: int, agent: uuid.UUID, text: str, linked=None):
    return (
        SimpleNamespace(
            chronicle_id=uuid.UUID(int=100 + chronicle_n),
            agent_id=agent,
            entry_text=text,
            linked_event_id=linked,
        ),
        {AGENT: "Lin Mei"}.get(agent, "Han Zhen"),
    )


@pytest.mark.asyncio
async def test_daily_chronicles_carry_their_journals_and_flags() -> None:
    session = _Session(
        chronicles=[
            _chronicle(2, "Lin Mei was heard.", fallback=True, mode="deterministic_ungrounded"),
            _chronicle(1, "A quiet day."),
        ],
        journals=[
            _journal(2, AGENT, "I was heard.", uuid.UUID(int=7)),
            _journal(2, uuid.UUID(int=3), "I waited."),
        ],
    )
    response = await _get(f"/api/v1/daily-chronicles?sect_id={SECT}", session)
    assert response.status_code == 200
    first, second = response.json()
    assert first["narrative"] == "Lin Mei was heard." and first["used_fallback"] is True
    assert first["generation_mode"] == "deterministic_ungrounded"
    assert first["simulation_date"] == "2026-09-02"
    assert [(j["agent_name"], j["text"]) for j in first["journals"]] == [
        ("Lin Mei", "I was heard."),
        ("Han Zhen", "I waited."),
    ]
    assert first["journals"][0]["linked_event_id"] == str(uuid.UUID(int=7))
    assert second["journals"] == []
    assert all("prompt_tokens" not in c for c in (first, second))


@pytest.mark.asyncio
async def test_no_chronicles_means_an_empty_list_and_no_journal_query() -> None:
    session = _Session()
    response = await _get(f"/api/v1/daily-chronicles?sect_id={SECT}", session)
    assert response.status_code == 200 and response.json() == []
    assert not any("agent_journals" in s for s in session.statements)


@pytest.mark.asyncio
async def test_daily_chronicles_are_scoped_ordered_and_bounded() -> None:
    session = _Session(chronicles=[_chronicle(1, "x")])
    await _get(f"/api/v1/daily-chronicles?sect_id={SECT}&limit=3&offset=2", session)
    query = session.statements[0]
    assert "daily_chronicles.sect_id" in query
    assert "ORDER BY daily_chronicles.simulation_date DESC" in query
    assert "LIMIT" in query and "OFFSET" in query
    too_many = await _get(f"/api/v1/daily-chronicles?sect_id={SECT}&limit=999", _Session())
    assert too_many.status_code == 422
    missing = await _get("/api/v1/daily-chronicles", _Session())
    assert missing.status_code == 422


@pytest.mark.asyncio
async def test_other_players_cannot_read_a_sects_chronicles_or_an_agents_memories() -> None:
    chronicles = await _get(f"/api/v1/daily-chronicles?sect_id={SECT}", _Session(), owns=False)
    memories = await _get(f"/api/v1/agents/{AGENT}/memories", _Session(), owns=False)
    assert chronicles.status_code == 403 and memories.status_code == 403


def _memory(n: int, summary: str, importance: float):
    return SimpleNamespace(
        id=uuid.UUID(int=500 + n),
        agent_id=AGENT,
        summary=summary,
        memory_type=MemoryType.FRIENDSHIP,
        importance=importance,
        emotional_weight=0.6,
        event_id=uuid.UUID(int=9),
        created_at=NOW,
    )


@pytest.mark.asyncio
async def test_an_agents_memories_are_readable_with_their_source_event() -> None:
    session = _Session(memories=[_memory(1, "Lin Mei was heard privately.", 0.7)])
    response = await _get(f"/api/v1/agents/{AGENT}/memories?limit=5", session)
    assert response.status_code == 200
    (memory,) = response.json()
    assert memory["summary"] == "Lin Mei was heard privately."
    assert memory["memory_type"] == "friendship"
    assert memory["event_id"] == str(uuid.UUID(int=9))
    query = session.statements[0]
    assert "memories.agent_id" in query and "ORDER BY memories.importance DESC" in query
    assert "memories.id ASC" in query and "LIMIT" in query and "OFFSET" in query
    assert (await _get(f"/api/v1/agents/{AGENT}/memories?limit=0", _Session())).status_code == 422
    assert (await _get(f"/api/v1/agents/{AGENT}/memories?offset=-1", _Session())).status_code == 422
