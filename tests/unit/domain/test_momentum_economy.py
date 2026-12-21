from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace

import pytest

from wuxia.application.backend_services import SectActionService
from wuxia.core.exceptions import (
    DomainError,
    InsufficientMomentumError,
    RequestIdempotencyConflictError,
)
from wuxia.domain.momentum.models import (
    MomentumAction,
    calculate_daily_momentum,
    calculate_momentum_cost,
    clamp_momentum,
)
from wuxia.domain.sect.models import SectTier


def test_daily_momentum_generation_caps_at_100_percent() -> None:
    generated = calculate_daily_momentum(
        activity_value=1000.0, activity_weight=2.0, sect_efficiency=0.0
    )
    assert 0.0 <= generated <= 100.0
    assert generated == 100.0


def test_daily_momentum_generation_scales_with_activity() -> None:
    low = calculate_daily_momentum(activity_value=10.0, activity_weight=1.0, sect_efficiency=0.0)
    high = calculate_daily_momentum(activity_value=100.0, activity_weight=1.0, sect_efficiency=0.0)
    assert low < high
    assert 0.0 < low < 100.0
    assert 0.0 < high <= 100.0


def test_action_costs_match_alpha_examples() -> None:
    assert calculate_momentum_cost(MomentumAction.TRAIN_DISCIPLE, sect_size=1) == 10.0
    assert calculate_momentum_cost(MomentumAction.EXPEDITION, sect_size=1) == 15.0
    assert calculate_momentum_cost(MomentumAction.SPLIT_EXPEDITION, sect_size=1) == 18.0
    assert calculate_momentum_cost(MomentumAction.GROUPED_EXPEDITION, sect_size=1) == 12.0
    assert calculate_momentum_cost(MomentumAction.PRESTIGE_CONTEST, sect_size=1) == 22.0
    assert calculate_momentum_cost(MomentumAction.RESEARCH, sect_size=1) == 20.0


def test_costs_scale_with_sect_size_and_efficiency() -> None:
    base = calculate_momentum_cost(MomentumAction.TRAIN_DISCIPLE, sect_size=4)
    reduced = calculate_momentum_cost(
        MomentumAction.TRAIN_DISCIPLE,
        sect_size=4,
        efficiency_bonus=0.15,
    )
    assert base > 10.0
    assert reduced < base
    assert 0.0 <= reduced <= 100.0


def test_clamp_momentum_prevents_inflation() -> None:
    assert clamp_momentum(150.0) == 100.0
    assert clamp_momentum(-5.0) == 0.0
    assert clamp_momentum(42.5) == 42.5


def test_sect_action_service_spends_momentum_without_touching_qi() -> None:
    sect_id = uuid.uuid4()
    player_id = uuid.uuid4()

    async def fake_get(sect_id_arg, for_update=False):
        return SimpleNamespace(
            id=sect_id,
            player_id=player_id,
            name="Test Sect",
            tier=SectTier.MORTAL,
            qi_current=456.0,
            qi_lifetime_total=789.0,
            qi_last_updated=None,
            created_at=None,
            momentum_current=50.0,
            momentum_cap=100.0,
            momentum_last_updated=None,
        )

    async def fake_flush() -> None:
        return None

    repo = SimpleNamespace(
        get=fake_get,
        flush=fake_flush,
    )

    service = SectActionService(sect_repository=repo)
    result = asyncio.run(
        service.execute_action(
            player_id=player_id,
            sect_id=sect_id,
            action=MomentumAction.TRAIN_DISCIPLE,
            sect_size=1,
            efficiency_bonus=0.0,
        )
    )

    assert result["cost"] == 10.0
    assert result["momentum_after"] == 40.0
    assert result["qi_current"] == 456.0
    assert result["momentum_current"] == 40.0


