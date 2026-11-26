"""Maintenance and bounded metrics for player mutation replay records."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.infrastructure.database.orm.player_mutation_idempotency import (
    PlayerMutationIdempotencyORM,
)
from wuxia.infrastructure.database.orm.player_mutation_replay_metrics import (
    PlayerMutationReplayMetricORM,
)


class PlayerMutationReplayService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def cleanup_expired(
        self, *, now: datetime | None = None, retention_days: int = 7, batch_size: int = 500
    ) -> int:
        if retention_days <= 0 or batch_size <= 0:
            raise ValueError("retention_days and batch_size must be positive")
        cutoff = (now or datetime.now(tz=UTC)) - timedelta(days=retention_days)
        total = 0
        while True:
            ids = (
                (
                    await self._session.execute(
                        select(PlayerMutationIdempotencyORM.id)
                        .where(PlayerMutationIdempotencyORM.created_at < cutoff)
                        .order_by(PlayerMutationIdempotencyORM.created_at.asc())
                        .limit(batch_size)
                    )
                )
                .scalars()
                .all()
            )
            if not ids:
                break
            deleted_ids = (
                await self._session.scalars(
                    delete(PlayerMutationIdempotencyORM)
                    .where(PlayerMutationIdempotencyORM.id.in_(ids))
                    .returning(PlayerMutationIdempotencyORM.id)
                )
            ).all()
            total += len(deleted_ids)
            if len(ids) < batch_size:
                break
        return total

    async def metrics(self, *, metric_date: datetime) -> dict[str, int]:
        start = metric_date.replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=1)
        rows = (
            await self._session.execute(
                select(PlayerMutationReplayMetricORM.outcome, func.count())
                .where(
                    PlayerMutationReplayMetricORM.occurred_at >= start,
                    PlayerMutationReplayMetricORM.occurred_at < end,
                )
                .group_by(PlayerMutationReplayMetricORM.outcome)
            )
        ).all()
        counts = {str(outcome): int(count or 0) for outcome, count in rows}
        return {
            "replay_hits": counts.get("replay_hit", 0),
            "key_conflicts": counts.get("key_conflict", 0),
            "first_commits": counts.get("first_commit", 0),
        }
