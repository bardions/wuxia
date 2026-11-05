"""Sect-level culture selection and persistence endpoints."""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Header, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import aliased

from wuxia.api.dependencies import DB, AuthSvc, CurrentPrincipal, enforce_sect_ownership
from wuxia.api.schemas import (
    StoryIssueCharacterUpdateRead,
    StoryIssueRead,
    StoryIssueThreadRead,
    SectEvolutionDiscoveryRead,
    SectEvolutionRead,
    SectSummary,
    build_sect_evolution_read,
    build_sect_summary,
)
from wuxia.application.engagement_telemetry import (
    record_engagement_event as _record_engagement_event,
)
from wuxia.application.term_service import resolve_sect_terms
from wuxia.application.story_issue_service import get_story_issue_snapshot
from wuxia.core.api_errors import ApiError
from wuxia.core.config import settings
from wuxia.domain.agents.models import RelationshipType
from wuxia.domain.culture.seed_data import CULTURE_PACKS
from wuxia.domain.events.models import EventType
from wuxia.domain.sect.evidence import (
    ConfirmedMentorship,
    ConfirmedSectDiscovery,
    ConfirmedTreatyFulfillment,
)
from wuxia.domain.sect.models import MasteryEvolutionTier, SectEvolutionStage
from wuxia.infrastructure.database.expedition_submissions_repository import (
    list_expedition_submissions,
    record_expedition_submission,
)
from wuxia.infrastructure.database.historical_sites_repository import (
    get_visible_site_for_sect,
    list_sites_for_sect,
)
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.culture_packs import CulturePackORM, SectCultureORM
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.expedition_submissions import ExpeditionSubmissionORM
from wuxia.infrastructure.database.orm.realm_history import (
    RegionalLandmarkInfluenceORM,
    TreatyORM,
)
from wuxia.infrastructure.database.orm.relationships import RelationshipORM
from wuxia.infrastructure.database.orm.sects import SectORM

router = APIRouter()


def _story_issue_thread_read(
    candidate,
    latest_event: EventORM,
    source_event_ids: tuple[uuid.UUID, ...],
) -> StoryIssueThreadRead:
    thread = candidate.thread
    return StoryIssueThreadRead(
        thread_id=thread.thread_id,
        status=thread.status.value,
        root_event_id=thread.root_event_id,
        source_event_ids=list(source_event_ids),
        participant_ids=list(thread.participant_ids),
        unresolved_question=thread.unresolved_question,
        unresolved_consequence_event_id=thread.unresolved_consequence_event_id,
        latest_event_id=candidate.latest_event_id,
        latest_event_type=latest_event.event_type,
        occurred_at=latest_event.occurred_at,
    )


def _require_history_layer_enabled() -> None:
    if not settings.alpha_history_layer_enabled:
        raise ApiError(
            code="FEATURE_NOT_FOUND",
            message="Historical sites are not available.",
            status=404,
        )


class RecallReferenceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    event_id: uuid.UUID
    event_type: str
    headline: str
    occurred_at: datetime
    significance: str


class PublicSectDossierRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    sect_id: uuid.UUID
    sect_name: str
    tier: str
    specialization: str
    historical_title: str
    identity_name: str
    tradition_stage: str
    accumulated_prestige: float
    dominant_masteries: list[str] = Field(default_factory=list)
    active_traditions: list[str] = Field(default_factory=list)
    active_treaties_count: int = 0
    landmarks_controlled_count: int = 0
    ruins_conquered_count: int = 0
    tournaments_won_count: int = 0
    feuds_won_count: int = 0
    legacy_milestones: list[str] = Field(default_factory=list)
    alliance_rivalry_summary: str
    world_reputation_summary: str
    long_horizon_recall_references: list[RecallReferenceRead] = Field(default_factory=list)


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


class TermFormsRead(BaseModel):
    singular: str
    plural: str


class SectTermsRead(BaseModel):
    sect_id: uuid.UUID
    pack_key: str | None
    pack_version: str | None
    terms: dict[str, TermFormsRead]


class HistoricalSiteRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_event_id: uuid.UUID
    site_kind: str
    source_subject_id: uuid.UUID
    origin_family: str
    region_id: uuid.UUID
    origin_sect_id: uuid.UUID | None
    visibility_scope: str
    lifecycle_state: str
    version: int
    last_transition_event_id: uuid.UUID | None = None
    has_resolution_profile: bool
    created_at: datetime


class ExpeditionSubmissionRequest(BaseModel):
    leader_agent_id: uuid.UUID
    member_agent_ids: list[uuid.UUID] = Field(min_length=1)
    strategy: str = Field(pattern="^(split|grouped)$")


class ExpeditionSubmissionRead(BaseModel):
    id: uuid.UUID
    site_id: uuid.UUID
    sect_id: uuid.UUID
    leader_agent_id: uuid.UUID
    member_agent_ids: list[uuid.UUID]
    strategy: str
    status: str
    resolution_status: str
    submitted_at: datetime
    outcome: dict | None = None
    resolution_event_id: uuid.UUID | None = None
    discovery_event_ids: list[uuid.UUID] = Field(default_factory=list)
    resolution_blockers: list[str] = Field(default_factory=list)
    resolved_at: datetime | None = None


@router.get("/{sect_id}/historical-sites", response_model=list[HistoricalSiteRead])
async def get_historical_sites(
    sect_id: uuid.UUID,
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
) -> list[HistoricalSiteRead]:
    """Return the sect's private sites and currently visible regional/world sites."""
    _require_history_layer_enabled()
    await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=sect_id)
    sites = await list_sites_for_sect(session, sect_id)
    _record_engagement_event(
        session=session,
        player_id=principal.player_id,
        sect_id=sect_id,
        event_type="historical_sites_viewed",
        metadata={"site_count": len(sites)},
    )
    return [
        HistoricalSiteRead(
            id=site.id,
            source_event_id=site.source_event_id,
            site_kind=site.site_kind,
            source_subject_id=site.source_subject_id,
            origin_family=site.origin_family,
            region_id=site.region_id,
            origin_sect_id=site.origin_sect_id,
            visibility_scope=site.visibility_scope,
            lifecycle_state=site.lifecycle_state,
            version=site.version,
            last_transition_event_id=site.last_transition_event_id,
            has_resolution_profile=site.resolution_profile is not None,
            created_at=site.created_at,
        )
        for site in sites
    ]


@router.get("/{sect_id}/expeditions", response_model=list[ExpeditionSubmissionRead])
async def get_expedition_submissions(
    sect_id: uuid.UUID,
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
    limit: int = Query(default=50, ge=1, le=100),
) -> list[ExpeditionSubmissionRead]:
    _require_history_layer_enabled()
    await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=sect_id)
    submissions = await list_expedition_submissions(
        session,
        player_id=principal.player_id,
        sect_id=sect_id,
        limit=limit,
    )
    return [
        ExpeditionSubmissionRead(
            id=submission.id,
            site_id=submission.site_id,
            sect_id=submission.sect_id,
            leader_agent_id=submission.leader_agent_id,
            member_agent_ids=[uuid.UUID(agent_id) for agent_id in submission.member_agent_ids],
            strategy=submission.strategy,
            status=submission.status,
            resolution_status=submission.resolution_status,
            submitted_at=submission.submitted_at,
            outcome=submission.outcome,
            resolution_event_id=submission.resolution_event_id,
            discovery_event_ids=[uuid.UUID(value) for value in submission.discovery_event_ids],
            resolution_blockers=submission.resolution_blockers,
            resolved_at=submission.resolved_at,
        )
        for submission in submissions
    ]


