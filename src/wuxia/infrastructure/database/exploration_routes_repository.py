"""Persistence helpers for owner-scoped authored exploration routes."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.infrastructure.database.orm.exploration_routes import ExplorationRouteORM


async def list_routes_for_sect_site(
    session: AsyncSession, *, sect_id: uuid.UUID, site_id: uuid.UUID
) -> list[ExplorationRouteORM]:
    rows = await session.scalars(
        select(ExplorationRouteORM)
        .where(
            ExplorationRouteORM.sect_id == sect_id,
            ExplorationRouteORM.site_id == site_id,
        )
        .order_by(ExplorationRouteORM.created_at, ExplorationRouteORM.id)
    )
    return list(rows.all())


async def record_exploration_route(
    session: AsyncSession,
    *,
    sect_id: uuid.UUID,
    site_id: uuid.UUID,
    author_player_id: uuid.UUID,
    detection_kind: str | None = None,
    detection_threshold: int | None = None,
    detection_fact: dict[str, object] | None = None,
) -> ExplorationRouteORM:
    authored_at = datetime.now(UTC) if detection_kind is not None else None
    detection_fact_id = uuid.uuid4() if detection_kind is not None else None
    await session.execute(
        insert(ExplorationRouteORM)
        .values(
            id=uuid.uuid4(),
            sect_id=sect_id,
            site_id=site_id,
            author_player_id=author_player_id,
            route_version=1,
            base_duration_seconds=900,
            traversable=True,
            detection_kind=detection_kind,
            detection_threshold=detection_threshold,
            detection_fact_id=detection_fact_id,
            detection_fact=detection_fact,
            detection_author_player_id=author_player_id if detection_kind is not None else None,
            detection_authored_at=authored_at,
            created_at=datetime.now(UTC),
        )
        .on_conflict_do_nothing(constraint="uq_exploration_routes_sect_site")
    )
    route = (
        await session.execute(
            select(ExplorationRouteORM).where(
                ExplorationRouteORM.sect_id == sect_id,
                ExplorationRouteORM.site_id == site_id,
            ).with_for_update()
        )
    ).scalar_one()
    if route.detection_kind is not None and detection_kind is not None and (
        route.detection_kind != detection_kind
        or route.detection_threshold != detection_threshold
        or route.detection_fact != detection_fact
    ):
        from wuxia.core.api_errors import ApiError

        raise ApiError(
            code="ROUTE_DETECTION_ALREADY_AUTHORED",
            message="This route already has a different immutable detection source.",
            status=409,
        )
    if detection_kind is not None and route.detection_kind is None:
        route.detection_kind = detection_kind
        route.detection_threshold = detection_threshold
        route.detection_fact_id = detection_fact_id
        route.detection_fact = detection_fact
        route.detection_author_player_id = author_player_id
        route.detection_authored_at = authored_at
        await session.flush()
    return route

