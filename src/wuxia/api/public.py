"""Public backend endpoints with injected services and repository-backed use cases."""
from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Query, status

from wuxia.api.dependencies import (
    AgentQuery,
    AuthSvc,
    ChronicleQuery,
    CurrentPrincipal,
    EventQuery,
    PlayerQuery,
    QiAllocator,
    RelationshipSvc,
    SectActionSvc,
    StepsRecorder,
    enforce_agent_ownership,
    enforce_sect_ownership,
)
from wuxia.api.schemas import (
    AgentRead,
    ChronicleRead,
    EventRead,
    PlayerRead,
    QiAllocationRead,
    QiAllocationRequest,
    RelationshipBondRead,
    RelationshipHistoryEntryRead,
    RelationshipInteractionRequest,
    RelationshipInteractionResponse,
    RelationshipOpportunityRead,
    SectActionRead,
    SectActionRequest,
    StepSubmissionRequest,
    StepSubmissionResponse,
)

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
    return PlayerRead.model_validate(player)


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


@router.get("/chronicle", response_model=list[ChronicleRead])
async def list_chronicle(
    service: ChronicleQuery,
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
    return [ChronicleRead.model_validate(story) for story in stories]


@router.post(
    "/steps",
    response_model=StepSubmissionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record steps",
    description="Legacy Qi is still emitted for compatibility, but Momentum is the primary sect budget used for runtime action costs.",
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
    description="This endpoint remains for compatibility only. Momentum is the active player-facing sect budget used for action costs.",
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
    description="Momentum is the primary runtime sect budget. Qi values remain only as legacy compatibility state.",
)
async def execute_sect_action(
    payload: SectActionRequest,
    service: SectActionSvc,
    principal: CurrentPrincipal,
    auth_service: AuthSvc,
) -> SectActionRead:
    await enforce_sect_ownership(service=auth_service, principal=principal, sect_id=payload.sect_id)
    result = await service.execute_action(
        player_id=principal.player_id,
        sect_id=payload.sect_id,
        action=payload.action,
        sect_size=payload.sect_size,
        efficiency_bonus=payload.efficiency_bonus,
        occurred_at=payload.occurred_at or datetime.now(tz=UTC),
    )
    return SectActionRead(**result)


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
    await enforce_agent_ownership(service=auth_service, principal=principal, agent_id=source_agent_id)
    await enforce_agent_ownership(service=auth_service, principal=principal, agent_id=target_agent_id)

    bond = await service.get_bond(
        sect_id=sect_id,
        source_agent_id=source_agent_id,
        target_agent_id=target_agent_id,
    )
    return RelationshipBondRead.model_validate(bond)


@router.get("/relationships/history", response_model=list[RelationshipHistoryEntryRead])
async def list_relationship_history(
    service: RelationshipSvc,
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
        await enforce_agent_ownership(service=auth_service, principal=principal, agent_id=source_agent_id)
    if target_agent_id is not None:
        await enforce_agent_ownership(service=auth_service, principal=principal, agent_id=target_agent_id)

    history = await service.list_history(
        sect_id=sect_id,
        source_agent_id=source_agent_id,
        target_agent_id=target_agent_id,
        limit=limit,
        offset=offset,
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