@router.post(
    "/{sect_id}/expeditions/{submission_id}/viewed", status_code=status.HTTP_204_NO_CONTENT
)
async def record_expedition_result_view(
    sect_id: uuid.UUID,
    submission_id: uuid.UUID,
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
) -> None:
    _require_history_layer_enabled()
    await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=sect_id)
    submission = await session.scalar(
        select(ExpeditionSubmissionORM).where(
            ExpeditionSubmissionORM.id == submission_id,
            ExpeditionSubmissionORM.player_id == principal.player_id,
            ExpeditionSubmissionORM.sect_id == sect_id,
        )
    )
    if submission is None:
        raise ApiError(
            code="EXPEDITION_NOT_FOUND", message="Expedition record was not found.", status=404
        )
    if submission.resolution_status != "resolved":
        raise ApiError(
            code="EXPEDITION_NOT_RESOLVED",
            message="Expedition result is not ready to view.",
            status=409,
        )
    _record_engagement_event(
        session=session,
        player_id=principal.player_id,
        sect_id=sect_id,
        event_type="historical_expedition_result_viewed",
        metadata={"submission_id": str(submission_id)},
    )


@router.post(
    "/{sect_id}/historical-sites/{site_id}/expeditions",
    response_model=ExpeditionSubmissionRead,
    status_code=status.HTTP_202_ACCEPTED,
)
async def submit_expedition(
    sect_id: uuid.UUID,
    site_id: uuid.UUID,
    payload: ExpeditionSubmissionRequest,
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
    idempotency_key: str = Header(alias="Idempotency-Key", min_length=1, max_length=160),
) -> ExpeditionSubmissionRead:
    """Persist the player's roster choice for deterministic worker resolution."""
    _require_history_layer_enabled()
    await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=sect_id)
    key = idempotency_key.strip()
    if not key:
        raise ApiError(
            code="IDEMPOTENCY_KEY_REQUIRED", message="Idempotency-Key cannot be blank.", status=422
        )

    site = await get_visible_site_for_sect(session, sect_id=sect_id, site_id=site_id)
    if site is None:
        raise ApiError(code="SITE_NOT_FOUND", message="Historical site was not found.", status=404)
    if site.lifecycle_state not in {"declining", "ruined"}:
        raise ApiError(
            code="SITE_NOT_EXPEDITION_READY",
            message="This site is not currently expedition-ready.",
            status=409,
        )

    member_ids = payload.member_agent_ids
    if len(set(member_ids)) != len(member_ids):
        raise ApiError(
            code="DUPLICATE_EXPEDITION_MEMBER",
            message="Expedition roster cannot contain duplicate agents.",
            status=422,
        )
    if payload.leader_agent_id not in member_ids:
        raise ApiError(
            code="EXPEDITION_LEADER_NOT_IN_ROSTER",
            message="The selected leader must be included in the roster.",
            status=422,
        )
    owned_ids = set(
        (
            await session.execute(
                select(AgentORM.id).where(
                    AgentORM.sect_id == sect_id,
                    AgentORM.id.in_(member_ids),
                )
            )
        )
        .scalars()
        .all()
    )
    if not set(member_ids).issubset(owned_ids):
        raise ApiError(
            code="EXPEDITION_ROSTER_NOT_OWNED",
            message="Every expedition member must belong to this sect.",
            status=403,
        )

    canonical_request = {
        "sect_id": str(sect_id),
        "site_id": str(site_id),
        "leader_agent_id": str(payload.leader_agent_id),
        "member_agent_ids": sorted(str(agent_id) for agent_id in member_ids),
        "strategy": payload.strategy,
    }
    request_hash = hashlib.sha256(
        json.dumps(canonical_request, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    submission = await record_expedition_submission(
        session,
        player_id=principal.player_id,
        sect_id=sect_id,
        site_id=site_id,
        leader_agent_id=payload.leader_agent_id,
        member_agent_ids=member_ids,
        strategy=payload.strategy,
        idempotency_key=key,
        request_hash=request_hash,
    )
    if submission.request_hash != request_hash:
        raise ApiError(
            code="IDEMPOTENCY_KEY_REUSED",
            message="Idempotency-Key was already used for different expedition inputs.",
            status=409,
        )
    _record_engagement_event(
        session=session,
        player_id=principal.player_id,
        sect_id=sect_id,
        event_type="historical_expedition_submitted",
        metadata={"submission_id": str(submission.id), "site_id": str(site_id)},
    )
    return ExpeditionSubmissionRead(
        id=submission.id,
        site_id=submission.site_id,
        sect_id=submission.sect_id,
        leader_agent_id=submission.leader_agent_id,
        member_agent_ids=[uuid.UUID(agent_id) for agent_id in submission.member_agent_ids],
        strategy=submission.strategy,
        status=submission.status,
        resolution_status=submission.resolution_status,
        submitted_at=submission.submitted_at,
        outcome=getattr(submission, "outcome", None),
        resolution_event_id=getattr(submission, "resolution_event_id", None),
        discovery_event_ids=[
            uuid.UUID(value) for value in getattr(submission, "discovery_event_ids", [])
        ],
        resolution_blockers=getattr(submission, "resolution_blockers", []),
        resolved_at=getattr(submission, "resolved_at", None),
    )


@router.get("/{sect_id}/terms", response_model=SectTermsRead)
async def get_sect_terms(
    sect_id: uuid.UUID,
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
) -> SectTermsRead:
    """Display words for canonical terms (community_kind, elder, ...); presentation only."""
    await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=sect_id)
    resolver = await resolve_sect_terms(session, sect_id)
    return SectTermsRead(
        sect_id=sect_id,
        pack_key=resolver.pack_key,
        pack_version=resolver.pack_version,
        terms={key: TermFormsRead(**forms) for key, forms in resolver.table().items()},
    )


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
                message=(
                    f"A sect named '{clean_name}' already exists. Please choose a different name."
                ),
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
        (
            await session.execute(
                select(EventORM)
                .where(
                    EventORM.sect_id == sect_id,
                    EventORM.event_type == EventType.DISCOVERY,
                )
                .order_by(
                    EventORM.simulation_date.desc().nulls_last(),
                    EventORM.stream_version.desc().nulls_last(),
                    EventORM.id.desc(),
                )
                .limit(12)
            )
        )
        .scalars()
        .all()
    )


    recent_discoveries = [
        _build_discovery_read(event)
        for event in recent_events
        if _is_sect_evolution_discovery(event)
    ]
    mentorships = await _confirmed_mentorships(session, sect_id)
    profile_discoveries = await _profile_sect_discoveries(session, sect_id)
    treaty_fulfillments = await _profile_treaty_fulfillments(session, sect_id)
    return build_sect_evolution_read(
        sect,
        recent_discoveries=recent_discoveries,
        confirmed_mentorships=mentorships,
        sect_discoveries=profile_discoveries,
        treaty_fulfillments=treaty_fulfillments,
    )


