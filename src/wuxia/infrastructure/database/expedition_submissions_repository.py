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


async def get_expedition_submission_by_key(
    session: AsyncSession, *, player_id: uuid.UUID, idempotency_key: str
) -> ExpeditionSubmissionORM | None:
    return await session.scalar(
        select(ExpeditionSubmissionORM).where(
            ExpeditionSubmissionORM.player_id == player_id,
            ExpeditionSubmissionORM.idempotency_key == idempotency_key,
        )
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
    recovery_agent_id: uuid.UUID | None = None,
    route_id: uuid.UUID | None = None,
    route_version: int | None = None,
    route_snapshot: dict[str, object] | None = None,
    detector_agent_id: uuid.UUID | None = None,
    detection_snapshot: dict[str, object] | None = None,
    survival_snapshot: dict[str, object] | None = None,
    traversal_expected_return_at: datetime | None = None,
) -> ExpeditionSubmissionORM:
    await session.execute(
        insert(ExpeditionSubmissionORM)
        .values(
            id=uuid.uuid4(),
            player_id=player_id,
            sect_id=sect_id,
            site_id=site_id,
            leader_agent_id=leader_agent_id,
            recovery_agent_id=recovery_agent_id,
            route_id=route_id,
            route_version=route_version,
            route_snapshot=route_snapshot,
            detector_agent_id=detector_agent_id,
            detection_snapshot=detection_snapshot,
            survival_snapshot=survival_snapshot,
            traversal_status="pending" if route_id is not None else None,
            traversal_expected_return_at=traversal_expected_return_at,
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
