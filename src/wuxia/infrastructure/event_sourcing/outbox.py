"""Outbox publisher primitives for reliable event publishing."""

import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from sqlalchemy import Select, and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.domain.event_sourcing.events import WorldEvent
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM


class EventOutbox:
    """
    Transactional outbox utility.

    Typical flow:
      1) append event to world_events in same DB tx
      2) enqueue event in outbox in same tx
      3) separate dispatcher publishes pending outbox rows
      4) mark row as published or increment retry_count on failure
    """

    def __init__(self, session_factory: Callable[[], AsyncSession]) -> None:
        self._session_factory = session_factory

    async def enqueue(
        self,
        event: WorldEvent,
        *,
        session: AsyncSession | None = None,
        idempotency_key: str | None = None,
    ) -> None:
        if session is not None:
            await self._enqueue_with_session(
                session=session, event=event, idempotency_key=idempotency_key
            )
            return

        async with self._session_factory() as local_session:
            await self._enqueue_with_session(
                session=local_session,
                event=event,
                idempotency_key=idempotency_key,
            )
            await local_session.commit()

    async def fetch_pending(self, limit: int = 100) -> list[EventOutboxORM]:
        return await self.fetch_claimable(
            lease_owner="worker",
            lease_seconds=300,
            limit=limit,
        )

    async def fetch_claimable(
        self,
        *,
        lease_owner: str,
        lease_seconds: int,
        limit: int = 100,
    ) -> list[EventOutboxORM]:
        if lease_seconds <= 0:
            raise ValueError("lease_seconds must be greater than zero")
        if not lease_owner:
            raise ValueError("lease_owner must be non-empty")

        async with self._session_factory() as session:
            now = datetime.now(tz=UTC)
            lease_expires_at = now + timedelta(seconds=lease_seconds)
            stmt: Select[tuple[EventOutboxORM]] = (
                select(EventOutboxORM)
                .where(
                    or_(
                        EventOutboxORM.status == "pending",
                        and_(
                            EventOutboxORM.status == "failed",
                            EventOutboxORM.next_retry_at.is_not(None),
                            EventOutboxORM.next_retry_at <= now,
                        ),
                    )
                )
                .order_by(EventOutboxORM.created_at.asc())
                .limit(limit)
                .with_for_update(skip_locked=True)
            )
            rows = (await session.execute(stmt)).scalars().all()
            for row in rows:
                row.status = "processing"
                row.leased_by = lease_owner
                row.processing_started_at = now
                row.lease_expires_at = lease_expires_at
            await session.commit()
            return rows

    async def mark_published(self, outbox_id: uuid.UUID) -> None:
        async with self._session_factory() as session:
            row = await session.get(EventOutboxORM, outbox_id)
            if row is None:
                return
            row.status = "published"
            row.published_at = datetime.now(tz=UTC)
            row.leased_by = None
            row.lease_expires_at = None
            row.processing_started_at = None
            row.next_retry_at = None
            await session.commit()

    async def mark_failed(self, outbox_id: uuid.UUID, error: str) -> None:
        async with self._session_factory() as session:
            row = await session.get(EventOutboxORM, outbox_id)
            if row is None:
                return
            now = datetime.now(tz=UTC)
            row.retry_count += 1
            row.last_error = error[:500]
            row.leased_by = None
            row.lease_expires_at = None
            row.processing_started_at = None
            if row.retry_count >= row.max_retries:
                row.status = "dead_letter"
                row.dead_lettered_at = now
            else:
                row.status = "failed"
                backoff_minutes = min(2 ** max(row.retry_count - 1, 0), 60)
                row.next_retry_at = now + timedelta(minutes=backoff_minutes)
            await session.commit()

    async def requeue_stale_processing(self, *, older_than_seconds: int = 300) -> int:
        async with self._session_factory() as session:
            now = datetime.now(tz=UTC)
            cutoff = now - timedelta(seconds=older_than_seconds)
            stmt = select(EventOutboxORM).where(
                and_(
                    EventOutboxORM.status == "processing",
                    or_(
                        and_(
                            EventOutboxORM.lease_expires_at.is_not(None),
                            EventOutboxORM.lease_expires_at <= now,
                        ),
                        and_(
                            EventOutboxORM.lease_expires_at.is_(None),
                            EventOutboxORM.processing_started_at.is_not(None),
                            EventOutboxORM.processing_started_at <= cutoff,
                        ),
                    ),
                )
            )
            rows = (await session.execute(stmt)).scalars().all()
            for row in rows:
                row.status = "failed"
                row.next_retry_at = now
                row.leased_by = None
                row.lease_expires_at = None
                row.processing_started_at = None
                row.last_error = "processing lease expired"
            await session.commit()
            return len(rows)

    async def requeue_dead_letter(self, *, outbox_id: uuid.UUID) -> bool:
        async with self._session_factory() as session:
            row = await session.get(EventOutboxORM, outbox_id)
            if row is None or row.status != "dead_letter":
                return False
            row.status = "pending"
            row.next_retry_at = datetime.now(tz=UTC)
            row.dead_lettered_at = None
            row.last_error = None
            row.leased_by = None
            row.lease_expires_at = None
            row.processing_started_at = None
            await session.commit()
            return True

    async def health_snapshot(self) -> dict[str, int]:
        async with self._session_factory() as session:
            pending = await session.scalar(
                select(func.count())
                .select_from(EventOutboxORM)
                .where(EventOutboxORM.status == "pending")
            )
            processing = await session.scalar(
                select(func.count())
                .select_from(EventOutboxORM)
                .where(EventOutboxORM.status == "processing")
            )
            failed = await session.scalar(
                select(func.count())
                .select_from(EventOutboxORM)
                .where(EventOutboxORM.status == "failed")
            )
            dead_letter = await session.scalar(
                select(func.count())
                .select_from(EventOutboxORM)
                .where(EventOutboxORM.status == "dead_letter")
            )
            published = await session.scalar(
                select(func.count())
                .select_from(EventOutboxORM)
                .where(EventOutboxORM.status == "published")
            )
            return {
                "pending": int(pending or 0),
                "processing": int(processing or 0),
                "failed": int(failed or 0),
                "dead_letter": int(dead_letter or 0),
                "published": int(published or 0),
            }

    async def _enqueue_with_session(
        self,
        *,
        session: AsyncSession,
        event: WorldEvent,
        idempotency_key: str | None,
    ) -> None:
        key = idempotency_key or str(event.meta.event_id)
        existing = await session.scalar(
            select(EventOutboxORM).where(EventOutboxORM.idempotency_key == key)
        )
        if existing is not None:
            return

        now = datetime.now(tz=UTC)
        row = EventOutboxORM(
            event_id=event.meta.event_id,
            kind=event.kind,
            idempotency_key=key,
            payload=event.payload,
            metadata_json={
                "stream_id": str(event.meta.stream_id),
                "actor_id": str(event.meta.actor_id),
                "sect_id": str(event.meta.sect_id),
                "occurred_at": event.meta.occurred_at.isoformat(),
                "simulation_date": event.meta.simulation_date.isoformat()
                if event.meta.simulation_date
                else None,
                "stream_id": str(event.meta.stream_id),
                "stream_version": event.meta.stream_version,
            },
            status="pending",
            created_at=now,
        )
        session.add(row)
