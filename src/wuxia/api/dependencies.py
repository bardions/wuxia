"""Shared FastAPI dependencies."""

import secrets
import uuid
from typing import Annotated

from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.application.auth_service import AuthService, Principal
from wuxia.application.backend_services import (
    AgentQueryService,
    ChronicleQueryService,
    EventQueryService,
    PlayerQueryService,
    QiAllocationService,
    SectActionService,
    StepsService,
)
from wuxia.application.event_admin_service import EventAdminService
from wuxia.application.memory_service import MemoryMaterializationService
from wuxia.application.metrics_service import MetricsService
from wuxia.application.relationship_service import RelationshipService
from wuxia.application.simulation_service import (
    DailySimulationScheduler,
    DailySimulationWorker,
    build_simulation_scheduler,
)
from wuxia.core.api_errors import ApiError
from wuxia.core.config import settings
from wuxia.domain.event_sourcing.engine import EventSourcingEngine
from wuxia.domain.event_sourcing.publisher import InProcessEventBus
from wuxia.infrastructure.database.repositories import (
    SQLAlchemyActivityRepository,
    SQLAlchemyAgentRepository,
    SQLAlchemyChronicleRepository,
    SQLAlchemyEventRepository,
    SQLAlchemyPlayerRepository,
    SQLAlchemyQiAllocationRepository,
    SQLAlchemySectActionIdempotencyRepository,
    SQLAlchemySectRepository,
)
from wuxia.infrastructure.database.session import AsyncSessionLocal, get_session
from wuxia.infrastructure.event_sourcing.outbox import EventOutbox
from wuxia.infrastructure.event_sourcing.postgres_event_store import PostgresEventStore

DB = Annotated[AsyncSession, Depends(get_session)]
bearer_scheme = HTTPBearer(auto_error=False)


def get_player_query_service(session: DB) -> PlayerQueryService:
    return PlayerQueryService(SQLAlchemyPlayerRepository(session))


def get_agent_query_service(session: DB) -> AgentQueryService:
    return AgentQueryService(SQLAlchemyAgentRepository(session))


def get_event_query_service(session: DB) -> EventQueryService:
    return EventQueryService(SQLAlchemyEventRepository(session))


def get_chronicle_query_service(session: DB) -> ChronicleQueryService:
    return ChronicleQueryService(SQLAlchemyChronicleRepository(session))


def get_steps_service(session: DB) -> StepsService:
    return StepsService(
        player_repository=SQLAlchemyPlayerRepository(session),
        activity_repository=SQLAlchemyActivityRepository(session),
        sect_repository=SQLAlchemySectRepository(session),
        qi_per_thousand_steps=float(settings.base_qi_per_activity),
    )


def get_qi_allocation_service(session: DB) -> QiAllocationService:
    return QiAllocationService(
        sect_repository=SQLAlchemySectRepository(session),
        allocation_repository=SQLAlchemyQiAllocationRepository(session),
    )


def get_sect_action_service(session: DB) -> SectActionService:
    return SectActionService(
        sect_repository=SQLAlchemySectRepository(session),
        agent_repository=SQLAlchemyAgentRepository(session),
        event_repository=SQLAlchemyEventRepository(session),
        relationship_service=RelationshipService(session),
        idempotency_repository=SQLAlchemySectActionIdempotencyRepository(session),
        memory_service=MemoryMaterializationService(session),
    )


def get_sect_action_idempotency_repository(
    session: DB,
) -> SQLAlchemySectActionIdempotencyRepository:
    return SQLAlchemySectActionIdempotencyRepository(session)


def get_relationship_service(session: DB) -> RelationshipService:
    return RelationshipService(session)


def get_auth_service(session: DB) -> AuthService:
    return AuthService(session)


async def get_current_principal(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> Principal:
    if credentials is None:
        raise ApiError(code="AUTH_MISSING_TOKEN", message="Missing bearer token.", status=401)
    return await service.authenticate_access_token(bearer_token=credentials.credentials)


def get_simulation_scheduler(session: DB) -> DailySimulationScheduler:
    return build_simulation_scheduler(session)


def get_simulation_worker(session: DB) -> DailySimulationWorker:
    return DailySimulationWorker(session)


def _session_factory() -> AsyncSession:
    return AsyncSessionLocal()


def get_event_outbox() -> EventOutbox:
    return EventOutbox(_session_factory)


def get_event_store(
    outbox: Annotated[EventOutbox, Depends(get_event_outbox)],
) -> PostgresEventStore:
    return PostgresEventStore(_session_factory, outbox=outbox)


def get_event_replay_engine(
    store: Annotated[PostgresEventStore, Depends(get_event_store)],
) -> EventSourcingEngine:
    # Replay to an empty in-process bus for operational count checks.
    return EventSourcingEngine(event_store=store, publisher=InProcessEventBus())


def get_event_admin_service(
    engine: Annotated[EventSourcingEngine, Depends(get_event_replay_engine)],
    outbox: Annotated[EventOutbox, Depends(get_event_outbox)],
) -> EventAdminService:
    return EventAdminService(engine=engine, outbox=outbox)


def get_metrics_service(session: DB) -> MetricsService:
    return MetricsService(session)


def require_admin(x_admin_key: Annotated[str | None, Header()] = None) -> None:
    if not settings.admin_api_key:
        raise ApiError(
            code="ADMIN_NOT_CONFIGURED",
            message="Admin API key is not configured.",
            status=503,
        )
    if x_admin_key is None or not secrets.compare_digest(x_admin_key, settings.admin_api_key):
        raise ApiError(
            code="AUTH_FORBIDDEN",
            message="Admin privileges required.",
            status=403,
        )


async def enforce_sect_ownership(
    *,
    service: AuthService,
    principal: Principal,
    sect_id: uuid.UUID,
) -> None:
    await service.ensure_sect_owner(player_id=principal.player_id, sect_id=sect_id)


async def enforce_agent_ownership(
    *,
    service: AuthService,
    principal: Principal,
    agent_id: uuid.UUID,
) -> None:
    await service.ensure_agent_owner(player_id=principal.player_id, agent_id=agent_id)


PlayerQuery = Annotated[PlayerQueryService, Depends(get_player_query_service)]
AgentQuery = Annotated[AgentQueryService, Depends(get_agent_query_service)]
EventQuery = Annotated[EventQueryService, Depends(get_event_query_service)]
ChronicleQuery = Annotated[ChronicleQueryService, Depends(get_chronicle_query_service)]
StepsRecorder = Annotated[StepsService, Depends(get_steps_service)]
QiAllocator = Annotated[QiAllocationService, Depends(get_qi_allocation_service)]
SectActionSvc = Annotated[SectActionService, Depends(get_sect_action_service)]
SectActionLifecycleRepo = Annotated[
    SQLAlchemySectActionIdempotencyRepository, Depends(get_sect_action_idempotency_repository)
]
RelationshipSvc = Annotated[RelationshipService, Depends(get_relationship_service)]
AuthSvc = Annotated[AuthService, Depends(get_auth_service)]
CurrentPrincipal = Annotated[Principal, Depends(get_current_principal)]
SimulationSchedulerSvc = Annotated[DailySimulationScheduler, Depends(get_simulation_scheduler)]
SimulationWorkerSvc = Annotated[DailySimulationWorker, Depends(get_simulation_worker)]
EventAdminSvc = Annotated[EventAdminService, Depends(get_event_admin_service)]
AdminGuard = Annotated[None, Depends(require_admin)]
MetricsSvc = Annotated[MetricsService, Depends(get_metrics_service)]
