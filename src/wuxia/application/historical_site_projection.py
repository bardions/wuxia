"""Outbox projection for committed archive-fire facts; no producer invokes it yet."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, Literal, overload

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.application.historical_site_service import HistoricalSiteService
from wuxia.application.site_origin_producer import SiteOriginEventProducer
from wuxia.domain.sites.lifecycle import SiteOriginFamily
from wuxia.domain.sites.source_predicates import (
    ArchiveDestroyed,
    DestructionLevel,
    DisasterType,
    ImpactState,
    KnowledgeLossProfile,
    SiteArtifactProfile,
    SiteDangerTier,
    SiteRejection,
    SiteResolutionProfile,
    VisibilityScope,
    WorldDisasterOccurred,
    evaluate_archive_fire,
)
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM, WorldEventORM


class InvalidArchiveFirePayload(ValueError):
    pass


@overload
def _uuid(value: object, field: str, *, optional: Literal[False] = False) -> uuid.UUID: ...


@overload
def _uuid(value: object, field: str, *, optional: Literal[True]) -> uuid.UUID | None: ...


def _uuid(value: object, field: str, *, optional: bool = False) -> uuid.UUID | None:
    if value is None and optional:
        return None
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError, AttributeError) as exc:
        raise InvalidArchiveFirePayload(f"invalid {field}") from exc


def _enum(enum_type: type, value: Any, field: str) -> Any:
    try:
        return enum_type(value)
    except (ValueError, TypeError) as exc:
        raise InvalidArchiveFirePayload(f"invalid {field}") from exc


def _parse_resolution_profile(value: Any) -> SiteResolutionProfile | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        raise InvalidArchiveFirePayload("invalid resolution_profile")
    try:
        discovered_at = datetime.fromisoformat(str(value["discovered_at"]))
        artifacts_data = value["artifacts"]
        if not isinstance(artifacts_data, list):
            raise TypeError
        artifacts = tuple(
            SiteArtifactProfile(
                id=_uuid(item.get("id"), "resolution_profile.artifacts.id"),
                name=str(item["name"]),
                mastery_affinity=str(item["mastery_affinity"]),
                prestige_value=float(item["prestige_value"]),
                lore_summary=str(item["lore_summary"]),
                lineage_fragment=(
                    str(item["lineage_fragment"])
                    if item.get("lineage_fragment") is not None
                    else None
                ),
            )
            for item in artifacts_data
            if isinstance(item, dict)
        )
        if len(artifacts) != len(artifacts_data):
            raise TypeError
        return SiteResolutionProfile(
            site_name=str(value["site_name"]),
            danger_tier=_enum(
                SiteDangerTier, value["danger_tier"], "resolution_profile.danger_tier"
            ),
            primary_affinity=str(value["primary_affinity"]),
            base_required_power=float(value["base_required_power"]),
            discovered_at=discovered_at,
            artifacts=artifacts,
            investigation_progress=float(value["investigation_progress"]),
            schema_version=int(value.get("schema_version", 1)),
        )
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        raise InvalidArchiveFirePayload("missing or invalid resolution_profile fields") from exc


def _parse_payload(
    payload: dict[str, Any],
) -> tuple[WorldDisasterOccurred, ArchiveDestroyed, uuid.UUID]:
    try:
        disaster_data = payload["disaster"]
        impact_data = payload["archive_impact"]
        profile_data = impact_data.get("knowledge_loss_profile", {})
        if (
            not isinstance(disaster_data, dict)
            or not isinstance(impact_data, dict)
            or not isinstance(profile_data, dict)
        ):
            raise TypeError
        certainty = float(profile_data.get("certainty", 1.0))
        records_lost = int(impact_data.get("records_lost", 0))
        records_recovered = int(impact_data.get("records_recovered", 0))
        if not 0.0 <= certainty <= 1.0 or records_lost < 0 or records_recovered < 0:
            raise ValueError("invalid impact values")
        profile = KnowledgeLossProfile(
            discoveries_lost=tuple(
                _uuid(value, "knowledge_loss_profile.discoveries_lost")
                for value in profile_data.get("discoveries_lost", [])
            ),
            fragments_survived=tuple(
                _uuid(value, "knowledge_loss_profile.fragments_survived")
                for value in profile_data.get("fragments_survived", [])
            ),
            certainty=certainty,
        )
        disaster = WorldDisasterOccurred(
            id=_uuid(disaster_data.get("id"), "disaster.id"),
            disaster_type=_enum(
                DisasterType, disaster_data.get("disaster_type"), "disaster.disaster_type"
            ),
            region_id=_uuid(disaster_data.get("region_id"), "disaster.region_id", optional=True),
            site_id=_uuid(disaster_data.get("site_id"), "disaster.site_id", optional=True),
            impact_state=_enum(
                ImpactState, disaster_data.get("impact_state"), "disaster.impact_state"
            ),
            root_event_id=_uuid(disaster_data.get("root_event_id"), "disaster.root_event_id"),
            visibility_scope=_enum(
                VisibilityScope,
                disaster_data.get("visibility_scope", VisibilityScope.PRIVATE.value),
                "disaster.visibility_scope",
            ),
            public_exposure=bool(disaster_data.get("public_exposure", False)),
        )
        impact = ArchiveDestroyed(
            archive_id=_uuid(impact_data.get("archive_id"), "archive_impact.archive_id"),
            root_disaster_id=_uuid(
                impact_data.get("root_disaster_id"), "archive_impact.root_disaster_id"
            ),
            destruction_level=_enum(
                DestructionLevel,
                impact_data.get("destruction_level"),
                "archive_impact.destruction_level",
            ),
            records_lost=records_lost,
            records_recovered=records_recovered,
            knowledge_loss_profile=profile,
            resolution_profile=_parse_resolution_profile(impact_data.get("resolution_profile")),
        )
        origin_sect_id = _uuid(payload.get("sect_id"), "sect_id")
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        if isinstance(exc, InvalidArchiveFirePayload):
            raise
        raise InvalidArchiveFirePayload("missing or invalid archive-fire payload fields") from exc
    return disaster, impact, origin_sect_id


async def project_archive_fire_outbox_row(session: AsyncSession, row: Any) -> bool:
    """Project a committed archive fire once; return False for a valid non-qualifier.

    The caller owns the transaction and must commit the site write and outbox state together.
    """
    if row.kind != "world.disaster.archive_destroyed":
        raise InvalidArchiveFirePayload("unexpected outbox kind")
    disaster, impact, _origin_sect_id = _parse_payload(row.payload)
    candidate = evaluate_archive_fire(disaster, impact)
    if isinstance(candidate, SiteRejection):
        projected = False
    else:
        site = await HistoricalSiteService(session).materialize_origin(
            source_event_id=disaster.id,
            family=SiteOriginFamily.DISASTER,
            resolution_profile=candidate.resolution_profile,
        )
        projected = site is not None
    row.status = "published"
    row.published_at = datetime.now(UTC)
    row.last_error = None
    row.next_retry_at = None
    row.leased_by = None
    row.processing_started_at = None
    row.lease_expires_at = None
    await session.flush()
    return projected


async def process_pending_archive_fire_projections(
    session: AsyncSession,
    *,
    limit: int = 25,
    worker_id: str = "historical-site-worker",
    lease_seconds: int = 60,
) -> int:
    """Consume archive-impact rows using savepoints under the caller's transaction."""
    if limit <= 0:
        return 0
    now = datetime.now(UTC)
    rows = (
        (
            await session.execute(
                select(EventOutboxORM)
                .where(
                    EventOutboxORM.kind == "world.disaster.archive_destroyed",
                    or_(
                        EventOutboxORM.status == "pending",
                        and_(
                            EventOutboxORM.status == "failed",
                            EventOutboxORM.next_retry_at.is_not(None),
                            EventOutboxORM.next_retry_at <= now,
                        ),
                    ),
                )
                .order_by(EventOutboxORM.created_at.asc())
                .with_for_update(skip_locked=True)
                .limit(limit)
            )
        )
        .scalars()
        .all()
    )

    lease_expires_at = now + timedelta(seconds=max(1, lease_seconds))
    for row in rows:
        row.status = "processing"
        row.leased_by = worker_id
        row.processing_started_at = now
        row.lease_expires_at = lease_expires_at
    await session.flush()

    processed = 0
    for row in rows:
        try:
            async with session.begin_nested():
                await project_archive_fire_outbox_row(session, row)
            processed += 1
        except Exception as exc:  # noqa: BLE001
            row.retry_count += 1
            row.last_error = str(exc)[:500]
            row.leased_by = None
            row.processing_started_at = None
            row.lease_expires_at = None
            if row.retry_count >= row.max_retries:
                row.status = "dead_letter"
                row.dead_lettered_at = datetime.now(UTC)
                row.next_retry_at = None
            else:
                row.status = "failed"
                row.next_retry_at = datetime.now(UTC) + timedelta(
                    minutes=min(2 ** max(row.retry_count - 1, 0), 60)
                )
    await session.flush()
    return processed


