"""Replay-safe persistence for explicit expedition roster submissions."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.infrastructure.database.orm.expedition_submissions import ExpeditionSubmissionORM


async def list_expedition_submissions(
    session: AsyncSession,
    *,
    player_id: uuid.UUID,
    sect_id: uuid.UUID,
    limit: int = 50,
) -> list[ExpeditionSubmissionORM]:
    return list(
        (
            await session.scalars(
                select(ExpeditionSubmissionORM)
                .where(
                    ExpeditionSubmissionORM.player_id == player_id,
                    ExpeditionSubmissionORM.sect_id == sect_id,
                )
                .order_by(ExpeditionSubmissionORM.submitted_at.desc())
                .limit(max(1, min(limit, 100)))
            )
        ).all()
    )


async def record_expedition_submission(
    session: AsyncSession,
    *,
    player_id: uuid.UUID,
    sect_id: uuid.UUID,
    site_id: uuid.UUID,
    leader_agent_id: uuid.UUID,
    member_agent_ids: list[uuid.UUID],
    strategy: str,
    idempotency_key: str,
    request_hash: str,
) -> ExpeditionSubmissionORM:
    await session.execute(
        insert(ExpeditionSubmissionORM)
        .values(
            id=uuid.uuid4(),
            player_id=player_id,
            sect_id=sect_id,
            site_id=site_id,
            leader_agent_id=leader_agent_id,
            member_agent_ids=[str(agent_id) for agent_id in member_agent_ids],
            strategy=strategy,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
            status="submitted",
            resolution_status="pending",
            submitted_at=datetime.now(UTC),
        )
        .on_conflict_do_nothing(constraint="uq_expedition_submissions_player_key")
    )
    return (
        await session.execute(
            select(ExpeditionSubmissionORM).where(
                ExpeditionSubmissionORM.player_id == player_id,
                ExpeditionSubmissionORM.idempotency_key == idempotency_key,
            )
        )
    ).scalar_one()
