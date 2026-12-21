"""Public backend endpoints with injected services and repository-backed use cases."""

import hashlib
import json
import time
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import APIRouter, Header, Query, Response, status
from sqlalchemy import String, and_, cast, func, or_, select, text
from sqlalchemy.orm import aliased, selectinload

from wuxia.api.dependencies import (
    DB,
    AgentQuery,
    AuthSvc,
    ChronicleQuery,
    CurrentPrincipal,
    EventQuery,
    PlayerQuery,
    QiAllocator,
    RelationshipSvc,
    SectActionLifecycleRepo,
    SectActionSvc,
    StepsRecorder,
    enforce_agent_ownership,
    enforce_sect_ownership,
)
from wuxia.api.schemas import (
    AgentAttributeGrowthRead,
    AgentDevelopmentRead,
    AgentDiscoveryRead,
    AgentExplorationRead,
    AgentJournalRead,
    AgentMemoryRead,
    AgentPerceptionRead,
    AgentRead,
    AgentStrengthRead,
    AgentSurvivalRead,
    AgentWisdomRead,
    ArrivalLetterCompletionRead,
    ChronicleRead,
    DailyChronicleRead,
    DailyChronicleSourceRead,
    EventConsequencesRead,
    EventRead,
    FoundingSituationResponseRequest,
    PlayerNotificationBatchStateMutationRead,
    PlayerNotificationBatchStateMutationRequest,
    PlayerNotificationRead,
    PlayerNotificationStateMutationRead,
    PlayerNotificationSummaryRead,
    PlayerRead,
    QiAllocationRead,
    QiAllocationRequest,
    RelationshipBondRead,
    RelationshipHistoryEntryRead,
    RelationshipInteractionRequest,
    RelationshipInteractionResponse,
    RelationshipOpportunityRead,
    SectActionLifecycleRead,
    SectActionPreviewRead,
    SectActionPreviewRequest,
    SectActionRead,
    SectActionRequest,
    StepSubmissionRequest,
    StepSubmissionResponse,
    build_player_notification,
    build_sect_summary,
)
from wuxia.application.attribute_development_projection import attribute_development_projection
from wuxia.application.engagement_telemetry import (
    record_engagement_event as _record_engagement_event,
)
from wuxia.application.founding_situation_contract import FoundingSituationResponse
from wuxia.application.founding_situation_service import FoundingSituationService
from wuxia.application.survival_retreat_service import survival_development_projection
from wuxia.core.api_errors import ApiError
from wuxia.core.config import settings
from wuxia.domain.agents.character_development import (
    ATTRIBUTE_DISCOVERY,
    ATTRIBUTE_EXPLORATION,
    DISCOVERY_EXPEDITION_RULESET_VERSION,
    DISCOVERY_RULESET_VERSION,
    EXPLORATION_ROUTE_RULESET_VERSION,
    LEGACY_DISCOVERY_RULESET_VERSION,
)
from wuxia.domain.agents.research_focus import ResearchFocus, parse_research_focus
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.infrastructure.database.orm.agent_development import (
    AgentAttributeGrowthORM,
    AgentAttributeStateORM,
)
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.chronicles import AgentJournalORM, DailyChronicleORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.exploration_routes import (
    AgentRouteFamiliarityORM,
    ExplorationRouteORM,
)
from wuxia.infrastructure.database.orm.historical_sites import HistoricalSiteORM
from wuxia.infrastructure.database.orm.memories import MemoryORM
from wuxia.infrastructure.database.orm.player_engagement_events import PlayerEngagementEventORM
from wuxia.infrastructure.database.orm.player_mutation_idempotency import (
    PlayerMutationIdempotencyORM,
)
from wuxia.infrastructure.database.orm.player_mutation_replay_metrics import (
    PlayerMutationReplayMetricORM,
)
from wuxia.infrastructure.database.orm.player_notifications import PlayerNotificationORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.relationship_changes import RelationshipChangeORM
from wuxia.infrastructure.database.orm.sect_action_idempotency import SectActionIdempotencyORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.stories import StoryORM
from wuxia.infrastructure.database.orm.world_events import WorldEventORM

router = APIRouter()


@router.get("/player", response_model=PlayerRead)
async def get_player(
    service: PlayerQuery,
    principal: CurrentPrincipal,
    player_id: UUID | None = None,
    username: str | None = None,
) -> PlayerRead:
    # Public player endpoint is always scoped to caller ownership.
    player_id = principal.player_id
    username = None
    player = await service.get_player(player_id=player_id, username=username)
    return PlayerRead(
        id=player.id,
        username=player.username,
        email=player.email,
        created_at=player.created_at,
        last_active_at=player.last_active_at,
        arrival_letter_completed_at=getattr(player, "arrival_letter_completed_at", None),
        sects=[build_sect_summary(sect) for sect in getattr(player, "sects", [])],
    )


@router.post("/player/onboarding/arrival-letter", response_model=ArrivalLetterCompletionRead)
async def complete_arrival_letter(
    session: DB,
    principal: CurrentPrincipal,
    idempotency_key: str = Header(alias="Idempotency-Key", min_length=8, max_length=160),
) -> ArrivalLetterCompletionRead:
    operation = "arrival_letter.complete"
    request_payload: dict[str, object] = {}
    replay = await _get_player_mutation_replay(
        session=session,
        player_id=principal.player_id,
        operation=operation,
        idempotency_key=idempotency_key,
        request_payload=request_payload,
    )
    if replay is not None:
        return ArrivalLetterCompletionRead.model_validate(replay)

    player = await session.get(PlayerORM, principal.player_id)
    if player is None:
        raise ApiError(code="PLAYER_NOT_FOUND", message="Player was not found.", status=404)
    first_completion = player.arrival_letter_completed_at is None
    completed_at = player.arrival_letter_completed_at or datetime.now(tz=UTC)
    player.arrival_letter_completed_at = completed_at
    if first_completion:
        sect_id = await session.scalar(
            select(SectORM.id)
            .where(SectORM.player_id == principal.player_id)
            .order_by(SectORM.created_at.asc(), SectORM.id.asc())
            .limit(1)
        )
        _record_engagement_event(
            session=session,
            player_id=principal.player_id,
            sect_id=sect_id,
            event_type="onboarding_completed",
        )
    await session.flush()
    response = ArrivalLetterCompletionRead(completed_at=completed_at)
    await _store_player_mutation_response(
        session=session,
        player_id=principal.player_id,
        operation=operation,
        idempotency_key=idempotency_key,
        request_payload=request_payload,
        response_payload=response.model_dump(mode="json"),
    )
    return response


@router.get("/notifications", response_model=list[PlayerNotificationRead])
async def list_notifications(
    session: DB,
    principal: CurrentPrincipal,
    limit: int | None = Query(default=None, ge=1, le=100),
    offset: int | None = Query(default=None, ge=0),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    include_dismissed: bool = Query(default=False),
) -> list[PlayerNotificationRead]:
    effective_limit = limit if limit is not None else page_size
    effective_offset = (
        offset if offset is not None else ((page - 1) * effective_limit if limit is None else 0)
    )

    state = aliased(PlayerNotificationORM)
    query = (
        select(EventORM, SectORM.name, state)
        .join(SectORM, SectORM.id == EventORM.sect_id)
        .outerjoin(
            state,
            (state.event_id == EventORM.id) & (state.player_id == principal.player_id),
        )
        .where(
            SectORM.player_id == principal.player_id,
            cast(EventORM.event_type, String) == EventType.DISCOVERY.value,
            EventORM.context["system"].as_string() == "sect_evolution",
        )
        .order_by(
            EventORM.simulation_date.desc().nulls_last(),
            EventORM.stream_version.desc().nulls_last(),
            EventORM.id.desc(),
        )
        .offset(effective_offset)
        .limit(effective_limit)
    )
    if not include_dismissed:
        query = query.where((state.dismissed_at.is_(None)) | (state.id.is_(None)))
    rows = (await session.execute(query)).all()
    return [
        build_player_notification(
            event, sect_name=str(sect_name), notification_state=notification_state
        )
        for event, sect_name, notification_state in rows
    ]


