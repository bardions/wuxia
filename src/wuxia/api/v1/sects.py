"""Sect-level culture selection and persistence endpoints."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from wuxia.api.dependencies import AuthSvc, CurrentPrincipal, DB, enforce_sect_ownership
from wuxia.api.schemas import (
    SectEvolutionDiscoveryRead,
    SectEvolutionRead,
    SectSummary,
    build_sect_evolution_read,
    build_sect_summary,
)
from wuxia.core.api_errors import ApiError
from wuxia.domain.culture.seed_data import CULTURE_PACKS
from wuxia.domain.events.models import EventType
from wuxia.domain.sect.models import MasteryEvolutionTier, SectEvolutionStage
from wuxia.infrastructure.database.orm.culture_packs import CulturePackORM, SectCultureORM
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.sects import SectORM

router = APIRouter()


class SectCultureRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    sect_id: uuid.UUID
    culture_slug: str
    locale: str
    display_name: str
    theme: str


class SectCultureSelectionRequest(BaseModel):
    sect_id: uuid.UUID
    culture_slug: str
    locale: str | None = None


class SectNameUpdateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)


@router.patch("/{sect_id}/name", response_model=SectSummary)
async def update_sect_name(
    sect_id: uuid.UUID,
    payload: SectNameUpdateRequest,
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
) -> SectSummary:
    await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=sect_id)
    sect = await session.get(SectORM, sect_id)
    if sect is None:
        raise ApiError(
            code="SECT_NOT_FOUND",
            message=f"Sect '{sect_id}' was not found",
            status=404,
        )

    clean_name = payload.name.strip()
    if not clean_name or len(clean_name) < 2:
        raise ApiError(
            code="INVALID_SECT_NAME",
            message="Sect name must be at least 2 characters.",
            status=422,
        )

    if clean_name != sect.name:
        existing = await session.scalar(select(SectORM.id).where(SectORM.name == clean_name))
        if existing is not None:
            raise ApiError(
                code="SECT_NAME_EXISTS",
                message=f"A sect named '{clean_name}' already exists. Please choose a different name.",
                status=409,
            )
        sect.name = clean_name
        await session.flush()

    return build_sect_summary(sect)


@router.get("/{sect_id}/evolution", response_model=SectEvolutionRead)
async def get_sect_evolution(
    sect_id: uuid.UUID,
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
) -> SectEvolutionRead:
    await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=sect_id)
    sect = await session.get(SectORM, sect_id)
    if sect is None:
        raise ApiError(
            code="SECT_NOT_FOUND",
            message=f"Sect '{sect_id}' was not found",
            status=404,
        )
    recent_events = (
        await session.execute(
            select(EventORM)
            .where(
                EventORM.sect_id == sect_id,
                EventORM.event_type == EventType.DISCOVERY,
            )
            .order_by(EventORM.occurred_at.desc(), EventORM.id.desc())
            .limit(12)
        )
    ).scalars().all()
    recent_discoveries = [_build_discovery_read(event) for event in recent_events if _is_sect_evolution_discovery(event)]
    return build_sect_evolution_read(sect, recent_discoveries=recent_discoveries)


def _is_sect_evolution_discovery(event: EventORM) -> bool:
    return isinstance(event.context, dict) and event.context.get("system") == "sect_evolution"


def _build_discovery_read(event: EventORM) -> SectEvolutionDiscoveryRead:
    stage_raw = event.context.get("stage") if isinstance(event.context, dict) else None
    try:
        stage = SectEvolutionStage(stage_raw)
    except (TypeError, ValueError):
        stage = SectEvolutionStage.LATENT
    return SectEvolutionDiscoveryRead(
        event_id=event.id,
        occurred_at=event.occurred_at,
        stage=stage,
        prior_stage=_parse_stage(event.context.get("prior_stage") if isinstance(event.context, dict) else None),
        discovery_type=str(event.context.get("discovery_type", "discovery")),
        is_drift=bool(event.context.get("is_drift", False)),
        mastery=event.context.get("mastery") if isinstance(event.context.get("mastery"), str) else None,
        composite_identity=(
            event.context.get("composite_identity")
            if isinstance(event.context.get("composite_identity"), str)
            else None
        ),
        identity_key=event.context.get("identity_key") if isinstance(event.context.get("identity_key"), str) else None,
        identity_kind=event.context.get("identity_kind") if isinstance(event.context.get("identity_kind"), str) else None,
        identity_name=event.context.get("identity_name") if isinstance(event.context.get("identity_name"), str) else None,
        tradition_score=float(event.context.get("tradition_score", 0.0) or 0.0),
        mastery_tier=_parse_mastery_tier(event.context.get("mastery_tier")),
        prior_mastery_tier=_parse_optional_mastery_tier(event.context.get("prior_mastery_tier")),
        hall_key=event.context.get("hall_key") if isinstance(event.context.get("hall_key"), str) else None,
        hall_name=event.context.get("hall_name") if isinstance(event.context.get("hall_name"), str) else None,
        milestone_event=(
            event.context.get("milestone_event")
            if isinstance(event.context.get("milestone_event"), str)
            else None
        ),
        school_key=event.context.get("school_key") if isinstance(event.context.get("school_key"), str) else None,
        school_name=event.context.get("school_name") if isinstance(event.context.get("school_name"), str) else None,
        tradition_key=event.context.get("tradition_key") if isinstance(event.context.get("tradition_key"), str) else None,
        tradition_name=event.context.get("tradition_name") if isinstance(event.context.get("tradition_name"), str) else None,
        summary=str(event.context.get("summary", "Sect evolution discovery recorded.")),
    )


def _parse_stage(value: object) -> SectEvolutionStage | None:
    if value is None:
        return None
    try:
        return SectEvolutionStage(value)
    except (TypeError, ValueError):
        return None


def _parse_mastery_tier(value: object) -> MasteryEvolutionTier:
    try:
        return MasteryEvolutionTier(value)
    except (TypeError, ValueError):
        return MasteryEvolutionTier.INDIVIDUAL


def _parse_optional_mastery_tier(value: object) -> MasteryEvolutionTier | None:
    if value is None:
        return None
    try:
        return MasteryEvolutionTier(value)
    except (TypeError, ValueError):
        return None


@router.get("/{sect_id}/identity-history", response_model=list[SectEvolutionDiscoveryRead])
async def get_sect_identity_history(
    sect_id: uuid.UUID,
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
    limit: int = Query(default=25, ge=1, le=100),
) -> list[SectEvolutionDiscoveryRead]:
    await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=sect_id)
    sect = await session.get(SectORM, sect_id)
    if sect is None:
        raise ApiError(
            code="SECT_NOT_FOUND",
            message=f"Sect '{sect_id}' was not found",
            status=404,
        )
    events = (
        await session.execute(
            select(EventORM)
            .where(
                EventORM.sect_id == sect_id,
                EventORM.event_type == EventType.DISCOVERY,
            )
            .order_by(EventORM.occurred_at.desc(), EventORM.id.desc())
            .limit(limit)
        )
    ).scalars().all()
    return [_build_discovery_read(event) for event in events if _is_sect_evolution_discovery(event)]


@router.get("/culture", response_model=SectCultureRead | None)
async def get_sect_culture(
    sect_id: uuid.UUID,
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
) -> SectCultureRead | None:
    await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=sect_id)
    row = await session.scalar(select(SectCultureORM).where(SectCultureORM.sect_id == sect_id))
    if row is None:
        return None
    pack = await session.get(CulturePackORM, row.culture_pack_id)
    if pack is None:
        return None
    return SectCultureRead(
        sect_id=row.sect_id,
        culture_slug=pack.slug,
        locale=row.locale_code,
        display_name=pack.display_name,
        theme=pack.theme,
    )


@router.get("/culture/options", response_model=list[SectCultureRead])
async def list_culture_options(
    sect_id: uuid.UUID,
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
) -> list[SectCultureRead]:
    await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=sect_id)
    rows = await session.execute(select(CulturePackORM).where(CulturePackORM.is_active.is_(True)))
    return [
        SectCultureRead(
            sect_id=sect_id,
            culture_slug=pack.slug,
            locale=pack.default_locale,
            display_name=pack.display_name,
            theme=pack.theme,
        )
        for pack in rows.scalars().all()
    ]


@router.post("/culture", response_model=SectCultureRead, status_code=status.HTTP_201_CREATED)
async def set_sect_culture(
    payload: SectCultureSelectionRequest,
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
) -> SectCultureRead:
    await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=payload.sect_id)
    if payload.culture_slug not in CULTURE_PACKS:
        raise ApiError(
            code="CULTURE_PACK_NOT_FOUND",
            message=f"Unknown culture pack '{payload.culture_slug}'",
            status=404,
        )

    sect = await session.get(SectORM, payload.sect_id)
    if sect is None:
        raise ApiError(
            code="SECT_NOT_FOUND",
            message=f"Sect '{payload.sect_id}' was not found",
            status=404,
        )

    pack = await session.scalar(select(CulturePackORM).where(CulturePackORM.slug == payload.culture_slug))
    if pack is None:
        raise ApiError(
            code="CULTURE_PACK_NOT_CONFIGURED",
            message=f"Culture pack '{payload.culture_slug}' is not configured",
            status=404,
        )

    locale = payload.locale or pack.default_locale
    existing = await session.scalar(select(SectCultureORM).where(SectCultureORM.sect_id == payload.sect_id))
    if existing is not None:
        existing.culture_pack_id = pack.id
        existing.locale_code = locale
        existing.variant_seed = existing.variant_seed or payload.culture_slug
        await session.flush()
        row = existing
    else:
        row = SectCultureORM(
            sect_id=payload.sect_id,
            culture_pack_id=pack.id,
            locale_code=locale,
            variant_seed=payload.culture_slug,
        )
        session.add(row)
        await session.flush()

    return SectCultureRead(
        sect_id=row.sect_id,
        culture_slug=pack.slug,
        locale=row.locale_code,
        display_name=pack.display_name,
        theme=pack.theme,
    )
