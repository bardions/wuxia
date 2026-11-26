from __future__ import annotations

import os
import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from wuxia.application.auth_service import AuthService
from wuxia.application.founding_situation_contract import FoundingSituationResponse
from wuxia.application.founding_situation_service import FoundingSituationService
from wuxia.application.story_issue_service import get_story_issue_snapshot
from wuxia.core.config import settings
from wuxia.core.exceptions import DomainError, RequestIdempotencyConflictError
from wuxia.domain.event_sourcing.events import EventKind
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.domain.story_prioritization import StoryThreadStatus
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.story_issues import (
    StoryIssueThreadEventORM,
    StoryIssueThreadORM,
)
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM, WorldEventORM

URL = os.getenv("POSTGRES_INTEGRATION_URL")
pytestmark = pytest.mark.skipif(not URL, reason="POSTGRES_INTEGRATION_URL not configured")


def _eligible_sect_id() -> uuid.UUID:
    for seed in range(1, 257):
        sect_id = uuid.UUID(int=seed)
        roster = AuthService._compose_founder_roster(sect_id, generation_version=2)
        if roster[2][2].get("opening_situation_key") == "founding.courtyard_record.v1":
            return sect_id
    raise AssertionError("No deterministic founding roster selected the courtyard situation.")


@pytest.mark.asyncio
async def test_founding_dispute_review_is_atomic_and_replay_safe(monkeypatch) -> None:
    monkeypatch.setattr(settings, "story_issues_enabled", True)
    engine = create_async_engine(URL)
    try:
        async with engine.connect() as connection:
            transaction = await connection.begin()
            async with AsyncSession(bind=connection, expire_on_commit=False) as session:
                now = datetime.now(tz=UTC)
                sect_id = _eligible_sect_id()
                player_id = uuid.uuid4()
                session.add(
                    PlayerORM(
                        id=player_id,
                        username=str(player_id),
                        email=f"{player_id}@example.test",
                        created_at=now,
                        last_active_at=now,
                    )
                )
                await session.flush()
                sect = SectORM(
                    id=sect_id,
                    player_id=player_id,
                    name="Courtyard Record Test",
                    tier="mortal",
                    qi_current=0,
                    qi_lifetime_total=0,
                    qi_last_updated=now,
                    momentum_current=0,
                    momentum_cap=100,
                    created_at=now,
                    specialization="balanced",
                    specialization_tier="founder",
                    evolution_mastery_states={},
                    evolution_identity_summary={},
                )
                session.add(sect)
                await session.flush()
                auth = AuthService(session)
                await auth._provision_founder_roster(
                    sect_id=sect_id,
                    created_at=now,
                    generation_version=2,
                )
                await auth._record_foundation_scene(
                    sect_id=sect_id,
                    occurred_at=now,
                    simulation_date=now.date(),
                )
                roots = (
                    await session.scalars(select(EventORM).where(EventORM.sect_id == sect_id))
                ).all()
                root = next(
                    event for event in roots if (event.context or {}).get("founding_situation")
                )
                foreign_player_id = uuid.uuid4()
                foreign_sect_id = uuid.uuid4()
                session.add(
                    PlayerORM(
                        id=foreign_player_id,
                        username=str(foreign_player_id),
                        email=f"{foreign_player_id}@example.test",
                        created_at=now,
                        last_active_at=now,
                    )
                )
                await session.flush()
                session.add(
                    SectORM(
                        id=foreign_sect_id,
                        player_id=foreign_player_id,
                        name="Foreign Root Test Sect",
                        tier="mortal",
                        qi_current=0,
                        qi_lifetime_total=0,
                        qi_last_updated=now,
                        momentum_current=0,
                        momentum_cap=100,
                        created_at=now,
                        specialization="balanced",
                        specialization_tier="founder",
                        evolution_mastery_states={},
                        evolution_identity_summary={},
                    )
                )
                await session.flush()
                service = FoundingSituationService(session)
                defer = FoundingSituationResponse(
                    schema_version=1,
                    situation_key="founding.courtyard_record.v1",
                    root_event_id=root.id,
                    response_kind="defer_for_review",
                )
                with pytest.raises(DomainError, match="player-owned sect"):
                    await service.record_response(
                        actor_id=uuid.uuid4(),
                        sect_id=sect_id,
                        response=defer,
                        idempotency_key="founding-foreign-actor-001",
                    )
                foreign_actor_event_id = uuid.uuid5(
                    sect_id,
                    "founding-situation-response-v1:founding-foreign-actor-001",
                )
                assert await session.get(EventORM, foreign_actor_event_id) is None
                with pytest.raises(DomainError, match="unavailable in this sect"):
                    await service.record_response(
                        actor_id=foreign_player_id,
                        sect_id=foreign_sect_id,
                        response=defer,
                        idempotency_key="founding-foreign-root-001",
                    )
                foreign_root_event_id = uuid.uuid5(
                    foreign_sect_id,
                    "founding-situation-response-v1:founding-foreign-root-001",
                )
                assert await session.get(EventORM, foreign_root_event_id) is None

                ineligible_root = EventORM(
                    sect_id=sect_id,
                    event_type=EventType.CONFLICT,
                    severity=0.1,
                    context={"system": "relationship"},
                    occurred_at=now,
                    simulation_date=now.date(),
                )
                session.add(ineligible_root)
                await session.flush()
                ineligible_response = FoundingSituationResponse(
                    schema_version=1,
                    situation_key="founding.courtyard_record.v1",
                    root_event_id=ineligible_root.id,
                    response_kind="record_both_accounts",
                )
                with pytest.raises(DomainError, match="eligible founding scene"):
                    await service.record_response(
                        actor_id=player_id,
                        sect_id=sect_id,
                        response=ineligible_response,
                        idempotency_key="founding-ineligible-root-001",
                    )
                ineligible_event_id = uuid.uuid5(
                    sect_id,
                    "founding-situation-response-v1:founding-ineligible-root-001",
                )
                assert await session.get(EventORM, ineligible_event_id) is None

                malformed_root = EventORM(
                    sect_id=sect_id,
                    event_type=EventType.RITUAL,
                    severity=0.1,
                    context={"system": "founding_era"},
                    occurred_at=now,
                    simulation_date=now.date(),
                )
                session.add(malformed_root)
                await session.flush()
                malformed_response = FoundingSituationResponse(
                    schema_version=1,
                    situation_key="founding.courtyard_record.v1",
                    root_event_id=malformed_root.id,
                    response_kind="record_both_accounts",
                )
                with pytest.raises(DomainError, match="valid situation"):
                    await service.record_response(
                        actor_id=player_id,
                        sect_id=sect_id,
                        response=malformed_response,
                        idempotency_key="founding-malformed-root-001",
                    )

                deferred_result = await service.record_response(
                    actor_id=player_id,
                    sect_id=sect_id,
                    response=defer,
                    idempotency_key="founding-review-defer-001",
                )
                assert deferred_result["cost"] == 0
                assert deferred_result["momentum_before"] == deferred_result["momentum_after"] == 0
                assert sect.momentum_current == 0

                thread_id = uuid.uuid5(
                    sect_id,
                    f"founding-situation-v1:{root.id}:founding.courtyard_record.v1",
                )
                thread = await session.get(StoryIssueThreadORM, thread_id)
                assert thread is not None
                assert thread.status == StoryThreadStatus.ACTIVE.value
                snapshot = await get_story_issue_snapshot(session, sect_id=sect_id)
                assert snapshot.selection.main_story is not None
                assert snapshot.selection.main_story.thread.root_event_id == root.id
                assert snapshot.selection.main_story.thread.status == StoryThreadStatus.ACTIVE
                deferred_event = await session.get(
                    EventORM, uuid.UUID(str(deferred_result["event_id"]))
                )
                assert deferred_event is not None
                assert deferred_event.context["record_status"] == "correction_pending_review"
                assert deferred_event.simulation_date == root.simulation_date

                with pytest.raises(ValueError, match="accepts only a review disposition"):
                    await service.record_response(
                        actor_id=player_id,
                        sect_id=sect_id,
                        response=FoundingSituationResponse(
                            schema_version=1,
                            situation_key="founding.courtyard_record.v1",
                            root_event_id=root.id,
                            response_kind="record_both_accounts",
                        ),
                        idempotency_key="founding-open-thread-second-choice-001",
                    )
                duplicate_initial_event_id = uuid.uuid5(
                    sect_id,
                    "founding-situation-response-v1:founding-open-thread-second-choice-001",
                )
                assert await session.get(EventORM, duplicate_initial_event_id) is None

                complete = FoundingSituationResponse(
                    schema_version=1,
                    situation_key="founding.courtyard_record.v1",
                    root_event_id=root.id,
                    response_kind="complete_review",
                )
                completed_result = await service.record_response(
                    actor_id=player_id,
                    sect_id=sect_id,
                    response=complete,
                    idempotency_key="founding-review-complete-001",
                )
                replayed_result = await service.record_response(
                    actor_id=player_id,
                    sect_id=sect_id,
                    response=complete,
                    idempotency_key="founding-review-complete-001",
                )
                assert replayed_result["event_id"] == str(completed_result["event_id"])
                assert sect.momentum_current == 0

                await session.refresh(thread)
                assert thread.status == StoryThreadStatus.ACTIVE.value
                assert thread.root_event_id == root.id
                snapshot = await get_story_issue_snapshot(session, sect_id=sect_id)
                assert snapshot.selection.main_story is not None
                thread_event_rows = (
                    await session.scalars(
                        select(StoryIssueThreadEventORM).where(
                            StoryIssueThreadEventORM.thread_id == thread_id
                        )
                    )
                ).all()
                assert len(thread_event_rows) == 3
                event_rows = (
                    await session.scalars(
                        select(EventORM).where(
                            EventORM.sect_id == sect_id,
                            EventORM.id == uuid.UUID(str(completed_result["event_id"])),
                        )
                    )
                ).all()
                assert len(event_rows) == 1
                assert event_rows[0].event_type is EventType.RECORD_REVIEW_COMPLETED
                assert event_rows[0].simulation_date == root.simulation_date
                assert event_rows[0].context["record_status"] == "review_completed"
                assert event_rows[0].context["issue_disposition"] is None
                completed_world_event = await session.scalar(
                    select(WorldEventORM).where(
                        WorldEventORM.event_id == uuid.UUID(str(completed_result["event_id"]))
                    )
                )
                completed_outbox = await session.scalar(
                    select(EventOutboxORM).where(
                        EventOutboxORM.event_id == uuid.UUID(str(completed_result["event_id"]))
                    )
                )
                assert completed_world_event is not None
                assert completed_world_event.kind == EventKind.RECORD_REVIEW_COMPLETED.value
                assert completed_world_event.simulation_date == root.simulation_date
                assert completed_outbox is not None
                assert completed_outbox.kind == EventKind.RECORD_REVIEW_COMPLETED.value
                assert (
                    completed_outbox.metadata_json["simulation_date"]
                    == root.simulation_date.isoformat()
                )

                dispute_result = await service.record_response(
                    actor_id=player_id,
                    sect_id=sect_id,
                    response=FoundingSituationResponse(
                        schema_version=1,
                        situation_key="founding.courtyard_record.v1",
                        root_event_id=root.id,
                        response_kind="dispute_preserved",
                    ),
                    idempotency_key="founding-dispute-preserved-001",
                )
                dispute_replay = await service.record_response(
                    actor_id=player_id,
                    sect_id=sect_id,
                    response=FoundingSituationResponse(
                        schema_version=1,
                        situation_key="founding.courtyard_record.v1",
                        root_event_id=root.id,
                        response_kind="dispute_preserved",
                    ),
                    idempotency_key="founding-dispute-preserved-001",
                )
                assert str(dispute_replay["event_id"]) == str(dispute_result["event_id"])
                dispute_event = await session.get(
                    EventORM, uuid.UUID(str(dispute_result["event_id"]))
                )
                assert dispute_event is not None
                assert dispute_event.event_type is EventType.CONFLICT
                assert dispute_event.context["record_status"] == "disputed_accounts_preserved"
                await session.refresh(thread)
                assert thread.status == StoryThreadStatus.RESOLVED.value
                snapshot = await get_story_issue_snapshot(session, sect_id=sect_id)
                assert snapshot.selection.main_story is None

                second_root = EventORM(
                    id=uuid.uuid4(),
                    sect_id=sect_id,
                    event_type=root.event_type,
                    severity=root.severity,
                    context=dict(root.context),
                    occurred_at=now.replace(microsecond=min(now.microsecond + 2, 999999)),
                    simulation_date=root.simulation_date,
                )
                session.add(second_root)
                await session.flush()
                situation = root.context["founding_situation"]
                claimant_id = uuid.UUID(situation["claimant_agent_id"])
                elder_id = uuid.UUID(situation["elder_agent_id"])
                session.add_all(
                    [
                        EventParticipantORM(
                            event_id=second_root.id,
                            agent_id=claimant_id,
                            role=EventParticipantRole.INITIATOR,
                        ),
                        EventParticipantORM(
                            event_id=second_root.id,
                            agent_id=elder_id,
                            role=EventParticipantRole.WITNESS,
                        ),
                    ]
                )
                await session.flush()
                record_both = FoundingSituationResponse(
                    schema_version=1,
                    situation_key="founding.courtyard_record.v1",
                    root_event_id=second_root.id,
                    response_kind="record_both_accounts",
                )
                recorded_result = await service.record_response(
                    actor_id=player_id,
                    sect_id=sect_id,
                    response=record_both,
                    idempotency_key="founding-record-both-001",
                )
                second_thread_id = uuid.uuid5(
                    sect_id,
                    f"founding-situation-v1:{second_root.id}:founding.courtyard_record.v1",
                )
                assert second_thread_id != thread_id
                second_thread = await session.get(StoryIssueThreadORM, second_thread_id)
                assert second_thread is not None
                assert second_thread.status == StoryThreadStatus.RESOLVED.value
                recorded_event = await session.get(
                    EventORM, uuid.UUID(str(recorded_result["event_id"]))
                )
                assert recorded_event is not None
                assert recorded_event.context["record_status"] == "disputed_accounts_preserved"

                terminal_review = FoundingSituationResponse(
                    schema_version=1,
                    situation_key="founding.courtyard_record.v1",
                    root_event_id=second_root.id,
                    response_kind="complete_review",
                    review_disposition="dispute_preserved",
                )
                with pytest.raises(DomainError, match="committed deferred response"):
                    await service.record_response(
                        actor_id=player_id,
                        sect_id=sect_id,
                        response=terminal_review,
                        idempotency_key="founding-terminal-review-001",
                    )
                terminal_event_id = uuid.uuid5(
                    sect_id,
                    "founding-situation-response-v1:founding-terminal-review-001",
                )
                assert await session.get(EventORM, terminal_event_id) is None

                rollback_root = EventORM(
                    id=uuid.uuid4(),
                    sect_id=sect_id,
                    event_type=root.event_type,
                    severity=root.severity,
                    context=dict(root.context),
                    occurred_at=now.replace(microsecond=min(now.microsecond + 3, 999999)),
                    simulation_date=root.simulation_date,
                )
                session.add(rollback_root)
                await session.flush()
                session.add_all(
                    [
                        EventParticipantORM(
                            event_id=rollback_root.id,
                            agent_id=claimant_id,
                            role=EventParticipantRole.INITIATOR,
                        ),
                        EventParticipantORM(
                            event_id=rollback_root.id,
                            agent_id=elder_id,
                            role=EventParticipantRole.WITNESS,
                        ),
                    ]
                )
                await session.flush()
                rollback_response = FoundingSituationResponse(
                    schema_version=1,
                    situation_key="founding.courtyard_record.v1",
                    root_event_id=rollback_root.id,
                    response_kind="defer_for_review",
                )
                rollback_key = "founding-rollback-review-001"
                response_event_id = uuid.uuid5(
                    sect_id,
                    f"founding-situation-response-v1:{rollback_key}",
                )
                thread_id = uuid.uuid5(
                    sect_id,
                    f"founding-situation-v1:{rollback_root.id}:founding.courtyard_record.v1",
                )
                append_next_scene = service._append_next_scene

                async def fail_before_scene(**_kwargs) -> None:
                    raise RuntimeError("injected follow-up scene failure")

                service._append_next_scene = fail_before_scene
                with pytest.raises(RuntimeError, match="injected follow-up scene failure"):
                    await service.record_response(
                        actor_id=player_id,
                        sect_id=sect_id,
                        response=rollback_response,
                        idempotency_key=rollback_key,
                    )
                service._append_next_scene = append_next_scene
                assert await session.get(EventORM, response_event_id) is None
                assert await session.get(StoryIssueThreadORM, thread_id) is None
                all_events = (
                    await session.scalars(select(EventORM).where(EventORM.sect_id == sect_id))
                ).all()
                assert not any(
                    (event.context or {}).get("source_event_id") == str(response_event_id)
                    for event in all_events
                )
                assert (
                    list(
                        (
                            await session.scalars(
                                select(StoryIssueThreadEventORM).where(
                                    StoryIssueThreadEventORM.thread_id == thread_id
                                )
                            )
                        ).all()
                    )
                    == []
                )

                retried_result = await service.record_response(
                    actor_id=player_id,
                    sect_id=sect_id,
                    response=rollback_response,
                    idempotency_key=rollback_key,
                )
                assert str(retried_result["event_id"]) == str(response_event_id)
                assert await session.get(EventORM, response_event_id) is not None
                all_events = (
                    await session.scalars(select(EventORM).where(EventORM.sect_id == sect_id))
                ).all()
                linked_scenes = [
                    event
                    for event in all_events
                    if (event.context or {}).get("source_event_id") == str(response_event_id)
                ]
                assert len(linked_scenes) == 1
                assert linked_scenes[0].context["founding_situation_root_event_id"] == str(
                    rollback_root.id
                )
                rollback_disposition = await service.record_response(
                    actor_id=player_id,
                    sect_id=sect_id,
                    response=FoundingSituationResponse(
                        schema_version=1,
                        situation_key="founding.courtyard_record.v1",
                        root_event_id=rollback_root.id,
                        response_kind="dispute_preserved",
                    ),
                    idempotency_key="founding-rollback-dispute-preserved-001",
                )
                assert rollback_disposition["response_kind"] == "dispute_preserved"
                assert not any(
                    event.event_type is EventType.RECORD_REVIEW_COMPLETED
                    and (event.context or {})
                    .get("record_review_lifecycle", {})
                    .get("root_event_id")
                    == str(rollback_root.id)
                    for event in all_events
                )

                abandon_root = EventORM(
                    id=uuid.uuid4(),
                    sect_id=sect_id,
                    event_type=root.event_type,
                    severity=root.severity,
                    context=dict(root.context),
                    occurred_at=now.replace(microsecond=min(now.microsecond + 4, 999999)),
                    simulation_date=root.simulation_date,
                )
                session.add(abandon_root)
                await session.flush()
                session.add_all(
                    [
                        EventParticipantORM(
                            event_id=abandon_root.id,
                            agent_id=claimant_id,
                            role=EventParticipantRole.TARGET,
                        ),
                        EventParticipantORM(
                            event_id=abandon_root.id,
                            agent_id=elder_id,
                            role=EventParticipantRole.INITIATOR,
                        ),
                    ]
                )
                await session.flush()
                await service.record_response(
                    actor_id=player_id,
                    sect_id=sect_id,
                    response=FoundingSituationResponse(
                        schema_version=1,
                        situation_key="founding.courtyard_record.v1",
                        root_event_id=abandon_root.id,
                        response_kind="defer_for_review",
                    ),
                    idempotency_key="founding-abandon-defer-001",
                )
                abandon_response = FoundingSituationResponse(
                    schema_version=1,
                    situation_key="founding.courtyard_record.v1",
                    root_event_id=abandon_root.id,
                    response_kind="abandon_review",
                )
                abandon_result = await service.record_response(
                    actor_id=player_id,
                    sect_id=sect_id,
                    response=abandon_response,
                    idempotency_key="founding-abandon-review-001",
                )
                abandon_replay = await service.record_response(
                    actor_id=player_id,
                    sect_id=sect_id,
                    response=abandon_response,
                    idempotency_key="founding-abandon-review-001",
                )
                assert str(abandon_replay["event_id"]) == str(abandon_result["event_id"])
                abandon_event_id = uuid.UUID(str(abandon_result["event_id"]))
                abandon_event = await session.get(EventORM, abandon_event_id)
                assert abandon_event is not None
                assert abandon_event.event_type is EventType.RECORD_REVIEW_ABANDONED
                assert abandon_event.context["record_review_lifecycle"]["request_event_id"] is None
                abandon_thread_id = uuid.uuid5(
                    sect_id,
                    f"founding-situation-v1:{abandon_root.id}:founding.courtyard_record.v1",
                )
                abandon_thread = await session.get(StoryIssueThreadORM, abandon_thread_id)
                assert abandon_thread is not None
                assert abandon_thread.status == StoryThreadStatus.ACTIVE.value
                abandon_world_event = await session.scalar(
                    select(WorldEventORM).where(WorldEventORM.event_id == abandon_event_id)
                )
                abandon_outbox = await session.scalar(
                    select(EventOutboxORM).where(EventOutboxORM.event_id == abandon_event_id)
                )
                assert abandon_world_event is not None
                assert abandon_world_event.kind == EventKind.RECORD_REVIEW_ABANDONED.value
                assert abandon_outbox is not None
                assert abandon_outbox.kind == EventKind.RECORD_REVIEW_ABANDONED.value
                await session.refresh(sect)
                assert sect.momentum_current == 0

                with pytest.raises(RequestIdempotencyConflictError):
                    await service.record_response(
                        actor_id=player_id,
                        sect_id=sect_id,
                        response=FoundingSituationResponse(
                            schema_version=1,
                            situation_key="founding.courtyard_record.v1",
                            root_event_id=root.id,
                            response_kind="record_both_accounts",
                        ),
                        idempotency_key="founding-review-complete-001",
                    )
            await transaction.rollback()
    finally:
        await engine.dispose()