@router.get("/{sect_id}/story-issue", response_model=StoryIssueRead)
async def get_story_issue(
    sect_id: uuid.UUID,
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
) -> StoryIssueRead:
    if not settings.story_issues_enabled:
        raise ApiError(code="FEATURE_NOT_FOUND", message="Story Issues are not enabled.", status=404)
    await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=sect_id)
    snapshot = await get_story_issue_snapshot(session, sect_id=sect_id)
    selection = snapshot.selection

    def to_thread_read(candidate):
        event = snapshot.latest_events.get(candidate.latest_event_id)
        source_event_ids = snapshot.source_event_ids_by_thread.get(
            candidate.thread.thread_id,
            candidate.thread.source_event_ids,
        )
        return (
            _story_issue_thread_read(candidate, event, source_event_ids)
            if event is not None
            else None
        )

    main_story = (
        to_thread_read(selection.main_story) if selection.main_story is not None else None
    )
    secondary_stories = [
        story
        for candidate in selection.secondary_stories
        if (story := to_thread_read(candidate)) is not None
    ]
    return StoryIssueRead(
        snapshot_id=selection.snapshot_id,
        policy_version=selection.policy_version,
        as_of_simulation_date=selection.as_of_simulation_date,
        main_story=main_story,
        secondary_stories=secondary_stories,
        character_updates=[
            StoryIssueCharacterUpdateRead(
                agent_id=update.agent_id,
                source_event_id=update.source_event_id,
                occurred_at=update.occurred_at,
            )
            for update in selection.character_updates
        ],
    )


