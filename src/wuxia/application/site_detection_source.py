"""Read explicit detection rules from canonical sources; never infer danger."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.domain.agents.route_detection import (
    active_site_hazard_fact,
    site_origin_detection_fact,
    source_detection_threshold,
)
from wuxia.infrastructure.database.orm.historical_sites import HistoricalSiteORM
from wuxia.infrastructure.database.orm.world_events import WorldEventORM


async def canonical_site_detection(
    session: AsyncSession, *, site: HistoricalSiteORM, sect_id: uuid.UUID, kind: str
) -> tuple[dict[str, object], int]:
    if kind == "clue":
        source = await session.scalar(
            select(WorldEventORM).where(WorldEventORM.event_id == site.source_event_id)
        )
        if source is None:
            raise ValueError("Canonical site origin is missing.")
        fact = site_origin_detection_fact(
            source_event_id=source.event_id,
            source_event_kind=source.kind,
            source_sect_id=source.sect_id,
            source_payload=source.payload,
            sect_id=sect_id,
            subject_id=site.source_subject_id,
            region_id=site.region_id,
            origin_family=site.origin_family,
            visibility_scope=site.visibility_scope,
        )
        return fact, source_detection_threshold(source.payload["site_origin_facts"])
    if kind != "hazard":
        raise ValueError("Unsupported detection kind.")
    source = await session.scalar(
        select(WorldEventORM)
        .where(
            WorldEventORM.kind == "historical_site.hazard_recorded",
            WorldEventORM.sect_id == sect_id,
            WorldEventORM.payload["site_hazard_facts"]["site_id"].astext == str(site.id),
        )
        .order_by(WorldEventORM.occurred_at.desc(), WorldEventORM.stream_version.desc())
        .limit(1)
    )
    if source is None:
        raise ValueError("Canonical active hazard is missing.")
    fact = active_site_hazard_fact(
        source_event_id=source.event_id,
        source_event_kind=source.kind,
        source_sect_id=source.sect_id,
        source_payload=source.payload,
        sect_id=sect_id,
        site_id=site.id,
        subject_id=site.source_subject_id,
        region_id=site.region_id,
        visibility_scope=site.visibility_scope,
    )
    return fact, source_detection_threshold(source.payload["site_hazard_facts"])