@router.get("/notifications/summary", response_model=PlayerNotificationSummaryRead)
async def notifications_summary(
    session: DB,
    principal: CurrentPrincipal,
) -> PlayerNotificationSummaryRead:
    state = aliased(PlayerNotificationORM)
    unread_count = await session.scalar(
        select(func.count())
        .select_from(EventORM)
        .join(SectORM, SectORM.id == EventORM.sect_id)
        .outerjoin(
            state,
            (state.event_id == EventORM.id) & (state.player_id == principal.player_id),
        )
        .where(
            SectORM.player_id == principal.player_id,
            cast(EventORM.event_type, String) == EventType.DISCOVERY.value,
            EventORM.context["system"].as_string() == "sect_evolution",
            (state.id.is_(None))
            | ((state.acknowledged_at.is_(None)) & (state.dismissed_at.is_(None))),
        )
    )
    return PlayerNotificationSummaryRead(unread_count=int(unread_count or 0))


@router.post(
    "/notifications/{event_id}/acknowledge", response_model=PlayerNotificationStateMutationRead
)
async def acknowledge_notification(
    event_id: UUID,
    session: DB,
    principal: CurrentPrincipal,
    idempotency_key: str = Header(alias="Idempotency-Key", min_length=8, max_length=160),
) -> PlayerNotificationStateMutationRead:
    operation = "notification.acknowledge"
    request_payload = {"event_id": str(event_id)}
    replay = await _get_player_mutation_replay(
        session=session,
        player_id=principal.player_id,
        operation=operation,
        idempotency_key=idempotency_key,
        request_payload=request_payload,
    )
    if replay is not None:
        return PlayerNotificationStateMutationRead.model_validate(replay)
    event, _ = await _load_owned_notification_event(
        session=session, player_id=principal.player_id, event_id=event_id
    )
    state = await _get_or_create_notification_state(
        session=session, player_id=principal.player_id, event_id=event.id
    )
    state.acknowledged_at = datetime.now(tz=UTC)
    _record_engagement_event(
        session=session,
        player_id=principal.player_id,
        sect_id=event.sect_id,
        event_type="notification_acknowledge",
    )
    await session.flush()
    response = PlayerNotificationStateMutationRead(
        event_id=event.id,
        acknowledged_at=state.acknowledged_at,
        dismissed_at=state.dismissed_at,
    )
    await _store_player_mutation_response(
        session=session,
        player_id=principal.player_id,
        operation=operation,
        idempotency_key=idempotency_key,
        request_payload=request_payload,
        response_payload=response.model_dump(mode="json"),
    )
    return response


@router.post(
    "/notifications/acknowledge/batch",
    response_model=PlayerNotificationBatchStateMutationRead,
)
async def acknowledge_notifications_batch(
    payload: PlayerNotificationBatchStateMutationRequest,
    session: DB,
    principal: CurrentPrincipal,
    idempotency_key: str = Header(alias="Idempotency-Key", min_length=8, max_length=160),
) -> PlayerNotificationBatchStateMutationRead:
    operation = "notification.acknowledge.batch"
    normalized_event_ids = sorted({str(event_id) for event_id in payload.event_ids})
    request_payload = {"event_ids": normalized_event_ids}
    replay = await _get_player_mutation_replay(
        session=session,
        player_id=principal.player_id,
        operation=operation,
        idempotency_key=idempotency_key,
        request_payload=request_payload,
    )
    if replay is not None:
        return PlayerNotificationBatchStateMutationRead.model_validate(replay)
    updated: list[PlayerNotificationStateMutationRead] = []
    missing_event_ids: list[UUID] = []

    for event_id in _dedupe_event_ids(payload.event_ids):
        try:
            event, _ = await _load_owned_notification_event(
                session=session,
                player_id=principal.player_id,
                event_id=event_id,
            )
        except ApiError as exc:
            if exc.code == "NOTIFICATION_NOT_FOUND":
                missing_event_ids.append(event_id)
                continue
            raise

        state = await _get_or_create_notification_state(
            session=session,
            player_id=principal.player_id,
            event_id=event.id,
        )
        state.acknowledged_at = datetime.now(tz=UTC)
        updated.append(
            PlayerNotificationStateMutationRead(
                event_id=event.id,
                acknowledged_at=state.acknowledged_at,
                dismissed_at=state.dismissed_at,
            )
        )
        _record_engagement_event(
            session=session,
            player_id=principal.player_id,
            sect_id=event.sect_id,
            event_type="notification_acknowledge",
        )

    await session.flush()
    response = PlayerNotificationBatchStateMutationRead(
        requested_count=len(payload.event_ids),
        updated_count=len(updated),
        missing_count=len(missing_event_ids),
        updated=updated,
        missing_event_ids=missing_event_ids,
    )
    await _store_player_mutation_response(
        session=session,
        player_id=principal.player_id,
        operation=operation,
        idempotency_key=idempotency_key,
        request_payload=request_payload,
        response_payload=response.model_dump(mode="json"),
    )
    return response


@router.post(
    "/notifications/{event_id}/dismiss", response_model=PlayerNotificationStateMutationRead
)
async def dismiss_notification(
    event_id: UUID,
    session: DB,
    principal: CurrentPrincipal,
    idempotency_key: str = Header(alias="Idempotency-Key", min_length=8, max_length=160),
) -> PlayerNotificationStateMutationRead:
    operation = "notification.dismiss"
    request_payload = {"event_id": str(event_id)}
    replay = await _get_player_mutation_replay(
        session=session,
        player_id=principal.player_id,
        operation=operation,
        idempotency_key=idempotency_key,
        request_payload=request_payload,
    )
    if replay is not None:
        return PlayerNotificationStateMutationRead.model_validate(replay)
    event, _ = await _load_owned_notification_event(
        session=session, player_id=principal.player_id, event_id=event_id
    )
    state = await _get_or_create_notification_state(
        session=session, player_id=principal.player_id, event_id=event.id
    )
    now = datetime.now(tz=UTC)
    state.dismissed_at = now
    state.acknowledged_at = state.acknowledged_at or now
    _record_engagement_event(
        session=session,
        player_id=principal.player_id,
        sect_id=event.sect_id,
        event_type="notification_dismiss",
    )
    await session.flush()
    response = PlayerNotificationStateMutationRead(
        event_id=event.id,
        acknowledged_at=state.acknowledged_at,
        dismissed_at=state.dismissed_at,
    )
    await _store_player_mutation_response(
        session=session,
        player_id=principal.player_id,
        operation=operation,
        idempotency_key=idempotency_key,
        request_payload=request_payload,
        response_payload=response.model_dump(mode="json"),
    )
    return response