def test_sect_action_service_rejects_underfunded_momentum() -> None:
    sect_id = uuid.uuid4()
    player_id = uuid.uuid4()

    async def fake_get(sect_id_arg, for_update=False):
        return SimpleNamespace(
            id=sect_id,
            player_id=player_id,
            name="Test Sect",
            tier=SectTier.MORTAL,
            qi_current=10.0,
            qi_lifetime_total=10.0,
            qi_last_updated=None,
            created_at=None,
            momentum_current=5.0,
            momentum_cap=100.0,
            momentum_last_updated=None,
        )

    async def fake_flush() -> None:
        return None

    repo = SimpleNamespace(
        get=fake_get,
        flush=fake_flush,
    )

    service = SectActionService(sect_repository=repo)
    with pytest.raises(InsufficientMomentumError):
        asyncio.run(
            service.execute_action(
                player_id=player_id,
                sect_id=sect_id,
                action=MomentumAction.EXPEDITION,
                sect_size=1,
                efficiency_bonus=0.0,
            )
        )


def test_sect_action_preview_is_read_only_and_matches_server_owned_commit_quote() -> None:
    sect_id = uuid.uuid4()
    player_id = uuid.uuid4()
    sect = SimpleNamespace(
        id=sect_id,
        player_id=player_id,
        name="Preview Sect",
        tier=SectTier.MORTAL,
        qi_current=0.0,
        qi_lifetime_total=0.0,
        qi_last_updated=None,
        created_at=datetime.now(tz=UTC) - timedelta(days=1),
        momentum_current=72.0,
        momentum_cap=100.0,
        momentum_last_updated=None,
    )
    flush_count = 0

    async def fake_get(sect_id_arg, for_update=False):
        assert sect_id_arg == sect_id
        return sect

    async def fake_flush() -> None:
        nonlocal flush_count
        flush_count += 1

    service = SectActionService(
        sect_repository=SimpleNamespace(get=fake_get, flush=fake_flush),
    )
    preview_started_at = datetime.now(tz=UTC)
    preview = asyncio.run(
        service.preview_action(
            player_id=player_id,
            sect_id=sect_id,
            action=MomentumAction.TRAIN_DISCIPLE,
            sect_size=5,
            efficiency_bonus=0.35,
        )
    )
    assert flush_count == 0
    assert sect.momentum_current == 72.0
    assert preview["cost"] == 10.0
    assert preview["momentum_after"] == 62.0
    assert preview["can_execute"] is True
    assert preview["timing_era"] == "early_sect"
    assert preview_started_at + timedelta(minutes=15) <= preview["estimated_return_at"]

    committed = asyncio.run(
        service.execute_action(
            player_id=player_id,
            sect_id=sect_id,
            action=MomentumAction.TRAIN_DISCIPLE,
            sect_size=5,
            efficiency_bonus=0.35,
        )
    )
    assert committed["cost"] == preview["cost"]
    assert committed["timing_era"] == preview["timing_era"]
    assert preview["estimated_return_at"] <= committed["expected_return_at"]
    assert committed["expected_return_at"] <= preview["estimated_return_at"] + timedelta(seconds=2)
    assert flush_count == 1


def test_sect_action_preview_reports_insufficient_momentum_without_projected_balance() -> None:
    sect_id = uuid.uuid4()
    player_id = uuid.uuid4()

    async def fake_get(sect_id_arg, for_update=False):
        return SimpleNamespace(
            id=sect_id,
            player_id=player_id,
            created_at=None,
            momentum_current=5.0,
        )

    service = SectActionService(
        sect_repository=SimpleNamespace(get=fake_get, flush=lambda: None),
    )
    preview = asyncio.run(
        service.preview_action(
            player_id=player_id,
            sect_id=sect_id,
            action=MomentumAction.EXPEDITION,
        )
    )

    assert preview["can_execute"] is False
    assert preview["blocking_reason"] == "Insufficient Momentum."
    assert preview["momentum_after"] is None