class StoryIssueInteraction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    snapshot_id: uuid.UUID
    policy_version: Literal["story-issue-v1"]
    interaction: Literal[
        "viewed", "source_opened", "person_opened", "comprehension_clear", "comprehension_unclear"
    ]


@router.post("/{sect_id}/story-issue/interactions")
async def record_story_issue_interaction(
    sect_id: uuid.UUID,
    body: StoryIssueInteraction,
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
) -> dict[str, bool]:
    if not settings.story_issues_enabled:
        raise ApiError(code="FEATURE_NOT_FOUND", message="Story Issues are not enabled.", status=404)
    await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=sect_id)
    _record_engagement_event(
        session=session,
        player_id=principal.player_id,
        sect_id=sect_id,
        event_type=f"story_issue_{body.interaction}",
        metadata={"snapshot_id": str(body.snapshot_id), "policy_version": body.policy_version},
    )
    return {"recorded": settings.enable_server_telemetry}


async def _profile_sect_discoveries(
    session: DB, sect_id: uuid.UUID
) -> tuple[ConfirmedSectDiscovery, ...]:
    rows = (
        (
            await session.execute(
                select(EventORM)
                .where(
                    EventORM.sect_id == sect_id,
                    EventORM.event_type == EventType.DISCOVERY,
                    EventORM.context["system"].as_string() == "sect_evolution",
                )
                .order_by(
                    EventORM.simulation_date.desc().nulls_last(),
                    EventORM.stream_version.desc().nulls_last(),
                    EventORM.id.desc(),
                )
                .limit(256)
            )
        )
        .scalars()
        .all()
    )
    discoveries: list[ConfirmedSectDiscovery] = []
    for event in rows:
        context = event.context if isinstance(event.context, dict) else {}
        if context.get("system") != "sect_evolution":
            continue
        source_event_id = context.get("source_event_id")
        discovery_type = context.get("discovery_type")
        stage = context.get("stage")
        if (
            not isinstance(source_event_id, str)
            or not isinstance(discovery_type, str)
            or not isinstance(stage, str)
        ):
            continue
        try:
            source_id = uuid.UUID(source_event_id)
        except ValueError:
            continue
        discoveries.append(
            ConfirmedSectDiscovery(
                event_id=event.id,
                source_event_id=source_id,
                discovery_type=discovery_type,
                stage=stage,
                is_drift=bool(context.get("is_drift", False)),
                occurred_at=event.occurred_at.isoformat(),
                    simulation_date=(
                        event.simulation_date.isoformat()
                        if getattr(event, "simulation_date", None)
                        else None
                    ),
            )
        )
    return tuple(discoveries)


async def _profile_treaty_fulfillments(
    session: DB, sect_id: uuid.UUID
) -> tuple[ConfirmedTreatyFulfillment, ...]:
    rows = (
        (
            await session.execute(
                select(EventORM)
                .where(
                    EventORM.sect_id == sect_id,
                    EventORM.event_type == EventType.DIPLOMACY,
                    EventORM.context["system"].as_string() == "diplomacy",
                    EventORM.context["transition"].as_string() == "treaty_fulfilled",
                )
                .order_by(
                    EventORM.simulation_date.desc().nulls_last(),
                    EventORM.stream_version.desc().nulls_last(),
                    EventORM.id.desc(),
                )
                .limit(256)
            )
        )
        .scalars()
        .all()
    )
    fulfillments: list[ConfirmedTreatyFulfillment] = []
    for event in rows:
        context = event.context if isinstance(event.context, dict) else {}
        if (
            event.sect_id != sect_id
            or context.get("system") != "diplomacy"
            or context.get("transition") != "treaty_fulfilled"
        ):
            continue
        try:
            treaty_id = uuid.UUID(str(context["treaty_id"]))
            counterpart_id = uuid.UUID(str(context["counterpart_sect_id"]))
            treaty_kind = str(context["treaty_kind"])
        except (KeyError, ValueError, TypeError):
            continue
        fulfillments.append(
            ConfirmedTreatyFulfillment(
                treaty_id=treaty_id,
                event_id=event.id,
                sect_id=sect_id,
                counterpart_sect_id=counterpart_id,
                treaty_kind=treaty_kind,
                occurred_at=event.occurred_at.isoformat(),
                    simulation_date=(
                        event.simulation_date.isoformat()
                        if getattr(event, "simulation_date", None)
                        else None
                    ),
            )
        )
    return tuple(fulfillments)


