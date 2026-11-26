"""Production memory materialization from event hooks into durable ORM rows."""

from __future__ import annotations

import hashlib
import importlib
import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.domain.agents.memory_hooks import MemoryHook
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.memories import MemoryORM


class MemoryMaterializationService:
    """Creates or updates memory rows for captured event hooks."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    def _model_cls(self) -> type[MemoryORM]:
        try:
            sim_module = importlib.import_module("wuxia.application.simulation_service")
            model_cls: type[MemoryORM] | None = getattr(sim_module, "MemoryORM", None)
            if model_cls is not None:
                return model_cls
        except ModuleNotFoundError:
            pass
        return MemoryORM

    async def upsert_hooks(self, hooks: list[MemoryHook]) -> list[MemoryORM]:
        model_cls = self._model_cls()
        created: list[MemoryORM] = []
        source_ids = {hook.source_event_id for hook in hooks}
        source_rows = (
            await self._session.scalars(
                select(EventORM).where(EventORM.id.in_(source_ids))
            )
        ).all() if source_ids else []
        simulation_dates = {row.id: row.simulation_date for row in source_rows}
        for hook in hooks:
            memory_id = _memory_row_id(
                source_event_id=hook.source_event_id,
                agent_id=hook.agent_id,
                summary=hook.summary,
            )
            existing = await self._session.get(model_cls, memory_id)
            if existing is not None:
                continue

            row = model_cls(
                id=memory_id,
                agent_id=hook.agent_id,
                event_id=hook.source_event_id,
                source_event_id=hook.source_event_id,
                memory_type=hook.memory_type,
                summary=hook.summary,
                importance=hook.importance,
                emotional_weight=hook.emotional_weight,
                replay_count=0,
                simulation_date=simulation_dates.get(hook.source_event_id),
                timestamp=_naive_utc(hook.timestamp),
                created_at=_naive_utc(hook.timestamp),
                expires_at=None,
                last_recalled_at=None,
            )
            self._session.add(row)
            created.append(row)

        await self._session.flush()
        return created


def _naive_utc(value: datetime) -> datetime:
    """Keep ORM values naive UTC; the mapped type binds them as PostgreSQL timestamptz."""
    return value.astimezone(UTC).replace(tzinfo=None) if value.tzinfo else value


def _memory_row_id(*, source_event_id: uuid.UUID, agent_id: uuid.UUID, summary: str) -> uuid.UUID:
    key = f"{source_event_id}:{agent_id}:{summary}".encode()
    digest = hashlib.sha256(key).hexdigest()
    return uuid.uuid5(uuid.NAMESPACE_URL, digest)