@pytest.mark.parametrize(
    "action",
    [
        MomentumAction.ELITE_TRAINING,
        MomentumAction.MAJOR_EXPEDITION,
        MomentumAction.SECT_PROJECT,
    ],
)
def test_reserved_momentum_actions_are_not_previewable_or_executable(
    action: MomentumAction,
) -> None:
    sect_id = uuid.uuid4()
    player_id = uuid.uuid4()
    sect = SimpleNamespace(
        id=sect_id,
        player_id=player_id,
        name="Reserved Action Sect",
        tier=SectTier.MORTAL,
        qi_current=0.0,
        qi_lifetime_total=0.0,
        qi_last_updated=None,
        created_at=None,
        momentum_current=100.0,
        momentum_cap=100.0,
        momentum_last_updated=None,
    )
    flush_count = 0

    async def fake_get(sect_id_arg, for_update=False):
        assert sect_id_arg == sect_id
        return sect

    async def fake_flush() -> None:
        nonlocal flush_count
        flush_count += 1

    service = SectActionService(
        sect_repository=SimpleNamespace(get=fake_get, flush=fake_flush),
    )

    with pytest.raises(DomainError, match="Unsupported sect action"):
        asyncio.run(
            service.preview_action(
                player_id=player_id,
                sect_id=sect_id,
                action=action,
            )
        )
    with pytest.raises(DomainError, match="Unsupported sect action"):
        asyncio.run(
            service.execute_action(
                player_id=player_id,
                sect_id=sect_id,
                action=action,
            )
        )

    assert sect.momentum_current == 100.0
    assert flush_count == 0


