"""Authenticated diplomacy and historical archive read routes."""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import UTC, date, datetime

from fastapi import APIRouter, Header
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import aliased

from wuxia.api.dependencies import DB, AuthSvc, CurrentPrincipal, enforce_sect_ownership
from wuxia.core.api_errors import ApiError
from wuxia.domain.diplomacy.treaties import TreatyKind, propose_treaty
from wuxia.domain.events.models import EventType
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.realm_history import (
    RegionalLandmarkInfluenceORM,
    RegionalLandmarkORM,
    SeasonalRealmSnapshotORM,
    TreatyORM,
)
from wuxia.infrastructure.database.orm.rival_sects import (
    InterSectRelationORM,
    RivalSectDailyEventORM,
    RivalSectORM,
)
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM

router = APIRouter()


class TreatyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    kind: str
    initiator_sect_id: uuid.UUID
    initiator_sect_name: str
    target_sect_id: uuid.UUID
    target_sect_name: str
    status: str
    proposed_at: datetime
    expires_at: datetime
    duration_days: int
    days_remaining: int
    shared_mastery: str | None
    trade_yield_bonus: float
    breach_penalty_score: int
    notes: str


class LandmarkShareRead(BaseModel):
    sect_name: str
    sect_id: uuid.UUID
    share_percentage: float
    is_player: bool


class LandmarkRead(BaseModel):
    landmark_id: uuid.UUID
    landmark_name: str
    region_name: str
    dominant_affinity: str
    status: str
    dominant_sect_name: str | None = None
    dominant_sect_id: uuid.UUID | None = None
    sect_influence_shares: list[LandmarkShareRead] = []
    base_prestige_gravity: float


class SeasonalSnapshotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    simulation_day: int
    year: int
    season: str
    sect_records: list[object]
    landmark_influence_maps: list[object]
    major_milestone_headlines: list[object]
    realm_chronicle: str
    created_at: datetime


class RivalSectRelationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    rival_id: uuid.UUID
    rival_name: str
    tier: str
    doctrine: str
    disposition: str
    relation_score: int
    trust_score: int
    trade_openness: float
    espionage_pressure: float
    competition_focus: float
    martial_pressure: float
    last_contact_at: datetime | None = None
    latest_event_simulation_date: date | None = None
    latest_event_headline: str | None = None
    latest_event_summary: str | None = None


class WorldFeedItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    feed_type: str
    title: str
    summary: str
    provenance_event_id: str | None = None
    provenance_system: str
    occurred_at: datetime
    suggested_action: str | None = None
    suggested_action_target: str | None = None


class TreatyProposalRequest(BaseModel):
    initiator_sect_id: uuid.UUID
    target_sect_id: uuid.UUID
    kind: TreatyKind
    duration_days: int = 30
    shared_mastery: str | None = None


@router.get("/diplomacy/treaties", response_model=list[TreatyRead], tags=["diplomacy"])
async def list_treaties(
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
    sect_id: uuid.UUID | None = None,
) -> list[TreatyRead]:
    if sect_id is not None:
        await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=sect_id)
        scope = (TreatyORM.initiator_sect_id == sect_id) | (TreatyORM.target_sect_id == sect_id)
    else:
        owned_ids = select(SectORM.id).where(SectORM.player_id == principal.player_id)
        scope = (TreatyORM.initiator_sect_id.in_(owned_ids)) | (
            TreatyORM.target_sect_id.in_(owned_ids)
        )

    initiator = aliased(SectORM)
    target = aliased(SectORM)
    rows = (
        await session.execute(
            select(TreatyORM, initiator.name, target.name)
            .join(initiator, initiator.id == TreatyORM.initiator_sect_id)
            .join(target, target.id == TreatyORM.target_sect_id)
            .where(scope)
            .order_by(TreatyORM.expires_at.asc(), TreatyORM.id.asc())
        )
    ).all()
    now = datetime.now(tz=UTC)
    return [
        TreatyRead(
            id=treaty.id,
            kind=treaty.kind,
            initiator_sect_id=treaty.initiator_sect_id,
            initiator_sect_name=initiator_name,
            target_sect_id=treaty.target_sect_id,
            target_sect_name=target_name,
            status=treaty.status,
            proposed_at=treaty.proposed_at,
            expires_at=treaty.expires_at,
            duration_days=treaty.duration_days,
            days_remaining=max(0, (treaty.expires_at - now).days),
            shared_mastery=treaty.shared_mastery,
            trade_yield_bonus=treaty.trade_yield_bonus,
            breach_penalty_score=treaty.breach_penalty_score,
            notes=treaty.notes,
        )
        for treaty, initiator_name, target_name in rows
    ]