@router.post(
    "/notifications/dismiss/batch",
    response_model=PlayerNotificationBatchStateMutationRead,
)
async def dismiss_notifications_batch(
    payload: PlayerNotificationBatchStateMutationRequest,
    session: DB,
    principal: CurrentPrincipal,
    idempotency_key: str = Header(alias="Idempotency-Key", min_length=8, max_length=160),
) -> PlayerNotificationBatchStateMutationRead:
    operation = "notification.dismiss.batch"
    normalized_event_ids = sorted({str(event_id) for event_id in payload.event_ids})
    request_payload = {"event_ids": normalized_event_ids}
    replay = await _get_player_mutation_replay(
        session=session,
        player_id=principal.player_id,
        operation=operation,
        idempotency_key=idempotency_key,
        request_payload=request_payload,
    )
    if replay is not None:
        return PlayerNotificationBatchStateMutationRead.model_validate(replay)
    updated: list[PlayerNotificationStateMutationRead] = []
    missing_event_ids: list[UUID] = []

    for event_id in _dedupe_event_ids(payload.event_ids):
        try:
            event, _ = await _load_owned_notification_event(
                session=session,
                player_id=principal.player_id,
                event_id=event_id,
            )
        except ApiError as exc:
            if exc.code == "NOTIFICATION_NOT_FOUND":
                missing_event_ids.append(event_id)
                continue
            raise

        state = await _get_or_create_notification_state(
            session=session,
            player_id=principal.player_id,
            event_id=event.id,
        )
        now = datetime.now(tz=UTC)
        state.dismissed_at = now
        state.acknowledged_at = state.acknowledged_at or now
        updated.append(
            PlayerNotificationStateMutationRead(
                event_id=event.id,
                acknowledged_at=state.acknowledged_at,
                dismissed_at=state.dismissed_at,
            )
        )
        _record_engagement_event(
            session=session,
            player_id=principal.player_id,
            sect_id=event.sect_id,
            event_type="notification_dismiss",
        )

    await session.flush()
    response = PlayerNotificationBatchStateMutationRead(
        requested_count=len(payload.event_ids),
        updated_count=len(updated),
        missing_count=len(missing_event_ids),
        updated=updated,
        missing_event_ids=missing_event_ids,
    )
    await _store_player_mutation_response(
        session=session,
        player_id=principal.player_id,
        operation=operation,
        idempotency_key=idempotency_key,
        request_payload=request_payload,
        response_payload=response.model_dump(mode="json"),
    )
    return response


def _mutation_request_hash(payload: Mapping[str, object]) -> str:
    canonical = json.dumps(dict(payload), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


async def _get_player_mutation_replay(
    *,
    session: DB,
    player_id: UUID,
    operation: str,
    idempotency_key: str,
    request_payload: Mapping[str, object],
) -> dict[str, object] | None:
    started_at = time.perf_counter()
    lock_identity = f"{player_id}:{operation}:{idempotency_key}"
    await session.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:lock_identity, 0))"),
        {"lock_identity": lock_identity},
    )
    record = await session.scalar(
        select(PlayerMutationIdempotencyORM).where(
            PlayerMutationIdempotencyORM.player_id == player_id,
            PlayerMutationIdempotencyORM.operation == operation,
            PlayerMutationIdempotencyORM.idempotency_key == idempotency_key,
        )
    )
    if record is None:
        return None
    request_hash = _mutation_request_hash(request_payload)
    if record.request_hash != request_hash:
        _record_player_mutation_metric(session, operation, "key_conflict", started_at)
        await session.flush()
        commit = getattr(session, "commit", None)
        if commit is not None:
            await commit()
        raise ApiError(
            code="IDEMPOTENCY_KEY_CONFLICT",
            message="Idempotency-Key was reused with a different mutation payload.",
            status=409,
        )
    _record_player_mutation_metric(session, operation, "replay_hit", started_at)
    return dict(record.response_payload)


async def _store_player_mutation_response(
    *,
    session: DB,
    player_id: UUID,
    operation: str,
    idempotency_key: str,
    request_payload: Mapping[str, object],
    response_payload: dict[str, object],
) -> None:
    _record_player_mutation_metric(session, operation, "first_commit", time.perf_counter())
    session.add(
        PlayerMutationIdempotencyORM(
            player_id=player_id,
            operation=operation,
            idempotency_key=idempotency_key,
            request_hash=_mutation_request_hash(request_payload),
            response_payload=response_payload,
            created_at=datetime.now(tz=UTC),
        )
    )
    await session.flush()


def _record_player_mutation_metric(
    session: DB,
    operation: str,
    outcome: str,
    started_at: float,
) -> None:
    session.add(
        PlayerMutationReplayMetricORM(
            operation=operation,
            outcome=outcome,
            latency_ms=max(0, int((time.perf_counter() - started_at) * 1000)),
            occurred_at=datetime.now(tz=UTC),
        )
    )


async def _load_owned_notification_event(
    *,
    session: DB,
    player_id: UUID,
    event_id: UUID,
) -> tuple[EventORM, str]:
    row = (
        await session.execute(
            select(EventORM, SectORM.name)
            .join(SectORM, SectORM.id == EventORM.sect_id)
            .where(
                EventORM.id == event_id,
                SectORM.player_id == player_id,
                cast(EventORM.event_type, String) == EventType.DISCOVERY.value,
                EventORM.context["system"].as_string() == "sect_evolution",
            )
        )
    ).first()
    if row is None:
        raise ApiError(
            code="NOTIFICATION_NOT_FOUND",
            message="Notification was not found for the current player.",
            status=404,
            details={"event_id": str(event_id)},
        )
    return row[0], str(row[1])


async def _get_or_create_notification_state(
    *,
    session: DB,
    player_id: UUID,
    event_id: UUID,
) -> PlayerNotificationORM:
    row = await session.scalar(
        select(PlayerNotificationORM).where(
            PlayerNotificationORM.player_id == player_id,
            PlayerNotificationORM.event_id == event_id,
        )
    )
    if row is not None:
        return row
    row = PlayerNotificationORM(
        player_id=player_id,
        event_id=event_id,
        created_at=datetime.now(tz=UTC),
        acknowledged_at=None,
        dismissed_at=None,
    )
    session.add(row)
    await session.flush()
    return row


def _dedupe_event_ids(event_ids: list[UUID]) -> list[UUID]:
    seen: set[UUID] = set()
    ordered: list[UUID] = []
    for event_id in event_ids:
        if event_id in seen:
            continue
        seen.add(event_id)
        ordered.append(event_id)
    return ordered


@router.get("/agents", response_model=list[AgentRead])
async def list_agents(
    service: AgentQuery,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
    sect_id: UUID | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[AgentRead]:
    if sect_id is not None:
        await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=sect_id)
    agents = await service.list_agents(
        player_id=principal.player_id,
        sect_id=sect_id,
        limit=limit,
        offset=offset,
    )
    return [AgentRead.model_validate(agent) for agent in agents]