def test_sect_action_service_replays_same_idempotency_key_without_double_spend() -> None:
    sect_id = uuid.uuid4()
    player_id = uuid.uuid4()
    target_agent_id = uuid.uuid4()
    elder_id = uuid.uuid4()
    sect_row = SimpleNamespace(
        id=sect_id,
        player_id=player_id,
        name="Replay Sect",
        tier=SectTier.MORTAL,
        qi_current=200.0,
        qi_lifetime_total=500.0,
        qi_last_updated=None,
        created_at=None,
        momentum_current=80.0,
        momentum_cap=100.0,
        momentum_last_updated=None,
    )
    target_agent = SimpleNamespace(id=target_agent_id, name="Mei")
    elder = SimpleNamespace(id=elder_id, name="Elder Ren")
    existing_events = [
        SimpleNamespace(context={"system": "founding_era", "resolution_mode": "immediate"})
        for _ in range(4)
    ]
    event_contexts = []
    founding_scenes = []
    relationship_interactions = []
    training_event_id = uuid.uuid4()
    relationship_event_id = uuid.uuid4()

    async def fake_get(sect_id_arg, for_update=False):
        assert sect_id_arg == sect_id
        return sect_row

    async def fake_flush() -> None:
        return None

    class _AgentRepo:
        async def get_in_sect(self, *, agent_id: uuid.UUID, sect_id: uuid.UUID):
            return target_agent if agent_id == target_agent_id else None

        async def get_first_elder_in_sect(self, *, sect_id: uuid.UUID):
            return elder

    class _EventRepo:
        async def founding_simulation_date(self, *, sect_id: uuid.UUID):
            return date(2026, 1, 1)

        async def completed_founding_response_count(
            self, *, player_id: uuid.UUID, sect_id: uuid.UUID
        ) -> int:
            return sum(
                event.context.get("system") == "founding_era"
                and event.context.get("resolution_mode") == "immediate"
                for event in existing_events
            )

        async def list(
            self, *, player_id: uuid.UUID, sect_id: uuid.UUID | None, limit: int, offset: int
        ):
            return existing_events

        async def create_training_event(
            self,
            *,
            sect_id: uuid.UUID,
            agent_id: uuid.UUID,
            context: dict,
            severity: float,
            occurred_at,
            simulation_date,
        ):
            event_contexts.append(context)
            return SimpleNamespace(id=training_event_id)

        async def create_founding_scene(self, **kwargs):
            founding_scenes.append(kwargs)
            return SimpleNamespace(id=uuid.uuid4())

    class _RelationshipService:
        async def apply_interaction(self, **kwargs):
            relationship_interactions.append(kwargs)
            return SimpleNamespace(event_id=relationship_event_id)

    class _IdempotencyRepo:
        def __init__(self) -> None:
            self._records: dict[tuple[uuid.UUID, str], SimpleNamespace] = {}

        async def lock_player_scope(self, *, player_id: uuid.UUID) -> None:
            return None

        async def get(self, *, player_id: uuid.UUID, idempotency_key: str):
            return self._records.get((player_id, idempotency_key))

        async def create(
            self,
            *,
            player_id: uuid.UUID,
            sect_id: uuid.UUID,
            idempotency_key: str,
            request_hash: str,
            response_payload: dict,
            status: str = "committed",
            timing_era: str = "developing_sect",
            expected_return_at: datetime | None = None,
            completed_at: datetime | None = None,
            resolution_event_id: uuid.UUID | None = None,
        ):
            record = SimpleNamespace(
                player_id=player_id,
                sect_id=sect_id,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                response_payload=response_payload,
                status=status,
                timing_era=timing_era,
                expected_return_at=expected_return_at,
                completed_at=completed_at,
                resolution_event_id=resolution_event_id,
            )
            self._records[(player_id, idempotency_key)] = record
            return record

    repo = SimpleNamespace(get=fake_get, flush=fake_flush)
    idempotency_repo = _IdempotencyRepo()
    service = SectActionService(
        sect_repository=repo,
        agent_repository=_AgentRepo(),
        event_repository=_EventRepo(),
        relationship_service=_RelationshipService(),
        idempotency_repository=idempotency_repo,
    )

    first = asyncio.run(
        service.execute_action(
            player_id=player_id,
            sect_id=sect_id,
            action=MomentumAction.TRAIN_DISCIPLE,
            idempotency_key="decide-001",
            sect_size=1,
            efficiency_bonus=0.0,
            target_agent_id=target_agent_id,
            response_kind="invite_them_to_speak",
        )
    )
    momentum_after_first = sect_row.momentum_current

    second = asyncio.run(
        service.execute_action(
            player_id=player_id,
            sect_id=sect_id,
            action=MomentumAction.TRAIN_DISCIPLE,
            idempotency_key="decide-001",
            sect_size=1,
            efficiency_bonus=0.0,
            target_agent_id=target_agent_id,
            response_kind="invite_them_to_speak",
        )
    )

    assert first["cost"] == 10.0
    assert first["momentum_after"] == 70.0
    assert second["action"] == first["action"]
    assert second["cost"] == first["cost"]
    assert second["momentum_before"] == first["momentum_before"]
    assert second["momentum_after"] == first["momentum_after"]
    assert second["consequence"] == first["consequence"]
    assert "Mei answered before the circle" in str(second["consequence"])
    assert second["event_id"] == str(training_event_id)
    assert second["relationship_event_id"] == str(relationship_event_id)
    assert len(event_contexts) == 1
    assert event_contexts[0]["chapter"] == 5
    assert event_contexts[0]["response_kind"] == "invite_them_to_speak"
    assert len(founding_scenes) == 1
    assert len(relationship_interactions) == 1
    assert momentum_after_first == 70.0
    assert sect_row.momentum_current == 70.0