async def _confirmed_mentorships(
    session: DB, sect_id: uuid.UUID
) -> tuple[ConfirmedMentorship, ...]:
    source_agent = aliased(AgentORM)
    target_agent = aliased(AgentORM)
    rows = (
        await session.execute(
            select(
                RelationshipORM.id,
                RelationshipORM.source_agent_id,
                RelationshipORM.target_agent_id,
                RelationshipORM.relationship_type,
                RelationshipORM.last_event_id,
                EventORM.occurred_at,
            )
            .join(source_agent, source_agent.id == RelationshipORM.source_agent_id)
            .join(target_agent, target_agent.id == RelationshipORM.target_agent_id)
            .join(EventORM, EventORM.id == RelationshipORM.last_event_id)
            .where(
                RelationshipORM.sect_id == sect_id,
                RelationshipORM.relationship_type.in_(
                    (RelationshipType.MENTOR, RelationshipType.DISCIPLE)
                ),
                source_agent.sect_id == sect_id,
                target_agent.sect_id == sect_id,
                EventORM.sect_id == sect_id,
            )
        )
    ).all()
    by_direction = {
        (source_id, target_id, event_id, relation_type): (row_id, occurred_at)
        for row_id, source_id, target_id, relation_type, event_id, occurred_at in rows
        if event_id is not None
    }
    mentorships: dict[tuple[uuid.UUID, uuid.UUID, uuid.UUID], ConfirmedMentorship] = {}
    for row_id, mentor_id, disciple_id, relation_type, event_id, occurred_at in rows:
        if event_id is None or relation_type is not RelationshipType.MENTOR:
            continue
        reciprocal = by_direction.get((disciple_id, mentor_id, event_id, RelationshipType.DISCIPLE))
        if reciprocal is None:
            continue
        mentorships[(event_id, mentor_id, disciple_id)] = ConfirmedMentorship(
            relationship_id=row_id,
            source_event_id=event_id,
            mentor_id=mentor_id,
            disciple_id=disciple_id,
            occurred_at=occurred_at.isoformat(),
        )
    return tuple(
        mentorships[key]
        for key in sorted(mentorships, key=lambda item: (str(item[0]), str(item[1]), str(item[2])))
    )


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
        prior_stage=_parse_stage(
            event.context.get("prior_stage") if isinstance(event.context, dict) else None
        ),
        discovery_type=str(event.context.get("discovery_type", "discovery")),
        is_drift=bool(event.context.get("is_drift", False)),
        mastery=event.context.get("mastery")
        if isinstance(event.context.get("mastery"), str)
        else None,
        composite_identity=(
            event.context.get("composite_identity")
            if isinstance(event.context.get("composite_identity"), str)
            else None
        ),
        identity_key=event.context.get("identity_key")
        if isinstance(event.context.get("identity_key"), str)
        else None,
        identity_kind=event.context.get("identity_kind")
        if isinstance(event.context.get("identity_kind"), str)
        else None,
        identity_name=event.context.get("identity_name")
        if isinstance(event.context.get("identity_name"), str)
        else None,
        tradition_score=float(event.context.get("tradition_score", 0.0) or 0.0),
        mastery_tier=_parse_mastery_tier(event.context.get("mastery_tier")),
        prior_mastery_tier=_parse_optional_mastery_tier(event.context.get("prior_mastery_tier")),
        hall_key=event.context.get("hall_key")
        if isinstance(event.context.get("hall_key"), str)
        else None,
        hall_name=event.context.get("hall_name")
        if isinstance(event.context.get("hall_name"), str)
        else None,
        milestone_event=(
            event.context.get("milestone_event")
            if isinstance(event.context.get("milestone_event"), str)
            else None
        ),
        school_key=event.context.get("school_key")
        if isinstance(event.context.get("school_key"), str)
        else None,
        school_name=event.context.get("school_name")
        if isinstance(event.context.get("school_name"), str)
        else None,
        tradition_key=event.context.get("tradition_key")
        if isinstance(event.context.get("tradition_key"), str)
        else None,
        tradition_name=event.context.get("tradition_name")
        if isinstance(event.context.get("tradition_name"), str)
        else None,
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
        (
            await session.execute(
                select(EventORM)
                .where(
                    EventORM.sect_id == sect_id,
                    EventORM.event_type == EventType.DISCOVERY,
                )
                .order_by(
                    EventORM.simulation_date.desc().nulls_last(),
                    EventORM.stream_version.desc().nulls_last(),
                    EventORM.id.desc(),
                )
                .limit(limit)
            )
        )
        .scalars()
        .all()
    )
    return [_build_discovery_read(event) for event in events if _is_sect_evolution_discovery(event)]


