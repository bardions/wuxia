from __future__ import annotations

import uuid
from types import SimpleNamespace

import pytest

from wuxia.application.backend_services import SectActionService
from wuxia.core.config import settings
from wuxia.core.exceptions import DomainError
from wuxia.domain.agents.research_focus import ResearchFocus


class _IdempotencyRepository:
    def __init__(self, existing=None) -> None:
        self.existing = existing

    async def lock_player_scope(self, *, player_id):
        return None

    async def get(self, *, player_id, idempotency_key):
        return self.existing


class _SectRepository:
    async def get(self, *_args, **_kwargs):
        raise AssertionError("disabled focus must be rejected before sect mutation")


class _OwnedSectRepository:
    async def get(self, *_args, **_kwargs):
        return SimpleNamespace(player_id=uuid.UUID(int=2))


class _ReplayAfterLockRepository:
    def __init__(self, existing) -> None:
        self.existing = existing
        self.calls = 0

    async def lock_player_scope(self, *, player_id):
        return None

    async def get(self, *, player_id, idempotency_key):
        self.calls += 1
        return self.existing if self.calls == 2 else None


def _request_hash(focus: ResearchFocus | None) -> str:
    return SectActionService._request_hash(
        sect_id=uuid.UUID(int=1),
        action="research",
        sect_size=1,
        efficiency_bonus=0.0,
        target_agent_id=None,
        acting_agent_id=None,
        research_focus=focus,
        response_kind=None,
    )


def test_omitted_focus_preserves_existing_request_hash_and_focus_changes_hash() -> None:
    # This digest is the pre-Sprint-17 hash for this no-focus request.
    assert _request_hash(None) == "f830b0ce5583ae75e1797841e3f880e4917aa266fff9eff5642d85544d117e5a"
    assert _request_hash(ResearchFocus.ARCHIVE_RECORDS) != _request_hash(None)
    assert _request_hash(ResearchFocus.ARCHIVE_RECORDS) != _request_hash(
        ResearchFocus.NATURAL_OBSERVATION
    )


@pytest.mark.asyncio
async def test_exact_focused_replay_is_allowed_while_new_focus_is_disabled(monkeypatch) -> None:
    monkeypatch.setattr(settings, "research_focus_enabled", False)
    saved = SimpleNamespace(
        request_hash=_request_hash(ResearchFocus.ARCHIVE_RECORDS),
        response_payload={"action": "research", "research_focus": "archive_records"},
    )
    service = SectActionService(
        sect_repository=_SectRepository(),
        idempotency_repository=_IdempotencyRepository(saved),
    )

    result = await service.execute_action(
        player_id=uuid.UUID(int=2),
        sect_id=uuid.UUID(int=1),
        action="research",
        idempotency_key="research-focus-replay-1",
        research_focus=ResearchFocus.ARCHIVE_RECORDS,
    )

    assert result == saved.response_payload


@pytest.mark.asyncio
async def test_same_key_replay_is_rechecked_after_sect_lock(monkeypatch) -> None:
    monkeypatch.setattr(settings, "research_focus_enabled", True)
    saved = SimpleNamespace(
        request_hash=_request_hash(ResearchFocus.ARCHIVE_RECORDS),
        response_payload={"action": "research", "research_focus": "archive_records"},
    )
    idempotency_repository = _ReplayAfterLockRepository(saved)
    service = SectActionService(
        sect_repository=_OwnedSectRepository(),
        idempotency_repository=idempotency_repository,
    )

    result = await service.execute_action(
        player_id=uuid.UUID(int=2),
        sect_id=uuid.UUID(int=1),
        action="research",
        idempotency_key="research-focus-replay-2",
        research_focus=ResearchFocus.ARCHIVE_RECORDS,
    )

    assert result == saved.response_payload
    assert idempotency_repository.calls == 2


@pytest.mark.asyncio
async def test_new_focus_is_rejected_before_spending_when_disabled(monkeypatch) -> None:
    monkeypatch.setattr(settings, "research_focus_enabled", False)
    service = SectActionService(
        sect_repository=_SectRepository(),
        idempotency_repository=_IdempotencyRepository(),
    )

    with pytest.raises(DomainError, match="not currently enabled"):
        await service.execute_action(
            player_id=uuid.UUID(int=2),
            sect_id=uuid.UUID(int=1),
            action="research",
            idempotency_key="research-focus-new-1",
            research_focus=ResearchFocus.ARCHIVE_RECORDS,
        )