def test_sect_action_service_rejects_idempotency_key_reuse_with_changed_payload() -> None:
    sect_id = uuid.uuid4()
    player_id = uuid.uuid4()
    sect_row = SimpleNamespace(
        id=sect_id,
        player_id=player_id,
        name="Replay Sect",
        tier=SectTier.MORTAL,
        qi_current=200.0,
        qi_lifetime_total=500.0,
        qi_last_updated=None,
        created_at=None,
        momentum_current=80.0,
        momentum_cap=100.0,
        momentum_last_updated=None,
    )

    async def fake_get(sect_id_arg, for_update=False):
        assert sect_id_arg == sect_id
        return sect_row

    async def fake_flush() -> None:
        return None

    class _IdempotencyRepo:
        def __init__(self) -> None:
            self._records: dict[tuple[uuid.UUID, str], SimpleNamespace] = {}

        async def lock_player_scope(self, *, player_id: uuid.UUID) -> None:
            return None

        async def get(self, *, player_id: uuid.UUID, idempotency_key: str):
            return self._records.get((player_id, idempotency_key))

        async def create(
            self,
            *,
            player_id: uuid.UUID,
            sect_id: uuid.UUID,
            idempotency_key: str,
            request_hash: str,
            response_payload: dict,
            status: str = "committed",
            timing_era: str = "developing_sect",
            expected_return_at: datetime | None = None,
            completed_at: datetime | None = None,
            resolution_event_id: uuid.UUID | None = None,
        ):
            record = SimpleNamespace(
                player_id=player_id,
                sect_id=sect_id,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                response_payload=response_payload,
                status=status,
                timing_era=timing_era,
                expected_return_at=expected_return_at,
                completed_at=completed_at,
                resolution_event_id=resolution_event_id,
            )
            self._records[(player_id, idempotency_key)] = record
            return record

    repo = SimpleNamespace(get=fake_get, flush=fake_flush)
    idempotency_repo = _IdempotencyRepo()
    service = SectActionService(
        sect_repository=repo,
        idempotency_repository=idempotency_repo,
    )

    asyncio.run(
        service.execute_action(
            player_id=player_id,
            sect_id=sect_id,
            action=MomentumAction.TRAIN_DISCIPLE,
            idempotency_key="decide-002",
            sect_size=1,
            efficiency_bonus=0.0,
        )
    )

    with pytest.raises(RequestIdempotencyConflictError):
        asyncio.run(
            service.execute_action(
                player_id=player_id,
                sect_id=sect_id,
                action=MomentumAction.RESEARCH,
                idempotency_key="decide-002",
                sect_size=1,
                efficiency_bonus=0.0,
            )
        )