@router.get("/{sect_id}/public-dossier", response_model=PublicSectDossierRead)
async def get_public_sect_dossier(
    sect_id: uuid.UUID,
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
) -> PublicSectDossierRead:
    await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=sect_id)
    sect = await session.get(SectORM, sect_id)
    if sect is None:
        raise ApiError(
            code="SECT_NOT_FOUND",
            message=f"Sect '{sect_id}' was not found",
            status=404,
        )

    identity_summary = getattr(sect, "evolution_identity_summary", {}) or {}
    mastery_states = getattr(sect, "evolution_mastery_states", {}) or {}

    dominant_masteries = [str(m) for m in identity_summary.get("dominant_masteries", [])]
    if not dominant_masteries:
        dominant_masteries = [
            kind
            for kind, state in mastery_states.items()
            if isinstance(state, dict) and state.get("score", 0) > 20
        ]
    if not dominant_masteries:
        dominant_masteries = ["scholar"]

    active_traditions = [
        str(h)
        for h in (
            identity_summary.get("discovered_traditions")
            or identity_summary.get("discovered_schools")
            or identity_summary.get("discovered_halls")
            or []
        )
    ]
    if not active_traditions:
        active_traditions = [f"The {m.capitalize()} Tradition" for m in dominant_masteries]

    identity_name = (
        identity_summary.get("identity_name")
        or identity_summary.get("composite_identity")
        or f"The {sect.name} Heritage"
    )

    stage = str(identity_summary.get("stage") or "tradition")
    prestige = float(
        getattr(sect, "momentum_lifetime_total", 0.0) or getattr(sect, "prestige", 45.0) or 45.0
    )

    active_treaties_count = len(
        (
            await session.execute(
                select(TreatyORM.id).where(
                    (TreatyORM.initiator_sect_id == sect_id)
                    | (TreatyORM.target_sect_id == sect_id),
                    TreatyORM.status == "active",
                )
            )
        )
        .scalars()
        .all()
    )

    landmarks_controlled_count = len(
        (
            await session.execute(
                select(RegionalLandmarkInfluenceORM.id).where(
                    RegionalLandmarkInfluenceORM.sect_id == sect_id,
                    RegionalLandmarkInfluenceORM.status == "dominant",
                )
            )
        )
        .scalars()
        .all()
    )

    turning_events = (
        (
            await session.execute(
                select(EventORM)
                .where(EventORM.sect_id == sect_id)
                .order_by(
                    EventORM.simulation_date.desc().nulls_last(),
                    EventORM.stream_version.desc().nulls_last(),
                    EventORM.id.desc(),
                )
                .limit(10)
            )
        )
        .scalars()
        .all()
    )

    tournaments_won_count = sum(
        1
        for e in turning_events
        if "tournament" in e.event_type and (e.context or {}).get("winner_sect_id") == str(sect_id)
    )
    feuds_won_count = sum(
        1
        for e in turning_events
        if "feud" in e.event_type and (e.context or {}).get("victor") == "player"
    )
    ruins_conquered_count = sum(
        1 for e in turning_events if "ruin" in e.event_type or "expedition" in e.event_type
    )

    recall_refs: list[RecallReferenceRead] = []
    for evt in turning_events[:5]:
        ctx = evt.context or {}
        headline = str(
            ctx.get("headline")
            or ctx.get("summary")
            or ctx.get("scene")
            or f"{evt.event_type.replace('_', ' ').title()} recorded."
        )
        significance = str(
            ctx.get("consequence")
            or ctx.get("story_hook")
            or "A foundational turning point preserved in the living record."
        )
        recall_refs.append(
            RecallReferenceRead(
                event_id=evt.id,
                event_type=evt.event_type,
                headline=headline,
                occurred_at=evt.occurred_at,
                significance=significance,
            )
        )

    historical_title = (
        "Legendary Immortal Sanctuary"
        if prestige > 500
        else "Renowned Regional Sect"
        if prestige > 250
        else "Established Provincial Power"
        if prestige > 100
        else "Emerging Local Sect"
        if prestige > 30
        else "Cloistered Mountain Hermitage"
    )

    legacy_milestones = [
        f"Chartered under {identity_name}",
        (
            f"Maintains {active_treaties_count} active diplomatic "
            f"pact{'s' if active_treaties_count != 1 else ''} across the province"
        ),
        f"Mastered core tenets of {', '.join(dominant_masteries).title()} cultivation",
    ]
    if landmarks_controlled_count > 0:
        legacy_milestones.append(
            f"Exerts prevailing hegemony across {landmarks_controlled_count} regional "
            f"landmark{'s' if landmarks_controlled_count != 1 else ''}"
        )
    if tournaments_won_count > 0:
        legacy_milestones.append(f"Claimed {tournaments_won_count} tournament championship laurels")

    alliance_rivalry_summary = (
        f"Recognized across the Nine Provinces as a {stage} power. "
        f"Maintains {active_treaties_count} active accords while defending "
        "territorial influence against regional rivals."
    )
    world_reputation_summary = (
        f"The sect's renown is recognized as '{historical_title}'. "
        "Disciples and wandering cultivators associate its halls with "
        f"{', '.join(active_traditions)}."
    )

    return PublicSectDossierRead(
        sect_id=sect.id,
        sect_name=sect.name,
        tier=sect.tier.value if hasattr(sect.tier, "value") else str(sect.tier),
        specialization=getattr(sect, "specialization", "balanced"),
        historical_title=historical_title,
        identity_name=identity_name,
        tradition_stage=stage,
        accumulated_prestige=prestige,
        dominant_masteries=dominant_masteries,
        active_traditions=active_traditions,
        active_treaties_count=active_treaties_count,
        landmarks_controlled_count=landmarks_controlled_count,
        ruins_conquered_count=ruins_conquered_count,
        tournaments_won_count=tournaments_won_count,
        feuds_won_count=feuds_won_count,
        legacy_milestones=legacy_milestones,
        alliance_rivalry_summary=alliance_rivalry_summary,
        world_reputation_summary=world_reputation_summary,
        long_horizon_recall_references=recall_refs,
    )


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

    pack = await session.scalar(
        select(CulturePackORM).where(CulturePackORM.slug == payload.culture_slug)
    )
    if pack is None:
        raise ApiError(
            code="CULTURE_PACK_NOT_CONFIGURED",
            message=f"Culture pack '{payload.culture_slug}' is not configured",
            status=404,
        )

    locale = payload.locale or pack.default_locale
    existing = await session.scalar(
        select(SectCultureORM).where(SectCultureORM.sect_id == payload.sect_id)
    )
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
