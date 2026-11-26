"""Materialize clean treaty fulfillment as canonical per-signatory events."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.domain.diplomacy.treaties import (
    TreatyKind,
    TreatySpec,
    TreatyStatus,
    evaluate_treaty_lifecycle,
)
from wuxia.domain.event_sourcing.events import EventMetadata, TreatyFulfilledEvent, WorldEvent
from wuxia.domain.events.models import EventType
from wuxia.domain.sect.models import SectMasteryKind
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.realm_history import TreatyORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.event_sourcing.outbox import EventOutbox
from wuxia.infrastructure.event_sourcing.postgres_event_store import PostgresEventStore

TREATY_FULFILLMENT_NAMESPACE = uuid.UUID("9e8d5be8-aea0-4cd1-a624-30bb8e7e8a20")


def _to_treaty_spec(row: TreatyORM) -> TreatySpec:
    return TreatySpec(
        id=row.id,
        kind=TreatyKind(row.kind),
        initiator_sect_id=row.initiator_sect_id,
        target_sect_id=row.target_sect_id,
        status=TreatyStatus(row.status),
        proposed_at=row.proposed_at,
        signed_at=row.signed_at,
        expires_at=row.expires_at,
        duration_days=row.duration_days,
        shared_mastery=(
            SectMasteryKind(row.shared_mastery) if row.shared_mastery is not None else None
        ),
        trade_yield_bonus=row.trade_yield_bonus,
        breach_penalty_score=row.breach_penalty_score,
        breached_by_sect_id=row.breached_by_sect_id,
        breached_at=row.breached_at,
        fulfilled_at=row.fulfilled_at,
        notes=row.notes,
    )


async def fulfill_due_treaties(
    session: AsyncSession, *, now: datetime | None = None, limit: int = 100
) -> int:
    """Fulfill expired active treaties exactly once within the caller transaction."""
    if limit <= 0:
        return 0
    effective_now = now or datetime.now(UTC)
    rows = (
        (
            await session.execute(
                select(TreatyORM)
                .where(
                    TreatyORM.status == TreatyStatus.ACTIVE.value,
                    TreatyORM.expires_at <= effective_now,
                )
                .order_by(TreatyORM.expires_at.asc(), TreatyORM.id.asc())
                .with_for_update(skip_locked=True)
                .limit(limit)
            )
        )
        .scalars()
        .all()
    )

    fulfilled_count = 0
    for row in rows:
        async with session.begin_nested():
            result = evaluate_treaty_lifecycle(_to_treaty_spec(row), now=effective_now)
            if not result.status_changed or result.treaty.status is not TreatyStatus.FULFILLED:
                continue
            fulfilled_at = result.treaty.fulfilled_at
            if fulfilled_at is None:
                raise ValueError("fulfilled treaty must include its canonical fulfillment time")
            simulation_dates: dict[uuid.UUID, date] = {}
            actor_ids: dict[uuid.UUID, uuid.UUID] = {}
            for sect_id in (row.initiator_sect_id, row.target_sect_id):
                committed_date = await session.scalar(
                    select(DailySimulationRunORM.simulation_date)
                    .where(
                        DailySimulationRunORM.sect_id == sect_id,
                        DailySimulationRunORM.committed_at.is_not(None),
                    )
                    .order_by(DailySimulationRunORM.simulation_date.desc())
                    .limit(1)
                )
                if committed_date is None:
                    break
                simulation_dates[sect_id] = committed_date
                actor_id = await session.scalar(
                    select(SectORM.player_id).where(SectORM.id == sect_id)
                )
                if actor_id is None:
                    break
                actor_ids[sect_id] = actor_id
            if len(simulation_dates) != 2 or len(actor_ids) != 2:
                continue
            row.status = result.treaty.status.value
            row.fulfilled_at = fulfilled_at
            row.notes = result.treaty.notes
            row.trade_yield_bonus = result.treaty.trade_yield_bonus
            row.breach_penalty_score = result.treaty.breach_penalty_score

            fulfillment_events: list[WorldEvent] = []
            for sect_id, counterpart_id in (
                (row.initiator_sect_id, row.target_sect_id),
                (row.target_sect_id, row.initiator_sect_id),
            ):
                event_id = uuid.uuid5(
                    TREATY_FULFILLMENT_NAMESPACE,
                    f"treaty-fulfilled:{row.id}:{sect_id}",
                )
                event_context = {
                    "system": "diplomacy",
                    "transition": "treaty_fulfilled",
                    "event_id": str(event_id),
                    "sect_id": str(sect_id),
                    "treaty_id": str(row.id),
                    "treaty_kind": row.kind,
                    "counterpart_sect_id": str(counterpart_id),
                    "duration_days": row.duration_days,
                    "fulfilled_at": fulfilled_at.isoformat(),
                }
                session.add(
                    EventORM(
                        id=event_id,
                        sect_id=sect_id,
                        event_type=EventType.DIPLOMACY,
                        severity=0.55,
                        context=event_context,
                        occurred_at=fulfilled_at,
                        simulation_date=simulation_dates[sect_id],
                    )
                )
                fulfillment_events.append(
                    TreatyFulfilledEvent(
                        meta=EventMetadata(
                            event_id=event_id,
                            stream_id=sect_id,
                            actor_id=actor_ids[sect_id],
                            sect_id=sect_id,
                            occurred_at=fulfilled_at,
                            simulation_date=simulation_dates[sect_id],
                            correlation_id=row.id,
                        ),
                        payload=event_context,
                    )
                )
            store = PostgresEventStore(
                lambda: session,
                outbox=EventOutbox(lambda: session),
            )
            await store.append_many_in_session(
                session,
                fulfillment_events,
                outbox_idempotency_keys={
                    event.meta.event_id: f"treaty-fulfilled:{row.id}:{event.meta.sect_id}"
                    for event in fulfillment_events
                },
            )
            fulfilled_count += 1
    await session.flush()
    return fulfilled_count
