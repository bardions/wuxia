"""Idempotent persistence and visibility-scoped reads for historical sites."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.domain.sites.source_predicates import SiteCandidate
from wuxia.infrastructure.database.orm.historical_sites import HistoricalSiteORM


async def record_site_candidate(
    session: AsyncSession, candidate: SiteCandidate, *, origin_sect_id: uuid.UUID | None
) -> HistoricalSiteORM:
    """Insert once per replay key; a replay returns the existing row unchanged."""
    await session.execute(
        insert(HistoricalSiteORM)
        .values(
            id=uuid.uuid4(),
            source_event_id=candidate.source_event_id,
            site_kind=candidate.site_kind.value,
            source_subject_id=candidate.source_subject_id,
            region_id=candidate.region_id,
            origin_sect_id=origin_sect_id,
            visibility_scope=candidate.visibility_scope.value,
            resolution_profile=(
                candidate.resolution_profile.to_payload()
                if candidate.resolution_profile is not None
                else None
            ),
            created_at=datetime.now(UTC),
        )
        .on_conflict_do_nothing(constraint="uq_historical_sites_replay_key")
    )
    return (
        await session.execute(
            select(HistoricalSiteORM).where(
                HistoricalSiteORM.source_event_id == candidate.source_event_id,
                HistoricalSiteORM.site_kind == candidate.site_kind.value,
                HistoricalSiteORM.source_subject_id == candidate.source_subject_id,
            )
        )
    ).scalar_one()


async def list_sites_for_sect(session: AsyncSession, sect_id: uuid.UUID) -> list[HistoricalSiteORM]:
    """Owner scope: a sect sees its own sites plus regional/world-visible ones."""
    rows = await session.execute(
        select(HistoricalSiteORM).where(
            (HistoricalSiteORM.origin_sect_id == sect_id)
            | (HistoricalSiteORM.visibility_scope.in_(("regional", "world")))
        )
    )
    return list(rows.scalars())


async def get_visible_site_for_sect(
    session: AsyncSession, *, sect_id: uuid.UUID, site_id: uuid.UUID
) -> HistoricalSiteORM | None:
    row = await session.execute(
        select(HistoricalSiteORM).where(
            HistoricalSiteORM.id == site_id,
            (HistoricalSiteORM.origin_sect_id == sect_id)
            | (HistoricalSiteORM.visibility_scope.in_(("regional", "world"))),
        )
    )
    return row.scalar_one_or_none()