@router.get("/agents/{agent_id}/development", response_model=AgentDevelopmentRead)
async def get_agent_development(
    agent_id: UUID,
    session: DB,
    response: Response,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
) -> AgentDevelopmentRead:
    await enforce_agent_ownership(
        service=auth_service,
        principal=principal,
        agent_id=agent_id,
    )
    response.headers["Cache-Control"] = "private, no-store"
    recent_growth_subquery = (
        select(AgentAttributeGrowthORM)
        .where(
            AgentAttributeGrowthORM.agent_id == agent_id,
            AgentAttributeGrowthORM.attribute_key == "wisdom",
        )
        .order_by(
            AgentAttributeGrowthORM.new_value.desc(),
            AgentAttributeGrowthORM.id.desc(),
        )
        .limit(11)
        .subquery()
    )
    recent_growth = aliased(AgentAttributeGrowthORM, recent_growth_subquery)
    growth_action = aliased(SectActionIdempotencyORM)
    growth_event = aliased(EventORM)
    development_rows = (
        await session.execute(
            select(AgentAttributeStateORM, recent_growth, growth_action, growth_event)
            .select_from(AgentORM)
            .outerjoin(
                AgentAttributeStateORM,
                and_(
                    AgentAttributeStateORM.agent_id == AgentORM.id,
                    AgentAttributeStateORM.attribute_key == "wisdom",
                ),
            )
            .outerjoin(recent_growth, recent_growth.agent_id == AgentORM.id)
            .outerjoin(
                growth_action,
                growth_action.id == recent_growth.source_action_id,
            )
            .outerjoin(
                growth_event,
                growth_event.id == recent_growth.source_event_id,
            )
            .where(AgentORM.id == agent_id)
            .order_by(recent_growth.new_value.desc(), recent_growth.id.desc())
        )
    ).all()
    if not development_rows:
        raise ApiError(
            code="AUTH_OWNERSHIP_VIOLATION",
            message="You do not own this agent.",
            status=403,
        )
    state = development_rows[0][0]
    recent_rows: list[tuple[AgentAttributeGrowthORM, ResearchFocus | None]] = []
    for _, growth_row, action_row, event_row in development_rows:
        if growth_row is None:
            continue
        if action_row is None or event_row is None:
            raise ApiError(
                code="AGENT_DEVELOPMENT_SOURCE_INCONSISTENT",
                message="Character development sources could not be reconciled.",
                status=500,
            )
        action_payload = (
            action_row.response_payload if isinstance(action_row.response_payload, dict) else {}
        )
        event_context = event_row.context if isinstance(event_row.context, dict) else {}
        try:
            action_focus = parse_research_focus(action_payload.get("research_focus"))
            event_focus = parse_research_focus(event_context.get("research_focus"))
        except ValueError as exc:
            raise ApiError(
                code="AGENT_DEVELOPMENT_SOURCE_INCONSISTENT",
                message="Character development sources could not be reconciled.",
                status=500,
            ) from exc
        if (
            action_row.status != "resolved"
            or action_row.resolution_event_id != growth_row.source_event_id
            or action_payload.get("action") != "research"
            or str(action_payload.get("acting_agent_id")) != str(agent_id)
            or action_row.sect_id != event_row.sect_id
            or action_focus != event_focus
        ):
            raise ApiError(
                code="AGENT_DEVELOPMENT_SOURCE_INCONSISTENT",
                message="Character development sources could not be reconciled.",
                status=500,
            )
        recent_rows.append((growth_row, action_focus))
    if (state is None) != (not recent_rows) or (
        state is not None and recent_rows and state.current_value != recent_rows[0][0].new_value
    ):
        raise ApiError(
            code="AGENT_DEVELOPMENT_PROJECTION_INCONSISTENT",
            message="Character development records could not be reconciled.",
            status=500,
        )

    wisdom_read = AgentWisdomRead(
        status="available" if state is not None else "not_started",
        value=state.current_value if state is not None else None,
        recent_changes=[
            AgentAttributeGrowthRead(
                previous_value=row.previous_value,
                gained_value=row.gained_value,
                new_value=row.new_value,
                source_event_id=row.source_event_id,
                source_occurred_at=row.source_occurred_at,
                ruleset_version=row.ruleset_version,
                research_focus=research_focus,
            )
            for row, research_focus in recent_rows[:10]
        ],
        history_truncated=len(recent_rows) > 10,
    )

    recent_discovery_subquery = (
        select(AgentAttributeGrowthORM)
        .where(
            AgentAttributeGrowthORM.agent_id == agent_id,
            AgentAttributeGrowthORM.attribute_key == ATTRIBUTE_DISCOVERY,
        )
        .order_by(
            AgentAttributeGrowthORM.created_at.desc(),
            AgentAttributeGrowthORM.id.desc(),
        )
        .limit(11)
        .subquery()
    )
    discovery_growth = aliased(AgentAttributeGrowthORM, recent_discovery_subquery)
    discovery_event = aliased(EventORM)
    discovery_participant = aliased(EventParticipantORM)
    discovery_rows = (
        await session.execute(
            select(
                AgentORM.sect_id,
                AgentAttributeStateORM,
                discovery_growth,
                discovery_event,
                discovery_participant,
            )
            .select_from(AgentORM)
            .outerjoin(
                AgentAttributeStateORM,
                and_(
                    AgentAttributeStateORM.agent_id == AgentORM.id,
                    AgentAttributeStateORM.attribute_key == ATTRIBUTE_DISCOVERY,
                ),
            )
            .outerjoin(discovery_growth, discovery_growth.agent_id == AgentORM.id)
            .outerjoin(
                discovery_event,
                discovery_event.id == discovery_growth.source_event_id,
            )
            .outerjoin(
                discovery_participant,
                and_(
                    discovery_participant.event_id == discovery_event.id,
                    discovery_participant.agent_id == AgentORM.id,
                    discovery_participant.role.in_(
                        (EventParticipantRole.INITIATOR, EventParticipantRole.WITNESS)
                    ),
                ),
            )
            .where(AgentORM.id == agent_id)
            .order_by(discovery_growth.created_at.desc(), discovery_growth.id.desc())
        )
    ).all()
    if not discovery_rows:
        raise ApiError(
            code="AUTH_OWNERSHIP_VIOLATION",
            message="You do not own this agent.",
            status=403,
        )
    discovery_state = discovery_rows[0][1]
    discovery_changes: list[AgentAttributeGrowthRead] = []
    for sect_id, _, growth_row, event_row, participant_row in discovery_rows:
        if growth_row is None:
            continue
        context = (
            event_row.context
            if event_row is not None and isinstance(event_row.context, dict)
            else {}
        )
        contributor_ids = context.get("recovery_contributor_agent_ids")
        power_sources = context.get("power_sources")
        artifacts = context.get("artifact_ids")
        if (
            event_row is None
            or participant_row is None
            or event_row.event_type is not EventType.DISCOVERY
            or event_row.sect_id != sect_id
            or growth_row.source_action_id is not None
            or growth_row.gained_value != 1
            or context.get("source") != "expedition_artifact_recovery"
            or context.get("outcome") != "successful_artifact_recovery"
            or not isinstance(artifacts, list)
            or not artifacts
            or not isinstance(contributor_ids, list)
        ):
            raise ApiError(
                code="AGENT_DEVELOPMENT_SOURCE_INCONSISTENT",
                message="Character development sources could not be reconciled.",
                status=500,
            )
        if growth_row.ruleset_version == LEGACY_DISCOVERY_RULESET_VERSION:
            contributor_power = (
                power_sources.get(str(agent_id)) if isinstance(power_sources, dict) else None
            )
            combat_power = (
                contributor_power.get("combat_power")
                if isinstance(contributor_power, dict)
                else None
            )
            attribution_valid = (
                str(agent_id) in contributor_ids
                and not isinstance(combat_power, bool)
                and isinstance(combat_power, (int, float))
                and combat_power > 0
            )
        elif growth_row.ruleset_version == DISCOVERY_RULESET_VERSION:
            recovery_agent = context.get("recovery_agent_id")
            recovery_investigation = context.get("recovery_investigation")
            discovery_input_value = context.get("discovery_input_value")
            attribution_valid = (
                recovery_agent == str(agent_id)
                and contributor_ids == [str(agent_id)]
                and participant_row.role is EventParticipantRole.INITIATOR
                and isinstance(recovery_investigation, dict)
                and recovery_investigation.get("agent_id") == str(agent_id)
                and recovery_investigation.get("status") == "completed"
                and recovery_investigation.get("evidence_artifact_ids") == artifacts
                and context.get("discovery_ruleset_version") == DISCOVERY_EXPEDITION_RULESET_VERSION
                and isinstance(discovery_input_value, int)
                and not isinstance(discovery_input_value, bool)
                and 0 <= discovery_input_value <= 100
                and growth_row.previous_value == discovery_input_value
            )
        else:
            attribution_valid = False
        if not attribution_valid:
            raise ApiError(
                code="AGENT_DEVELOPMENT_SOURCE_INCONSISTENT",
                message="Character development sources could not be reconciled.",
                status=500,
            )
        discovery_changes.append(
            AgentAttributeGrowthRead(
                previous_value=growth_row.previous_value,
                gained_value=growth_row.gained_value,
                new_value=growth_row.new_value,
                source_event_id=growth_row.source_event_id,
                source_occurred_at=growth_row.source_occurred_at,
                ruleset_version=growth_row.ruleset_version,
            )
        )
    if (discovery_state is None) != (not discovery_changes) or (
        discovery_state is not None
        and discovery_changes
        and discovery_state.current_value != discovery_changes[0].new_value
    ):
        raise ApiError(
            code="AGENT_DEVELOPMENT_PROJECTION_INCONSISTENT",
            message="Character development records could not be reconciled.",
            status=500,
        )

    recent_exploration_subquery = (
        select(AgentAttributeGrowthORM)
        .where(
            AgentAttributeGrowthORM.agent_id == agent_id,
            AgentAttributeGrowthORM.attribute_key == ATTRIBUTE_EXPLORATION,
        )
        .order_by(AgentAttributeGrowthORM.created_at.desc(), AgentAttributeGrowthORM.id.desc())
        .limit(11)
        .subquery()
    )
    exploration_growth = aliased(AgentAttributeGrowthORM, recent_exploration_subquery)
    exploration_event = aliased(EventORM)
    exploration_participant = aliased(EventParticipantORM)
    exploration_familiarity = aliased(AgentRouteFamiliarityORM)
    exploration_route = aliased(ExplorationRouteORM)
    exploration_site = aliased(HistoricalSiteORM)
    exploration_site_source_event = aliased(WorldEventORM)
    exploration_rows = (
        await session.execute(
            select(
                AgentORM.sect_id,
                AgentAttributeStateORM,
                exploration_growth,
                exploration_event,
                exploration_participant,
                exploration_familiarity,
                exploration_route,
                exploration_site,
                exploration_site_source_event,
            )
            .select_from(AgentORM)
            .outerjoin(
                AgentAttributeStateORM,
                and_(
                    AgentAttributeStateORM.agent_id == AgentORM.id,
                    AgentAttributeStateORM.attribute_key == ATTRIBUTE_EXPLORATION,
                ),
            )
            .outerjoin(exploration_growth, exploration_growth.agent_id == AgentORM.id)
            .outerjoin(
                exploration_event,
                exploration_event.id == exploration_growth.source_event_id,
            )
            .outerjoin(
                exploration_participant,
                and_(
                    exploration_participant.event_id == exploration_event.id,
                    exploration_participant.agent_id == AgentORM.id,
                    exploration_participant.role == EventParticipantRole.TRAVERSER,
                ),
            )
            .outerjoin(
                exploration_familiarity,
                and_(
                    exploration_familiarity.agent_id == AgentORM.id,
                    exploration_familiarity.first_traversal_event_id
                    == exploration_growth.source_event_id,
                ),
            )
            .outerjoin(
                exploration_route,
                exploration_route.id == exploration_familiarity.route_id,
            )
            .outerjoin(exploration_site, exploration_site.id == exploration_route.site_id)
            .outerjoin(
                exploration_site_source_event,
                exploration_site_source_event.event_id == exploration_site.source_event_id,
            )
            .where(AgentORM.id == agent_id)
            .order_by(exploration_growth.created_at.desc(), exploration_growth.id.desc())
        )
    ).all()
    if not exploration_rows:
        raise ApiError(
            code="AUTH_OWNERSHIP_VIOLATION",
            message="You do not own this agent.",
            status=403,
        )
    exploration_state = exploration_rows[0][1]
    exploration_changes: list[AgentAttributeGrowthRead] = []
    for (
        sect_id,
        _,
        growth_row,
        event_row,
        participant_row,
        familiarity_row,
        route_row,
        site_row,
        site_source_event_row,
    ) in exploration_rows:
        if growth_row is None:
            continue
        context = (
            event_row.context
            if event_row is not None and isinstance(event_row.context, dict)
            else {}
        )
        actual_ids = context.get("actual_traverser_ids")
        novel_ids = context.get("novel_traverser_ids")
        growth_facts = context.get("exploration_growth")
        matching_growth = (
            next(
                (
                    item
                    for item in growth_facts
                    if isinstance(item, dict) and item.get("agent_id") == str(agent_id)
                ),
                None,
            )
            if isinstance(growth_facts, list)
            else None
        )
        route_id_raw = context.get("route_id")
        site_id_raw = context.get("site_id")
        site_source_event_id_raw = context.get("site_source_event_id")
        try:
            route_id = UUID(route_id_raw) if isinstance(route_id_raw, str) else None
            site_id = UUID(site_id_raw) if isinstance(site_id_raw, str) else None
            site_source_event_id = (
                UUID(site_source_event_id_raw)
                if isinstance(site_source_event_id_raw, str)
                else None
            )
        except ValueError:
            route_id = site_id = site_source_event_id = None
        actual_ids_valid = isinstance(actual_ids, list) and all(
            isinstance(value, str) for value in actual_ids
        )
        novel_ids_valid = isinstance(novel_ids, list) and all(
            isinstance(value, str) for value in novel_ids
        )
        growth_values_valid = matching_growth is not None and all(
            type(matching_growth.get(field)) is int
            for field in ("previous_value", "gained_value", "new_value")
        )
        if (
            event_row is None
            or participant_row is None
            or familiarity_row is None
            or route_row is None
            or site_row is None
            or site_source_event_row is None
            or event_row.event_type is not EventType.EXPLORATION
            or event_row.sect_id != sect_id
            or growth_row.source_action_id is not None
            or growth_row.gained_value != 1
            or growth_row.ruleset_version != EXPLORATION_ROUTE_RULESET_VERSION
            or context.get("system") != "exploration_route_traversal"
            or context.get("source") != "authored_route_traversal"
            or context.get("outcome") != "completed"
            or participant_row.role is not EventParticipantRole.TRAVERSER
            or not actual_ids_valid
            or str(agent_id) not in actual_ids
            or len(actual_ids) != len(set(actual_ids))
            or not novel_ids_valid
            or str(agent_id) not in novel_ids
            or len(novel_ids) != len(set(novel_ids))
            or matching_growth is None
            or not growth_values_valid
            or matching_growth.get("previous_value") != growth_row.previous_value
            or matching_growth.get("gained_value") != growth_row.gained_value
            or matching_growth.get("new_value") != growth_row.new_value
            or route_id is None
            or site_id is None
            or site_source_event_id is None
            or type(context.get("route_version")) is not int
            or context.get("route_version") != familiarity_row.route_version
            or familiarity_row.first_traversal_event_id != growth_row.source_event_id
            or route_row.id != route_id
            or route_row.sect_id != sect_id
            or route_row.site_id != site_id
            or site_row.id != site_id
            or site_row.source_event_id != site_source_event_id
            or site_source_event_row.event_id != site_source_event_id
            or (
                site_row.origin_sect_id is not None
                and site_source_event_row.sect_id != site_row.origin_sect_id
            )
            or (
                site_row.visibility_scope == "private"
                and site_row.origin_sect_id != sect_id
            )
        ):
            raise ApiError(
                code="AGENT_DEVELOPMENT_SOURCE_INCONSISTENT",
                message="Character development sources could not be reconciled.",
                status=500,
            )
        exploration_changes.append(
            AgentAttributeGrowthRead(
                previous_value=growth_row.previous_value,
                gained_value=growth_row.gained_value,
                new_value=growth_row.new_value,
                source_event_id=growth_row.source_event_id,
                source_occurred_at=growth_row.source_occurred_at,
                ruleset_version=growth_row.ruleset_version,
            )
        )
    if (exploration_state is None) != (not exploration_changes) or (
        exploration_state is not None
        and exploration_changes
        and exploration_state.current_value != exploration_changes[0].new_value
    ):
        raise ApiError(
            code="AGENT_DEVELOPMENT_PROJECTION_INCONSISTENT",
            message="Character development records could not be reconciled.",
            status=500,
        )

    return AgentDevelopmentRead(
        wisdom=wisdom_read,
        perception=AgentPerceptionRead.model_validate(
            await attribute_development_projection(
                session, agent_id=agent_id, sect_id=sect_id, attribute="perception"
            )
        ),
        strength=AgentStrengthRead.model_validate(
            await attribute_development_projection(
                session, agent_id=agent_id, sect_id=sect_id, attribute="strength"
            )
        ),
        survival=AgentSurvivalRead.model_validate(
            await survival_development_projection(session, agent_id=agent_id, sect_id=sect_id)
        ),
        discovery=AgentDiscoveryRead(
            status="available" if discovery_state is not None else "not_started",
            value=discovery_state.current_value if discovery_state is not None else None,
            recent_changes=discovery_changes[:10],
            history_truncated=len(discovery_changes) > 10,
        ),
        exploration=AgentExplorationRead(
            status="available" if exploration_state is not None else "not_started",
            value=exploration_state.current_value if exploration_state is not None else None,
            recent_changes=exploration_changes[:10],
            history_truncated=len(exploration_changes) > 10,
        ),
    )