@pytest.mark.parametrize(
    ("completed_actions", "response_kind", "expected_consequence", "expected_hook"),
    [
        (
            0,
            "stay_with_them",
            "You stayed beside Mei after the exchange.",
            "The next gathering will show whether Mei trusts the elder enough to speak again.",
        ),
        (
            0,
            "ask_what_they_saw",
            "You asked the elder what concerned him.",
            "Will Mei feel heard after Elder Ren explains his concern?",
        ),
        (
            0,
            "invite_them_to_speak",
            "You invited Mei to answer before the circle.",
            "Will the other disciples support Mei's account?",
        ),
        (
            3,
            "stay_with_them",
            (
                'Mei returned from the valley with valuable spirit materials '
                'and a clear chart of neighboring boundaries.'
            ),
            "",
        ),
        (
            4,
            "stay_with_them",
            (
                'You heard Mei privately before the circle decided how to pre'
                'sent itself beyond the gate.'
            ),
            "Will Mei still want to speak when the first visitors arrive?",
        ),
        (
            4,
            "ask_what_they_saw",
            (
                'The elder explained his concern, and Mei heard why he hesita'
                'ted to choose one speaker.'
            ),
            "Will the elder make room for Mei's account before the gate opens?",
        ),
        (
            4,
            "invite_them_to_speak",
            (
                'Mei answered before the circle, and the founding members lis'
                'tened before deciding how to open the gate.'
            ),
            "Whose voice will represent the sect when the wider realm answers?",
        ),
        (
            5,
            "stay_with_them",
            "The founding charter of Replay Sect has been officially sealed!",
            "Which person from the founding circle will you trust to meet the first visitor?",
        ),
        (
            5,
            "ask_what_they_saw",
            "The sacred oath of brotherhood is sworn!",
            "What will the circle choose to carry beyond the mountain gate?",
        ),
        (
            5,
            "invite_them_to_speak",
            "The great bell of dawn resounds across the mountain valleys!",
            "Whose voice will represent the sect when the wider realm answers?",
        ),
    ],
)
def test_sect_action_service_writes_deterministic_reaction_fields(
    completed_actions: int,
    response_kind: str,
    expected_consequence: str,
    expected_hook: str,
) -> None:
    sect_id = uuid.uuid4()
    player_id = uuid.uuid4()
    target_agent_id = uuid.uuid4()
    elder_id = uuid.uuid4()
    sect_row = SimpleNamespace(
        id=sect_id,
        player_id=player_id,
        name="Replay Sect",
        tier=SectTier.MORTAL,
        qi_current=200.0,
        qi_lifetime_total=500.0,
        qi_last_updated=None,
        created_at=None,
        momentum_current=100.0,
        momentum_cap=100.0,
        momentum_last_updated=None,
    )
    target_agent = SimpleNamespace(id=target_agent_id, name="Mei")
    elder = SimpleNamespace(id=elder_id, name="Elder Ren")
    created_context = {}
    existing_events = [
        SimpleNamespace(context={"system": "founding_era", "resolution_mode": "immediate"})
        for _ in range(completed_actions)
    ]
    next_scene_context = {}

    async def fake_get(sect_id_arg, for_update=False):
        assert sect_id_arg == sect_id
        return sect_row

    async def fake_flush() -> None:
        return None

    class _AgentRepo:
        async def get_in_sect(self, *, agent_id: uuid.UUID, sect_id: uuid.UUID):
            return target_agent if agent_id == target_agent_id else None

        async def get_first_elder_in_sect(self, *, sect_id: uuid.UUID):
            return elder

    class _EventRepo:
        async def founding_simulation_date(self, *, sect_id: uuid.UUID):
            return date(2026, 1, 1)

        async def completed_founding_response_count(
            self, *, player_id: uuid.UUID, sect_id: uuid.UUID
        ) -> int:
            return sum(
                event.context.get("system") == "founding_era"
                and event.context.get("resolution_mode") == "immediate"
                for event in existing_events
            )

        async def list(
            self, *, player_id: uuid.UUID, sect_id: uuid.UUID | None, limit: int, offset: int
        ):
            return existing_events

        async def create_training_event(
            self,
            *,
            sect_id: uuid.UUID,
            agent_id: uuid.UUID,
            context: dict,
            severity: float,
            occurred_at,
            simulation_date,
        ):
            created_context.update(context)
            return SimpleNamespace(id=uuid.uuid4())

        async def create_founding_scene(self, **kwargs):
            next_scene_context.update(kwargs["context"])
            return SimpleNamespace(id=uuid.uuid4())

    class _RelationshipService:
        async def apply_interaction(self, **kwargs):
            return SimpleNamespace(event_id=uuid.uuid4())

    repo = SimpleNamespace(get=fake_get, flush=fake_flush)
    service = SectActionService(
        sect_repository=repo,
        agent_repository=_AgentRepo(),
        event_repository=_EventRepo(),
        relationship_service=_RelationshipService(),
    )

    asyncio.run(
        service.execute_action(
            player_id=player_id,
            sect_id=sect_id,
            action=MomentumAction.TRAIN_DISCIPLE,
            target_agent_id=target_agent_id,
            response_kind=response_kind,
            sect_size=1,
            efficiency_bonus=0.0,
        )
    )

    assert created_context["what_changed"]
    assert created_context["who_changed"] == "Mei"
    assert "actor_reaction" in created_context
    assert "witness_reaction" in created_context
    assert "social_pressure" in created_context
    assert "future_hook" in created_context
    assert "what_happens_next" in created_context
    assert "why_it_matters" in created_context
    assert expected_consequence in created_context["consequence"]
    assert created_context["response_kind"] == response_kind
    if expected_hook:
        assert expected_hook in created_context["future_hook"]
    if completed_actions == 3:
        assert next_scene_context["chapter"] == 5
        assert "founding pillar" not in next_scene_context["next_question"].lower()
        assert all(
            path not in f"{option['label']} {option['description']}".lower()
            for option in next_scene_context["response_options"]
            for path in ("sword", "scholarly wisdom", "alchemical harmony")
        )
        assert "Mei" in next_scene_context["scene"]
        assert "Elder Ren" in next_scene_context["scene"]