async def process_pending_site_origin_projections(
    session: AsyncSession,
    *,
    limit: int = 25,
    worker_id: str = "historical-site-origin-worker",
    lease_seconds: int = 60,
    source_event_ids: tuple[uuid.UUID, ...] | None = None,
) -> int:
    """Project explicit verified-discovery, collapse, war, and migration origins."""
    origin_kinds = {
        "historical_site.origin.discovery": SiteOriginFamily.DISCOVERY,
        "historical_site.origin.collapse": SiteOriginFamily.COLLAPSE,
        "historical_site.origin.war": SiteOriginFamily.WAR,
        "historical_site.origin.migration": SiteOriginFamily.MIGRATION,
    }
    source_kinds = {
        "discovery.verified": SiteOriginFamily.DISCOVERY,
        "sect.collapse": SiteOriginFamily.COLLAPSE,
        "war.resolved": SiteOriginFamily.WAR,
        "migration.settled": SiteOriginFamily.MIGRATION,
    }
    accepted_kinds = (*origin_kinds, *source_kinds)
    if limit <= 0:
        return 0
    if source_event_ids is not None and not source_event_ids:
        return 0
    now = datetime.now(UTC)
    statement = select(EventOutboxORM).where(
        EventOutboxORM.kind.in_(accepted_kinds),
        or_(
            EventOutboxORM.status == "pending",
            and_(
                EventOutboxORM.status == "failed",
                EventOutboxORM.next_retry_at.is_not(None),
                EventOutboxORM.next_retry_at <= now,
            ),
        ),
    )
    if source_event_ids is not None:
        statement = statement.where(EventOutboxORM.event_id.in_(source_event_ids))
    rows = (
        (
            await session.execute(
                statement.order_by(EventOutboxORM.created_at.asc())
                .with_for_update(skip_locked=True)
                .limit(limit)
            )
        )
        .scalars()
        .all()
    )
    lease_expires_at = now + timedelta(seconds=max(1, lease_seconds))
    for row in rows:
        row.status = "processing"
        row.leased_by = worker_id
        row.processing_started_at = now
        row.lease_expires_at = lease_expires_at
    await session.flush()

    processed = 0
    for row in rows:
        try:
            async with session.begin_nested():
                source = await session.scalar(
                    select(WorldEventORM).where(WorldEventORM.event_id == row.event_id)
                )
                if source is None:
                    raise InvalidArchiveFirePayload("site origin source event is missing")
                if row.kind in source_kinds:
                    origin_event_id = await SiteOriginEventProducer(session).emit_from_source(
                        source
                    )
                    if origin_event_id is None:
                        row.status = "published"
                        row.published_at = datetime.now(UTC)
                        row.last_error = "source facts did not qualify for a historical site"
                        row.next_retry_at = None
                        row.leased_by = None
                        row.processing_started_at = None
                        row.lease_expires_at = None
                        processed += 1
                        continue
                    source = await session.scalar(
                        select(WorldEventORM).where(WorldEventORM.event_id == origin_event_id)
                    )
                    if source is None:
                        raise InvalidArchiveFirePayload("derived site-origin event is missing")
                    family = source_kinds[row.kind]
                else:
                    family = origin_kinds[row.kind]
                site = await HistoricalSiteService(session).materialize_origin(
                    source_event_id=source.event_id,
                    family=family,
                    resolution_profile=_parse_resolution_profile(
                        (source.payload.get("site_origin_facts") or {}).get("resolution_profile")
                    ),
                )
                if site is None:
                    row.status = "published"
                    row.published_at = datetime.now(UTC)
                    row.last_error = "source facts did not qualify for a historical site"
                else:
                    row.status = "published"
                    row.published_at = datetime.now(UTC)
                    row.last_error = None
                row.next_retry_at = None
                row.leased_by = None
                row.processing_started_at = None
                row.lease_expires_at = None
            processed += 1
        except Exception as exc:  # noqa: BLE001
            row.retry_count += 1
            row.last_error = str(exc)[:500]
            row.leased_by = None
            row.processing_started_at = None
            row.lease_expires_at = None
            if row.retry_count >= row.max_retries:
                row.status = "dead_letter"
                row.dead_lettered_at = datetime.now(UTC)
                row.next_retry_at = None
            else:
                row.status = "failed"
                row.next_retry_at = datetime.now(UTC) + timedelta(
                    minutes=min(2 ** max(row.retry_count - 1, 0), 60)
                )
    await session.flush()
    return processed