@router.get("/events", response_model=list[EventRead])
async def list_events(
    service: EventQuery,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
    sect_id: UUID | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[EventRead]:
    if sect_id is not None:
        await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=sect_id)
    events = await service.list_events(
        player_id=principal.player_id,
        sect_id=sect_id,
        limit=limit,
        offset=offset,
    )
    return [EventRead.model_validate(event) for event in events]


@router.get("/events/{event_id}/consequences", response_model=EventConsequencesRead)
async def get_event_consequences(
    event_id: UUID,
    session: DB,
    principal: CurrentPrincipal,
) -> EventConsequencesRead:
    event = await session.scalar(
        select(EventORM)
        .join(SectORM, SectORM.id == EventORM.sect_id)
        .where(
            EventORM.id == event_id,
            SectORM.player_id == principal.player_id,
        )
        .options(selectinload(EventORM.participants))
    )
    if event is None:
        raise ApiError(code="EVENT_NOT_FOUND", message="Event record not found.", status=404)

    source_keys = ("source_event_id", "root_event_id", "relationship_event_id")
    source_ids: list[UUID] = []
    for key in source_keys:
        value = (event.context or {}).get(key)
        if not isinstance(value, str):
            continue
        try:
            source_ids.append(UUID(value))
        except ValueError:
            continue
    linked = list(
        (
            await session.scalars(
                select(EventORM)
                .where(
                    EventORM.sect_id == event.sect_id,
                    EventORM.id != event.id,
                    or_(
                        EventORM.id.in_(source_ids),
                        *(
                            EventORM.context[key].as_string() == str(event.id)
                            for key in source_keys
                        ),
                    ),
                )
                .options(selectinload(EventORM.participants))
                .order_by(
                    EventORM.simulation_date.asc().nulls_last(),
                    EventORM.stream_version.asc().nulls_last(),
                    EventORM.id.asc(),
                )
                .limit(201)
            )
        ).all()
    )
    ids = [event.id, *(row.id for row in linked[:200])]
    relationships = list(
        (
            await session.scalars(
                select(RelationshipChangeORM)
                .join(EventORM, EventORM.id == RelationshipChangeORM.relationship_event_id)
                .where(
                    RelationshipChangeORM.sect_id == event.sect_id,
                    RelationshipChangeORM.relationship_event_id.in_(ids),
                )
                .order_by(
                    EventORM.simulation_date.asc().nulls_last(),
                    EventORM.stream_version.asc().nulls_last(),
                    RelationshipChangeORM.id.asc(),
                )
                .limit(201)
            )
        ).all()
    )
    memories = list(
        (
            await session.scalars(
                select(MemoryORM)
                .join(AgentORM, AgentORM.id == MemoryORM.agent_id)
                .outerjoin(
                    EventORM,
                    EventORM.id == func.coalesce(MemoryORM.source_event_id, MemoryORM.event_id),
                )
                .where(
                    AgentORM.sect_id == event.sect_id,
                    or_(
                        MemoryORM.source_event_id.in_(ids),
                        MemoryORM.source_event_id.is_(None) & MemoryORM.event_id.in_(ids),
                    ),
                )
                .order_by(
                    EventORM.simulation_date.asc().nulls_last(),
                    EventORM.stream_version.asc().nulls_last(),
                    MemoryORM.id.asc(),
                )
                .limit(201)
            )
        ).all()
    )
    chronicles = list(
        (
            await session.scalars(
                select(StoryORM)
                .join(EventORM, EventORM.id == StoryORM.event_id)
                .where(StoryORM.sect_id == event.sect_id, StoryORM.event_id.in_(ids))
                .order_by(
                    EventORM.simulation_date.asc().nulls_last(),
                    EventORM.stream_version.asc().nulls_last(),
                    StoryORM.id.asc(),
                )
                .limit(201)
            )
        ).all()
    )
    journal_rows = (
        await session.execute(
            select(AgentJournalORM, AgentORM.name)
            .join(AgentORM, AgentORM.id == AgentJournalORM.agent_id)
            .join(EventORM, EventORM.id == AgentJournalORM.linked_event_id)
            .where(
                AgentJournalORM.sect_id == event.sect_id,
                AgentORM.sect_id == event.sect_id,
                AgentJournalORM.linked_event_id.in_(ids),
            )
            .order_by(
                EventORM.simulation_date.asc().nulls_last(),
                EventORM.stream_version.asc().nulls_last(),
                AgentJournalORM.id.asc(),
            )
            .limit(201)
        )
    ).all()
    daily_rows = []
    day_event_ids: list[UUID] = []
    event_simulation_date = getattr(event, "simulation_date", None)
    if event_simulation_date is not None:
        daily_rows = list(
            (
                await session.scalars(
                    select(DailyChronicleORM)
                    .join(
                        DailySimulationRunORM,
                        DailySimulationRunORM.id == DailyChronicleORM.run_id,
                    )
                    .where(
                        DailyChronicleORM.sect_id == event.sect_id,
                        DailyChronicleORM.simulation_date == event_simulation_date,
                        DailySimulationRunORM.sect_id == event.sect_id,
                    )
                    .order_by(DailyChronicleORM.generated_at, DailyChronicleORM.id)
                    .limit(201)
                )
            ).all()
        )
        day_event_ids = list(
            (
                await session.scalars(
                    select(EventORM.id)
                    .where(
                        EventORM.sect_id == event.sect_id,
                        EventORM.simulation_date == event_simulation_date,
                    )
                    .order_by(EventORM.id)
                    .limit(501)
                )
            ).all()
        )
    return EventConsequencesRead(
        event=EventRead.model_validate(event),
        linked_events=[EventRead.model_validate(row) for row in linked[:200]],
        relationships=[
            RelationshipHistoryEntryRead.model_validate(row) for row in relationships[:200]
        ],
        memories=[AgentMemoryRead.model_validate(row) for row in memories[:200]],
        chronicles=[ChronicleRead.model_validate(row) for row in chronicles[:200]],
        daily_chronicles=[
            DailyChronicleSourceRead(
                chronicle=DailyChronicleRead(
                    id=row.id,
                    sect_id=row.sect_id,
                    simulation_date=row.simulation_date,
                    narrative=row.narrative,
                    generation_mode=row.generation_mode,
                    used_fallback=row.used_fallback,
                    generated_at=row.generated_at,
                ),
                source_event_ids=day_event_ids[:500],
            )
            for row in daily_rows[:200]
        ],
        journals=[
            AgentJournalRead(
                agent_id=row.agent_id,
                agent_name=name,
                text=row.entry_text,
                linked_event_id=row.linked_event_id,
            )
            for row, name in journal_rows[:200]
        ],
        truncated=any(
            len(rows) > 200
            for rows in (linked, relationships, memories, chronicles, journal_rows, daily_rows)
        )
        or len(day_event_ids) > 500,
    )