@router.post(
    "/diplomacy/treaties/propose", response_model=TreatyRead, status_code=201, tags=["diplomacy"]
)
async def propose_diplomatic_treaty(
    payload: TreatyProposalRequest,
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> TreatyRead:
    if not idempotency_key or not idempotency_key.strip():
        raise ApiError(
            code="IDEMPOTENCY_KEY_REQUIRED", message="Idempotency-Key is required.", status=400
        )
    await enforce_sect_ownership(
        service=auth_service,
        principal=principal,
        sect_id=payload.initiator_sect_id,
    )
    if payload.initiator_sect_id == payload.target_sect_id:
        raise ApiError(
            code="TREATY_SELF_TARGET",
            message="A sect cannot propose a treaty to itself.",
            status=422,
        )
    if payload.duration_days < 1 or payload.duration_days > 365:
        raise ApiError(
            code="INVALID_TREATY_DURATION",
            message="Treaty duration must be between 1 and 365 days.",
            status=422,
        )

    target = await session.get(SectORM, payload.target_sect_id)
    if target is None:
        raise ApiError(
            code="TARGET_SECT_NOT_FOUND", message="Target sect was not found.", status=404
        )
    request_body = payload.model_dump(mode="json")
    request_hash = hashlib.sha256(
        json.dumps(request_body, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    existing = await session.scalar(
        select(TreatyORM).where(
            TreatyORM.initiator_sect_id == payload.initiator_sect_id,
            TreatyORM.idempotency_key == idempotency_key,
        )
    )
    if existing is not None:
        expected_hash = next(
            (
                part.removeprefix("request_hash=")
                for part in existing.notes.split()
                if part.startswith("request_hash=")
            ),
            None,
        )
        if expected_hash is not None and expected_hash != request_hash:
            raise ApiError(
                code="IDEMPOTENCY_KEY_CONFLICT",
                message="Idempotency-Key was reused with a different treaty payload.",
                status=409,
            )
        return await _treaty_read_for_row(session, existing)

    relation = await session.scalar(
        select(InterSectRelationORM).where(
            InterSectRelationORM.player_sect_id == payload.initiator_sect_id,
            InterSectRelationORM.rival_sect_id == payload.target_sect_id,
        )
    )
    current_trust = relation.trust_score if relation is not None else 0
    now = datetime.now(tz=UTC)
    try:
        treaty = propose_treaty(
            kind=payload.kind,
            initiator_sect_id=payload.initiator_sect_id,
            target_sect_id=payload.target_sect_id,
            current_trust=current_trust,
            now=now,
            duration_days=payload.duration_days,
        )
    except ValueError as exc:
        raise ApiError(code="TREATY_TRUST_TOO_LOW", message=str(exc), status=409) from exc

    initiator = await session.get(SectORM, payload.initiator_sect_id)
    treaty_orm = TreatyORM(
        id=treaty.id,
        kind=treaty.kind.value,
        idempotency_key=idempotency_key,
        initiator_sect_id=treaty.initiator_sect_id,
        target_sect_id=treaty.target_sect_id,
        status=treaty.status.value,
        proposed_at=treaty.proposed_at,
        signed_at=treaty.signed_at,
        expires_at=treaty.expires_at,
        duration_days=treaty.duration_days,
        shared_mastery=treaty.shared_mastery,
        trade_yield_bonus=treaty.trade_yield_bonus,
        breach_penalty_score=treaty.breach_penalty_score,
        notes=f"{treaty.notes} request_hash={request_hash}",
        created_at=now,
    )
    session.add(treaty_orm)
    event = EventORM(
        sect_id=payload.initiator_sect_id,
        event_type=EventType.DIPLOMACY,
        severity=0.55,
        context={
            "system": "diplomacy",
            "treaty_id": str(treaty.id),
            "treaty_kind": treaty.kind.value,
            "target_sect_id": str(payload.target_sect_id),
            "target_sect_name": target.name,
            "summary": (
                f"{initiator.name if initiator else 'The sect'} "
                f"proposed a {treaty.kind.value} to {target.name}."
            ),
        },
        occurred_at=now,
    )
    session.add(event)
    session.add(
        EventOutboxORM(
            event_id=event.id,
            kind="diplomacy.treaty_proposed",
            idempotency_key=f"treaty-proposal:{payload.initiator_sect_id}:{idempotency_key}",
            payload={
                "treaty_id": str(treaty.id),
                "event_id": str(event.id),
                "request_hash": request_hash,
            },
            metadata_json={"system": "diplomacy"},
            status="pending",
            created_at=now,
        )
    )
    await session.flush()
    return await _treaty_read_for_row(session, treaty_orm)


async def _treaty_read_for_row(session: DB, treaty: TreatyORM) -> TreatyRead:
    initiator = await session.get(SectORM, treaty.initiator_sect_id)
    target = await session.get(SectORM, treaty.target_sect_id)
    return TreatyRead(
        id=treaty.id,
        kind=treaty.kind,
        initiator_sect_id=treaty.initiator_sect_id,
        initiator_sect_name=initiator.name if initiator else "Unknown sect",
        target_sect_id=treaty.target_sect_id,
        target_sect_name=target.name if target else "Unknown sect",
        status=treaty.status,
        proposed_at=treaty.proposed_at,
        expires_at=treaty.expires_at,
        duration_days=treaty.duration_days,
        days_remaining=max(0, (treaty.expires_at - datetime.now(tz=UTC)).days),
        shared_mastery=treaty.shared_mastery,
        trade_yield_bonus=treaty.trade_yield_bonus,
        breach_penalty_score=treaty.breach_penalty_score,
        notes=treaty.notes,
    )


@router.get("/diplomacy/landmarks", response_model=list[LandmarkRead], tags=["diplomacy"])
async def list_landmarks(
    session: DB,
    principal: CurrentPrincipal,
) -> list[LandmarkRead]:
    owned_sect_ids = {
        sect_id
        for sect_id in (
            await session.execute(
                select(SectORM.id).where(SectORM.player_id == principal.player_id)
            )
        )
        .scalars()
        .all()
        if isinstance(sect_id, uuid.UUID)
    }
    landmarks = (
        (
            await session.execute(
                select(RegionalLandmarkORM).order_by(RegionalLandmarkORM.region_name.asc())
            )
        )
        .scalars()
        .all()
    )
    influence_rows = (
        await session.execute(
            select(RegionalLandmarkInfluenceORM, SectORM.name)
            .join(SectORM, SectORM.id == RegionalLandmarkInfluenceORM.sect_id)
            .order_by(RegionalLandmarkInfluenceORM.calculated_at.desc())
        )
    ).all()
    shares_by_landmark: dict[uuid.UUID, list[LandmarkShareRead]] = {}
    status_by_landmark: dict[uuid.UUID, str] = {}
    for influence, sect_name in influence_rows:
        shares_by_landmark.setdefault(influence.landmark_id, []).append(
            LandmarkShareRead(
                sect_name=sect_name,
                sect_id=influence.sect_id,
                share_percentage=influence.share_percentage,
                is_player=influence.sect_id in owned_sect_ids,
            )
        )
        status_by_landmark.setdefault(influence.landmark_id, influence.status)
    reads: list[LandmarkRead] = []
    for landmark in landmarks:
        shares = shares_by_landmark.get(landmark.id, [])
        shares.sort(key=lambda share: (-share.share_percentage, str(share.sect_id)))
        dominant = shares[0] if shares else None
        reads.append(
            LandmarkRead(
                landmark_id=landmark.id,
                landmark_name=landmark.name,
                region_name=landmark.region_name,
                dominant_affinity=landmark.dominant_affinity,
                status=status_by_landmark.get(landmark.id, "unclaimed"),
                dominant_sect_name=dominant.sect_name if dominant else None,
                dominant_sect_id=dominant.sect_id if dominant else None,
                sect_influence_shares=shares,
                base_prestige_gravity=landmark.base_prestige_gravity,
            )
        )
    return reads


@router.get("/archive/snapshots", response_model=list[SeasonalSnapshotRead], tags=["archive"])
async def list_archive_snapshots(
    session: DB,
    principal: CurrentPrincipal,
    limit: int = 40,
) -> list[SeasonalSnapshotRead]:
    if limit < 1 or limit > 100:
        raise ApiError(code="INVALID_LIMIT", message="Limit must be between 1 and 100.", status=422)
    rows = (
        (
            await session.execute(
                select(SeasonalRealmSnapshotORM)
                .order_by(SeasonalRealmSnapshotORM.simulation_day.desc())
                .limit(limit)
            )
        )
        .scalars()
        .all()
    )
    return [SeasonalSnapshotRead.model_validate(row) for row in rows]


@router.get("/archive/epoch-summary", response_model=dict, tags=["archive"])
async def get_archive_epoch_summary(
    session: DB,
    principal: CurrentPrincipal,
) -> dict[str, object]:
    rows = (
        (
            await session.execute(
                select(SeasonalRealmSnapshotORM).order_by(
                    SeasonalRealmSnapshotORM.simulation_day.asc()
                )
            )
        )
        .scalars()
        .all()
    )
    if not rows:
        return {
            "start_year": 1,
            "end_year": 1,
            "total_snapshots": 0,
            "dominant_realm_sects": [],
            "total_tournaments_held": 0,
            "total_ruins_conquered": 0,
            "epoch_narrative": "No historical snapshots recorded.",
        }

    prestige: dict[str, float] = {}
    tournaments = 0
    ruins = 0
    for row in rows:
        for record in row.sect_records or []:
            name = str(record.get("sect_name", "Unknown sect"))
            prestige[name] = max(
                prestige.get(name, 0.0), float(record.get("accumulated_prestige", 0.0))
            )
            tournaments += int(record.get("tournaments_won", 0))
            ruins += int(record.get("ruins_conquered", 0))
    leaders = [
        name for name, _ in sorted(prestige.items(), key=lambda item: item[1], reverse=True)[:3]
    ]
    return {
        "start_year": rows[0].year,
        "end_year": rows[-1].year,
        "total_snapshots": len(rows),
        "dominant_realm_sects": leaders,
        "total_tournaments_held": tournaments,
        "total_ruins_conquered": ruins,
        "epoch_narrative": (
            f"Epoch covering Years {rows[0].year} to {rows[-1].year}. "
            f"The era was defined by the ascendance of {', '.join(leaders) or 'emerging sects'}, "
            f"with {tournaments} tournament laurels claimed and {ruins} ancient ruins conquered."
        ),
    }


@router.get("/diplomacy/rivals", response_model=list[RivalSectRelationRead], tags=["diplomacy"])
async def list_rivals(
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
    sect_id: uuid.UUID | None = None,
) -> list[RivalSectRelationRead]:
    active_sect_id: uuid.UUID | None
    if sect_id is not None:
        await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=sect_id)
        active_sect_id = sect_id
    else:
        active_sect_id = await session.scalar(
            select(SectORM.id).where(SectORM.player_id == principal.player_id).limit(1)
        )

    rival_rows = (
        (await session.execute(select(RivalSectORM).order_by(RivalSectORM.name.asc())))
        .scalars()
        .all()
    )

    if not rival_rows:
        return [
            RivalSectRelationRead(
                rival_id=uuid.UUID("00000000-0000-0000-0000-000000000001"),
                rival_name="Azure Crane Pavilion",
                tier="foundation",
                doctrine="Scholarly diplomacy and river trade navigation",
                disposition="neutral",
                relation_score=15,
                trust_score=20,
                trade_openness=0.6,
                espionage_pressure=0.2,
                competition_focus=0.4,
                martial_pressure=0.3,
                latest_event_headline="Envoys dispatched along the river route",
                latest_event_summary=(
                    "The Pavilion seeks stable trade accords to protect its trade barges."
                ),
            ),
            RivalSectRelationRead(
                rival_id=uuid.UUID("00000000-0000-0000-0000-000000000002"),
                rival_name="Iron Lotus Sect",
                tier="foundation",
                doctrine="Strict martial vigilance and mountain fortification",
                disposition="competitive",
                relation_score=-20,
                trust_score=-10,
                trade_openness=0.1,
                espionage_pressure=0.6,
                competition_focus=0.8,
                martial_pressure=0.75,
                latest_event_headline="Patrols fortified at Whispering Gorge",
                latest_event_summary=(
                    "Iron Lotus disciples monitor frontier passes with sharpened spears."
                ),
            ),
            RivalSectRelationRead(
                rival_id=uuid.UUID("00000000-0000-0000-0000-000000000003"),
                rival_name="Crimson Cloud Court",
                tier="mortal",
                doctrine="Aggressive expansion and ruin conquest",
                disposition="hostile",
                relation_score=-45,
                trust_score=-30,
                trade_openness=0.0,
                espionage_pressure=0.85,
                competition_focus=0.9,
                martial_pressure=0.85,
                latest_event_headline="Hostile scouts sighted near ancient boundary stones",
                latest_event_summary=(
                    "Disciples report clashes over territory bordering the northern passes."
                ),
            ),
        ]

    results: list[RivalSectRelationRead] = []
    for rival in rival_rows:
        rel = None
        if active_sect_id is not None:
            rel = (
                await session.execute(
                    select(InterSectRelationORM).where(
                        InterSectRelationORM.player_sect_id == active_sect_id,
                        InterSectRelationORM.rival_sect_id == rival.id,
                    )
                )
            ).scalar_one_or_none()

        latest_evt = (
            await session.execute(
                select(RivalSectDailyEventORM)
                .where(RivalSectDailyEventORM.rival_sect_id == rival.id)
                .order_by(
                    RivalSectDailyEventORM.simulation_date.desc().nulls_last(),
                    RivalSectDailyEventORM.id.desc(),
                )
                .limit(1)
            )
        ).scalar_one_or_none()

        disposition_value = getattr(rel, "disposition", "neutral")
        disposition = (
            disposition_value.value
            if hasattr(disposition_value, "value")
            else str(disposition_value)
        )
        relation_score = getattr(rel, "relation_score", 0)
        trust_score = getattr(rel, "trust_score", 0)
        trade_openness = getattr(rel, "trade_openness", getattr(rival, "commerce", 0.5))
        espionage_pressure = getattr(rel, "espionage_pressure", getattr(rival, "cunning", 0.5))
        competition_focus = getattr(rel, "competition_focus", getattr(rival, "aggression", 0.5))

        results.append(
            RivalSectRelationRead(
                rival_id=rival.id,
                rival_name=rival.name,
                tier=rival.tier.value if hasattr(rival.tier, "value") else str(rival.tier),
                doctrine=rival.doctrine,
                disposition=disposition,
                relation_score=relation_score,
                trust_score=trust_score,
                trade_openness=trade_openness,
                espionage_pressure=espionage_pressure,
                competition_focus=competition_focus,
                martial_pressure=getattr(rival, "martial_pressure", 0.5),
                last_contact_at=getattr(rel, "last_contact_at", None),
                latest_event_simulation_date=getattr(latest_evt, "simulation_date", None),
                latest_event_headline=getattr(latest_evt, "headline", None),
                latest_event_summary=getattr(latest_evt, "summary", None),
            )
        )
    return results


@router.get("/realm/world-feed", response_model=list[WorldFeedItemRead], tags=["realm"])
async def list_world_feed(
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
    sect_id: uuid.UUID | None = None,
    limit: int = 20,
) -> list[WorldFeedItemRead]:
    active_sect_id: uuid.UUID | None
    if sect_id is not None:
        await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=sect_id)
        active_sect_id = sect_id
    else:
        active_sect_id = await session.scalar(
            select(SectORM.id).where(SectORM.player_id == principal.player_id).limit(1)
        )

    feed: list[WorldFeedItemRead] = []

    event_stmt = (
        select(EventORM)
        .order_by(
            EventORM.simulation_date.desc().nulls_last(),
            EventORM.stream_version.desc().nulls_last(),
            EventORM.id.desc(),
        )
        .limit(limit)
    )
    if active_sect_id is not None:
        event_stmt = (
            select(EventORM)
            .where((EventORM.sect_id == active_sect_id) | (EventORM.sect_id.is_(None)))
            .order_by(
                EventORM.simulation_date.desc().nulls_last(),
                EventORM.stream_version.desc().nulls_last(),
                EventORM.id.desc(),
            )
            .limit(limit)
        )

    events = (await session.execute(event_stmt)).scalars().all()
    for evt in events:
        ctx = evt.context or {}
        is_discovery = (
            evt.event_type == "discovery"
            or ctx.get("system") == "sect_evolution"
            or "discovery" in evt.event_type
        )
        title = str(
            ctx.get("headline") or ctx.get("summary") or f"Provincial Event: {evt.event_type}"
        )
        summary = str(
            ctx.get("scene")
            or ctx.get("consequence")
            or ctx.get("story_hook")
            or "A notable event shifted the provincial balance."
        )

        feed_type = (
            "discovery"
            if is_discovery
            else "rumor"
            if ctx.get("tension")
            else "rival_move"
            if "feud" in evt.event_type
            else "discovery"
        )
        suggested_action = (
            "Investigate Discovery"
            if is_discovery
            else "Dispatch Envoy"
            if "feud" in evt.event_type
            else "Review Annal"
        )

        feed.append(
            WorldFeedItemRead(
                id=f"event-{evt.id}",
                feed_type=feed_type,
                title=title,
                summary=summary,
                provenance_event_id=str(evt.id),
                provenance_system=str(ctx.get("system", "realm_simulation")),
                occurred_at=evt.occurred_at,
                suggested_action=suggested_action,
                suggested_action_target=f"/story-chains/{evt.id}",
            )
        )

    treaties = (
        (await session.execute(select(TreatyORM).order_by(TreatyORM.proposed_at.desc()).limit(5)))
        .scalars()
        .all()
    )
    for tr in treaties:
        feed.append(
            WorldFeedItemRead(
                id=f"treaty-{tr.id}",
                feed_type="treaty_update",
                title=f"Diplomatic Accord: {tr.kind.replace('_', ' ').title()}",
                summary=tr.notes or f"Treaty status is currently {tr.status}.",
                provenance_event_id=None,
                provenance_system="diplomacy",
                occurred_at=tr.proposed_at,
                suggested_action="View Treaties",
                suggested_action_target="/diplomacy",
            )
        )

    feed.sort(key=lambda item: item.occurred_at, reverse=True)
    return feed[:limit]