@router.get("/chronicle", response_model=list[ChronicleRead])
async def list_chronicle(
    service: ChronicleQuery,
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
    sect_id: UUID | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[ChronicleRead]:
    if sect_id is not None:
        await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=sect_id)
    stories = await service.list_chronicle(
        player_id=principal.player_id,
        sect_id=sect_id,
        limit=limit,
        offset=offset,
    )
    if stories:
        _record_engagement_event(
            session=session,
            player_id=principal.player_id,
            sect_id=sect_id,
            event_type="chronicle_open",
            metadata={"returned_count": len(stories)},
        )
        now = datetime.now(tz=UTC)
        recent_decision = await session.scalar(
            select(func.count())
            .select_from(PlayerEngagementEventORM)
            .where(
                PlayerEngagementEventORM.player_id == principal.player_id,
                PlayerEngagementEventORM.event_type == "decision_completed",
                PlayerEngagementEventORM.created_at >= now - timedelta(days=7),
                PlayerEngagementEventORM.created_at < now - timedelta(minutes=1),
            )
        )
        return_signal_recorded = await session.scalar(
            select(func.count())
            .select_from(PlayerEngagementEventORM)
            .where(
                PlayerEngagementEventORM.player_id == principal.player_id,
                PlayerEngagementEventORM.event_type == "return_after_consequence",
                PlayerEngagementEventORM.created_at
                >= now.replace(hour=0, minute=0, second=0, microsecond=0),
            )
        )
        if recent_decision and not return_signal_recorded:
            _record_engagement_event(
                session=session,
                player_id=principal.player_id,
                sect_id=sect_id,
                event_type="return_after_consequence",
                metadata={"returned_count": len(stories)},
            )
    return [ChronicleRead.model_validate(story) for story in stories]


@router.get("/daily-chronicles", response_model=list[DailyChronicleRead])
async def list_daily_chronicles(
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
    sect_id: UUID,
    limit: int = Query(default=14, ge=1, le=60),
    offset: int = Query(default=0, ge=0),
) -> list[DailyChronicleRead]:
    await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=sect_id)
    chronicles = (
        (
            await session.execute(
                select(DailyChronicleORM)
                .where(DailyChronicleORM.sect_id == sect_id)
                .order_by(
                    DailyChronicleORM.simulation_date.desc(),
                    DailyChronicleORM.generated_at.desc(),
                )
                .offset(offset)
                .limit(limit)
            )
        )
        .scalars()
        .all()
    )
    journals_by_chronicle: dict[UUID, list[AgentJournalRead]] = {}
    if chronicles:
        rows = (
            await session.execute(
                select(AgentJournalORM, AgentORM.name)
                .join(AgentORM, AgentORM.id == AgentJournalORM.agent_id)
                .where(AgentJournalORM.chronicle_id.in_([c.id for c in chronicles]))
                .order_by(AgentJournalORM.created_at.asc(), AgentORM.name.asc())
            )
        ).all()
        for journal, agent_name in rows:
            journals_by_chronicle.setdefault(journal.chronicle_id, []).append(
                AgentJournalRead(
                    agent_id=journal.agent_id,
                    agent_name=agent_name,
                    text=journal.entry_text,
                    linked_event_id=journal.linked_event_id,
                )
            )
    return [
        DailyChronicleRead(
            id=c.id,
            sect_id=c.sect_id,
            simulation_date=c.simulation_date,
            narrative=c.narrative,
            generation_mode=c.generation_mode,
            used_fallback=c.used_fallback,
            generated_at=c.generated_at,
            journals=journals_by_chronicle.get(c.id, []),
        )
        for c in chronicles
    ]


@router.get("/agents/{agent_id}/memories", response_model=list[AgentMemoryRead])
async def list_agent_memories(
    agent_id: UUID,
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
    limit: int = Query(default=50, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
) -> list[AgentMemoryRead]:
    await enforce_agent_ownership(service=auth_service, principal=principal, agent_id=agent_id)
    memories = (
        (
            await session.execute(
                select(MemoryORM)
                .where(MemoryORM.agent_id == agent_id)
                .order_by(
                    MemoryORM.importance.desc(),
                    MemoryORM.created_at.desc(),
                    MemoryORM.id.asc(),
                )
                .limit(limit)
                .offset(offset)
            )
        )
        .scalars()
        .all()
    )
    return [AgentMemoryRead.model_validate(m) for m in memories]


@router.post(
    "/steps",
    response_model=StepSubmissionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record steps",
    description=(
        "Legacy Qi is still emitted for compatibility, but Momentum is the primary sect "
        "budget used for runtime action costs."
    ),
)
async def post_steps(
    payload: StepSubmissionRequest,
    service: StepsRecorder,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
) -> StepSubmissionResponse:
    await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=payload.sect_id)
    recorded_at = payload.recorded_at or datetime.now(tz=UTC)
    activity, raw_qi, sect_qi_current, momentum_current, momentum_cap = await service.record_steps(
        player_id=principal.player_id,
        sect_id=payload.sect_id,
        steps=payload.steps,
        recorded_at=recorded_at,
    )
    return StepSubmissionResponse(
        activity_id=activity.id,
        player_id=activity.player_id,
        sect_id=activity.sect_id,
        steps=int(activity.magnitude),
        raw_qi=raw_qi,
        sect_qi_current=sect_qi_current,
        momentum_current=momentum_current,
        momentum_cap=momentum_cap,
        recorded_at=activity.recorded_at,
    )


@router.post(
    "/allocate-qi",
    response_model=QiAllocationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Legacy Qi allocation",
    description=(
        "This endpoint remains for compatibility only. Momentum is the active player-facing "
        "sect budget used for action costs."
    ),
)
async def allocate_qi(
    payload: QiAllocationRequest,
    service: QiAllocator,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
) -> QiAllocationRead:
    await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=payload.sect_id)
    allocation = await service.allocate(
        sect_id=payload.sect_id,
        reserve_qi=payload.reserve_qi,
        operations_qi=payload.operations_qi,
        development_qi=payload.development_qi,
        agent_pool_qi=payload.agent_pool_qi,
        emergency_qi=payload.emergency_qi,
        note=payload.note,
        allocated_at=payload.allocated_at or datetime.now(tz=UTC),
    )
    return QiAllocationRead.model_validate(allocation)


@router.post(
    "/sect-actions",
    response_model=SectActionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Execute a sect action using Momentum",
    description=(
        "Momentum is the primary runtime sect budget. Qi values remain only as legacy "
        "compatibility state."
    ),
)
async def execute_sect_action(
    payload: SectActionRequest,
    response: Response,
    session: DB,
    service: SectActionSvc,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
    idempotency_key: str = Header(alias="Idempotency-Key", min_length=8, max_length=160),
) -> SectActionRead:
    await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=payload.sect_id)
    response.headers["Cache-Control"] = "private, no-store"
    result = await service.execute_action(
        player_id=principal.player_id,
        sect_id=payload.sect_id,
        action=payload.action,
        idempotency_key=idempotency_key,
        target_agent_id=payload.target_agent_id,
        acting_agent_id=payload.acting_agent_id,
        research_focus=payload.research_focus,
        response_kind=payload.response_kind,
    )
    _record_engagement_event(
        session=session,
        player_id=principal.player_id,
        sect_id=payload.sect_id,
        event_type="action_submitted",
        metadata={
            "action": payload.action,
            "status": result.get("status", "committed"),
        },
    )
    _record_engagement_event(
        session=session,
        player_id=principal.player_id,
        sect_id=payload.sect_id,
        event_type="decision_completed",
        metadata={
            "action": payload.action,
            "target_agent_id": str(payload.target_agent_id) if payload.target_agent_id else None,
            "acting_agent_id": str(payload.acting_agent_id) if payload.acting_agent_id else None,
            "status": result.get("status", "committed"),
            "event_id": str(result["event_id"]) if result.get("event_id") else None,
        },
    )
    return SectActionRead(**result)


@router.post(
    "/founding-situations/responses",
    response_model=SectActionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Record a founding record response",
)
async def record_founding_situation_response(
    payload: FoundingSituationResponseRequest,
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
    idempotency_key: str = Header(alias="Idempotency-Key", min_length=8, max_length=160),
) -> SectActionRead:
    if not settings.story_issues_enabled:
        raise ApiError(
            code="FEATURE_NOT_FOUND", message="Story Issues are not enabled.", status=404
        )
    await enforce_sect_ownership(
        service=auth_service,
        principal=principal,
        sect_id=payload.sect_id,
    )
    response = FoundingSituationResponse.model_validate(payload.model_dump(exclude={"sect_id"}))
    result = await FoundingSituationService(session).record_response(
        actor_id=principal.player_id,
        sect_id=payload.sect_id,
        response=response,
        idempotency_key=idempotency_key,
    )
    return SectActionRead(**result)


@router.get("/sect-actions/active", response_model=list[SectActionLifecycleRead])
async def list_active_sect_actions(
    sect_id: UUID,
    response: Response,
    repository: SectActionLifecycleRepo,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
) -> list[SectActionLifecycleRead]:
    await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=sect_id)
    response.headers["Cache-Control"] = "private, no-store"
    rows = await repository.list_active(player_id=principal.player_id, sect_id=sect_id)
    result: list[SectActionLifecycleRead] = []
    for row in rows:
        payload = row.response_payload or {}
        target_agent_id = payload.get("target_agent_id")
        event_id = payload.get("event_id")
        if target_agent_id is not None and not isinstance(target_agent_id, str):
            raise ValueError("Stored action target_agent_id must be a UUID string.")
        if event_id is not None and not isinstance(event_id, str):
            raise ValueError("Stored action event_id must be a UUID string.")
        result.append(
            SectActionLifecycleRead(
                id=row.id,
                sect_id=row.sect_id,
                action=str(payload.get("action", "unknown")),
                status=row.status,
                timing_era=row.timing_era,
                submitted_at=(
                    datetime.fromisoformat(str(payload["occurred_at"]))
                    if "research_timing_effect" in payload
                    else row.created_at
                ),
                expected_return_at=row.expected_return_at,
                completed_at=row.completed_at,
                target_agent_id=UUID(target_agent_id) if target_agent_id is not None else None,
                acting_agent_id=payload.get("acting_agent_id"),
                research_focus=payload.get("research_focus"),
                research_timing_effect=payload.get("research_timing_effect"),
                event_id=UUID(event_id) if event_id is not None else None,
                consequence=payload.get("consequence"),
            )
        )
    return result


@router.get("/sect-actions/{action_id}", response_model=SectActionLifecycleRead)
async def get_sect_action_status(
    action_id: UUID,
    response: Response,
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
) -> SectActionLifecycleRead:
    response.headers["Cache-Control"] = "private, no-store"
    action = await session.get(SectActionIdempotencyORM, action_id)
    if (
        action is None
        or action.player_id != principal.player_id
    ):
        raise ApiError(
            code="ACTION_NOT_FOUND",
            message="Scheduled action was not found.",
            status=404,
        )
    await enforce_sect_ownership(
        service=auth_service,
        principal=principal,
        sect_id=action.sect_id,
    )
    payload = action.response_payload if isinstance(action.response_payload, dict) else {}
    target_agent_id = payload.get("target_agent_id")
    actor_id = payload.get("acting_agent_id")
    event_id = payload.get("event_id")
    for field_name, value in (
        ("target_agent_id", target_agent_id),
        ("acting_agent_id", actor_id),
        ("event_id", event_id),
    ):
        if value is not None and not isinstance(value, str):
            raise ValueError(f"Stored action {field_name} must be a UUID string.")
    submitted_at = (
        datetime.fromisoformat(str(payload["occurred_at"]))
        if "research_timing_effect" in payload
        else action.created_at
    )
    return SectActionLifecycleRead(
        id=action.id,
        sect_id=action.sect_id,
        action=str(payload.get("action", "unknown")),
        status=action.status,
        timing_era=action.timing_era,
        submitted_at=submitted_at,
        expected_return_at=action.expected_return_at,
        completed_at=action.completed_at,
        target_agent_id=UUID(target_agent_id) if target_agent_id is not None else None,
        acting_agent_id=UUID(actor_id) if actor_id is not None else None,
        research_focus=payload.get("research_focus"),
        research_timing_effect=payload.get("research_timing_effect"),
        event_id=UUID(event_id) if event_id is not None else None,
        consequence=payload.get("consequence"),
    )


@router.post("/sects/{sect_id}/actions/preview", response_model=SectActionPreviewRead)
async def preview_sect_action(
    sect_id: UUID,
    payload: SectActionPreviewRequest,
    service: SectActionSvc,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
) -> SectActionPreviewRead:
    await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=sect_id)
    result = await service.preview_action(
        player_id=principal.player_id,
        sect_id=sect_id,
        action=payload.action,
    )
    return SectActionPreviewRead(**result)


@router.get("/relationships", response_model=RelationshipBondRead)
async def get_relationship_bond(
    service: RelationshipSvc,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
    sect_id: UUID,
    source_agent_id: UUID,
    target_agent_id: UUID,
) -> RelationshipBondRead:
    await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=sect_id)
    await enforce_agent_ownership(
        service=auth_service, principal=principal, agent_id=source_agent_id
    )
    await enforce_agent_ownership(
        service=auth_service, principal=principal, agent_id=target_agent_id
    )

    bond = await service.get_bond(
        sect_id=sect_id,
        source_agent_id=source_agent_id,
        target_agent_id=target_agent_id,
    )
    return RelationshipBondRead.model_validate(bond)


@router.get("/relationships/history", response_model=list[RelationshipHistoryEntryRead])
async def list_relationship_history(
    service: RelationshipSvc,
    session: DB,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
    sect_id: UUID,
    source_agent_id: UUID | None = None,
    target_agent_id: UUID | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[RelationshipHistoryEntryRead]:
    await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=sect_id)
    if source_agent_id is not None:
        await enforce_agent_ownership(
            service=auth_service, principal=principal, agent_id=source_agent_id
        )
    if target_agent_id is not None:
        await enforce_agent_ownership(
            service=auth_service, principal=principal, agent_id=target_agent_id
        )

    history = await service.list_history(
        sect_id=sect_id,
        source_agent_id=source_agent_id,
        target_agent_id=target_agent_id,
        limit=limit,
        offset=offset,
    )
    _record_engagement_event(
        session=session,
        player_id=principal.player_id,
        sect_id=sect_id,
        event_type="relationship_history_loaded",
        metadata={
            "source_agent_id": str(source_agent_id) if source_agent_id is not None else None,
            "target_agent_id": str(target_agent_id) if target_agent_id is not None else None,
            "returned_count": len(history),
        },
    )
    return [RelationshipHistoryEntryRead.model_validate(row) for row in history]


@router.post(
    "/relationships/interactions",
    response_model=RelationshipInteractionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def apply_relationship_interaction(
    payload: RelationshipInteractionRequest,
    service: RelationshipSvc,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
) -> RelationshipInteractionResponse:
    await enforce_sect_ownership(
        service=auth_service,
        principal=principal,
        sect_id=payload.sect_id,
    )
    await enforce_agent_ownership(
        service=auth_service,
        principal=principal,
        agent_id=payload.source_agent_id,
    )
    await enforce_agent_ownership(
        service=auth_service,
        principal=principal,
        agent_id=payload.target_agent_id,
    )

    result = await service.apply_interaction(
        sect_id=payload.sect_id,
        source_agent_id=payload.source_agent_id,
        target_agent_id=payload.target_agent_id,
        interaction_kind=payload.interaction_kind,
        occurred_at=payload.occurred_at or datetime.now(tz=UTC),
    )
    return RelationshipInteractionResponse(
        event_id=result.event_id,
        opportunities=[
            RelationshipOpportunityRead(
                source_agent_id=item.source_agent_id,
                target_agent_id=item.target_agent_id,
                old_type=item.old_type,
                new_type=item.new_type,
                score_before=item.score_before,
                score_after=item.score_after,
                delta=item.delta,
                hook=item.hook,
            )
            for item in result.opportunities
        ],
    )
