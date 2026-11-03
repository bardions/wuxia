"""Admin endpoints for event replay and outbox operations."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime

from fastapi import APIRouter, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from wuxia.api.dependencies import DB, AdminGuard, CurrentPrincipal, EventAdminSvc, MetricsSvc
from wuxia.application.player_mutation_replay_service import PlayerMutationReplayService
from wuxia.core.api_errors import ApiError
from wuxia.domain.sect.models import SectSpecialization, SectSpecializationTier, SectTier
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.sects import SectORM


class ReplayResponse(BaseModel):
    replayed_events: int


class OutboxHealthResponse(BaseModel):
    pending: int
    processing: int
    failed: int
    dead_letter: int
    published: int


class RequeueResponse(BaseModel):
    outbox_id: uuid.UUID
    requeued: bool


class ReplayCleanupResponse(BaseModel):
    deleted_rows: int


class ReplayMetricsResponse(BaseModel):
    replay_hits: int
    key_conflicts: int
    first_commits: int


class DailyMetricsResponse(BaseModel):
    metric_date: date
    daily_active_sects: int
    chronicle_attempts: int
    chronicle_success_rate: float
    qi_generated: float
    qi_spent: float
    events_generated: int
    agent_actions: int
    simulation_failures: int
    story_chain_throughput: int
    story_chain_retries: int
    story_chain_dead_letters: int
    chronicle_open_rate: float
    decision_completed_players: int
    return_after_consequence_players: int
    notification_interaction_rate: float
    daily_return_rate: float
    d1_return_rate: float
    d7_return_rate: float
    sect_evolution_discoveries: int
    sect_evolution_drifts: int
    sect_evolution_composite_reveals: int
    ai_cost_per_chronicle_usd: float


class AuthAbuseCountersResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    metric_date: date
    login_failed: int
    login_locked: int
    refresh_reuse_detected: int
    register_rate_limited: int
    login_rate_limited: int
    refresh_rate_limited: int
    logout_rate_limited: int
    total_rate_limited: int
    total_abuse_events: int
    unique_ip_hashes: int


class SectEvolutionTrendPointResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    metric_date: date
    discoveries: int
    drifts: int
    composite_reveals: int


class SectEvolutionSectSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    sect_id: str
    sect_name: str
    discoveries: int
    drifts: int
    composite_reveals: int
    latest_event_at: datetime | None = None
    trend_direction: str


class SectEvolutionDashboardSummaryResponse(BaseModel):
    start_date: date
    end_date: date
    total_sects: int
    total_discoveries: int
    total_drifts: int
    total_composite_reveals: int
    auth_abuse_counters: AuthAbuseCountersResponse
    top_rising_sects: list[SectEvolutionSectSummaryResponse]
    drifting_sects: list[SectEvolutionSectSummaryResponse]


class AlertThresholdsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    outbox_lag_seconds: int
    outbox_failed_messages: int
    outbox_dead_letter_messages: int
    max_chronicle_failure_rate: float
    max_chronicle_latency_seconds: float
    min_chronicle_open_rate: float
    min_notification_interaction_rate: float
    min_daily_return_rate: float
    min_d1_return_rate: float = 0.15
    min_d7_return_rate: float = 0.08


class OperationalAlertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    code: str
    severity: str
    triggered: bool
    value: float
    threshold: float
    message: str


class OperationalDashboardResponse(BaseModel):
    metric_date: date
    queue_pending: int
    queue_processing: int
    queue_failed: int
    queue_dead_letter: int
    queue_published: int
    queue_oldest_pending_age_seconds: int
    chronicle_attempts: int
    chronicle_success_rate: float
    simulation_failures: int
    avg_chronicle_latency_seconds: float
    p95_chronicle_latency_seconds: float
    chronicle_open_rate: float
    notification_interaction_rate: float
    decision_completed_players: int = 0
    return_after_consequence_players: int = 0
    registration_players: int = 0
    onboarding_completed_players: int = 0
    daily_runs_enqueued_players: int = 0
    action_submitted_players: int = 0
    historical_sites_viewed_players: int = 0
    expeditions_submitted_players: int = 0
    expedition_results_viewed_players: int = 0
    storyteller_fallbacks: int = 0
    storyteller_failures: int = 0
    chronicle_open_players: int = 0
    worker_failure_ticks: int = 0
    worker_failures: int = 0
    registration_to_onboarding_rate: float = 0.0
    onboarding_to_daily_run_rate: float = 0.0
    action_to_chronicle_open_rate: float = 0.0
    site_to_expedition_rate: float = 0.0
    expedition_to_result_rate: float = 0.0
    avg_time_to_first_chronicle_seconds: float = 0.0
    daily_return_rate: float
    d1_return_rate: float = 0.0
    d7_return_rate: float = 0.0
    npc_events_generated: int = 0
    thresholds: AlertThresholdsResponse
    alerts: list[OperationalAlertResponse]


class RehearsalSeedSectsRequest(BaseModel):
    player_ids: list[uuid.UUID] = Field(min_length=1, max_length=200)
    sect_name_prefix: str = Field(default="Rehearsal Sect", min_length=3, max_length=100)


class RehearsalSeedSectsItem(BaseModel):
    player_id: uuid.UUID
    sect_id: uuid.UUID
    created: bool


class RehearsalSeedSectsResponse(BaseModel):
    seeded: list[RehearsalSeedSectsItem]
    created_count: int
    existing_count: int
    missing_players: list[uuid.UUID]


router = APIRouter(prefix="/admin/events", tags=["admin-events"])


@router.post("/player-mutation-replay/cleanup", response_model=ReplayCleanupResponse)
async def cleanup_player_mutation_replay(
    _: CurrentPrincipal,
    __: AdminGuard,
    session: DB,
    retention_days: int = Query(default=7, ge=1, le=30),
    batch_size: int = Query(default=500, ge=1, le=5000),
) -> ReplayCleanupResponse:
    deleted_rows = await PlayerMutationReplayService(session).cleanup_expired(
        retention_days=retention_days,
        batch_size=batch_size,
    )
    return ReplayCleanupResponse(deleted_rows=deleted_rows)


@router.get("/metrics/player-mutation-replay", response_model=ReplayMetricsResponse)
async def player_mutation_replay_metrics(
    _: CurrentPrincipal,
    __: AdminGuard,
    session: DB,
    metric_date: date,
) -> ReplayMetricsResponse:
    metrics = await PlayerMutationReplayService(session).metrics(
        metric_date=datetime.combine(metric_date, datetime.min.time(), tzinfo=UTC),
    )
    return ReplayMetricsResponse(**metrics)


@router.post("/replay", response_model=ReplayResponse, status_code=status.HTTP_202_ACCEPTED)
async def replay_from_global(
    _: CurrentPrincipal,
    __: AdminGuard,
    service: EventAdminSvc,
    after_position: int = Query(default=0, ge=0),
) -> ReplayResponse:
    replayed = await service.replay_from_global_position(after_position=after_position)
    return ReplayResponse(replayed_events=replayed)


@router.get("/outbox/health", response_model=OutboxHealthResponse)
async def outbox_health(
    _: CurrentPrincipal,
    __: AdminGuard,
    service: EventAdminSvc,
) -> OutboxHealthResponse:
    snapshot = await service.outbox_health()
    return OutboxHealthResponse(**snapshot)


@router.post("/outbox/dead-letter/{outbox_id}/requeue", response_model=RequeueResponse)
async def requeue_dead_letter(
    outbox_id: uuid.UUID,
    _: CurrentPrincipal,
    __: AdminGuard,
    service: EventAdminSvc,
) -> RequeueResponse:
    requeued = await service.requeue_dead_letter(outbox_id=outbox_id)
    if not requeued:
        raise ApiError(
            code="OUTBOX_NOT_DEAD_LETTER",
            message="Outbox message is not in dead-letter status.",
            status=404,
            details={"outbox_id": str(outbox_id)},
        )
    return RequeueResponse(outbox_id=outbox_id, requeued=True)


@router.post("/rehearsal/seed-sects", response_model=RehearsalSeedSectsResponse)
async def seed_rehearsal_sects(
    payload: RehearsalSeedSectsRequest,
    _: CurrentPrincipal,
    __: AdminGuard,
    session: DB,
) -> RehearsalSeedSectsResponse:
    now = datetime.now()
    seeded: list[RehearsalSeedSectsItem] = []
    missing_players: list[uuid.UUID] = []
    created_count = 0
    existing_count = 0

    for player_id in payload.player_ids:
        player = await session.get(PlayerORM, player_id)
        if player is None:
            missing_players.append(player_id)
            continue

        existing = await session.scalar(
            select(SectORM)
            .where(SectORM.player_id == player_id)
            .order_by(SectORM.created_at.asc(), SectORM.id.asc())
            .limit(1)
        )
        if existing is not None:
            existing_count += 1
            seeded.append(
                RehearsalSeedSectsItem(
                    player_id=player_id,
                    sect_id=existing.id,
                    created=False,
                )
            )
            continue

        sect = SectORM(
            player_id=player_id,
            name=f"{payload.sect_name_prefix} {str(player_id)[:8]}",
            tier=SectTier.MORTAL,
            qi_current=1000.0,
            qi_lifetime_total=1000.0,
            qi_last_updated=now,
            created_at=now,
            momentum_current=100.0,
            momentum_cap=100.0,
            momentum_last_updated=now,
            specialization=SectSpecialization.BALANCED,
            specialization_tier=SectSpecializationTier.FOUNDER,
            evolution_mastery_states={},
            evolution_identity_summary={},
        )
        session.add(sect)
        await session.flush()
        created_count += 1
        seeded.append(
            RehearsalSeedSectsItem(
                player_id=player_id,
                sect_id=sect.id,
                created=True,
            )
        )

    return RehearsalSeedSectsResponse(
        seeded=seeded,
        created_count=created_count,
        existing_count=existing_count,
        missing_players=missing_players,
    )


@router.get("/metrics/daily", response_model=DailyMetricsResponse)
async def daily_metrics(
    _: CurrentPrincipal,
    __: AdminGuard,
    service: MetricsSvc,
    metric_date: date,
) -> DailyMetricsResponse:
    metrics = await service.daily_metrics(metric_date=metric_date)
    return DailyMetricsResponse(**metrics.__dict__)


@router.get("/metrics/sect-evolution-trend", response_model=list[SectEvolutionTrendPointResponse])
async def sect_evolution_trend(
    _: CurrentPrincipal,
    __: AdminGuard,
    service: MetricsSvc,
    start_date: date,
    end_date: date,
) -> list[SectEvolutionTrendPointResponse]:
    if end_date < start_date:
        raise ApiError(
            code="INVALID_DATE_RANGE",
            message="end_date must be greater than or equal to start_date.",
            status=400,
            details={"start_date": start_date.isoformat(), "end_date": end_date.isoformat()},
        )
    points = await service.sect_evolution_trend(start_date=start_date, end_date=end_date)
    return [SectEvolutionTrendPointResponse.model_validate(point) for point in points]


@router.get(
    "/metrics/sect-evolution-by-sect", response_model=list[SectEvolutionSectSummaryResponse]
)
async def sect_evolution_by_sect(
    _: CurrentPrincipal,
    __: AdminGuard,
    service: MetricsSvc,
    start_date: date,
    end_date: date,
    limit: int = Query(default=20, ge=1, le=100),
) -> list[SectEvolutionSectSummaryResponse]:
    if end_date < start_date:
        raise ApiError(
            code="INVALID_DATE_RANGE",
            message="end_date must be greater than or equal to start_date.",
            status=400,
            details={"start_date": start_date.isoformat(), "end_date": end_date.isoformat()},
        )
    rows = await service.sect_evolution_by_sect(
        start_date=start_date, end_date=end_date, limit=limit
    )
    return [SectEvolutionSectSummaryResponse.model_validate(row) for row in rows]


@router.get(
    "/metrics/sect-evolution-dashboard", response_model=SectEvolutionDashboardSummaryResponse
)
async def sect_evolution_dashboard(
    _: CurrentPrincipal,
    __: AdminGuard,
    service: MetricsSvc,
    start_date: date,
    end_date: date,
    limit: int = Query(default=5, ge=1, le=25),
) -> SectEvolutionDashboardSummaryResponse:
    if end_date < start_date:
        raise ApiError(
            code="INVALID_DATE_RANGE",
            message="end_date must be greater than or equal to start_date.",
            status=400,
            details={"start_date": start_date.isoformat(), "end_date": end_date.isoformat()},
        )
    summary = await service.sect_evolution_dashboard_summary(
        start_date=start_date,
        end_date=end_date,
        limit=limit,
    )
    return SectEvolutionDashboardSummaryResponse(
        start_date=summary.start_date,
        end_date=summary.end_date,
        total_sects=summary.total_sects,
        total_discoveries=summary.total_discoveries,
        total_drifts=summary.total_drifts,
        total_composite_reveals=summary.total_composite_reveals,
        auth_abuse_counters=AuthAbuseCountersResponse.model_validate(summary.auth_abuse_counters),
        top_rising_sects=[
            SectEvolutionSectSummaryResponse.model_validate(item)
            for item in summary.top_rising_sects
        ],
        drifting_sects=[
            SectEvolutionSectSummaryResponse.model_validate(item) for item in summary.drifting_sects
        ],
    )


@router.get("/metrics/operational-dashboard", response_model=OperationalDashboardResponse)
async def operational_dashboard(
    _: CurrentPrincipal,
    __: AdminGuard,
    service: MetricsSvc,
    metric_date: date,
    outbox_lag_seconds: int | None = Query(default=None, ge=0),
    outbox_failed_messages: int | None = Query(default=None, ge=0),
    outbox_dead_letter_messages: int | None = Query(default=None, ge=0),
    max_chronicle_failure_rate: float = Query(default=0.1, ge=0.0, le=1.0),
    max_chronicle_latency_seconds: float = Query(default=900.0, ge=0.0),
    min_chronicle_open_rate: float = Query(default=0.2, ge=0.0, le=1.0),
    min_notification_interaction_rate: float = Query(default=0.2, ge=0.0, le=1.0),
    min_daily_return_rate: float = Query(default=0.2, ge=0.0, le=1.0),
    min_d1_return_rate: float = Query(default=0.15, ge=0.0, le=1.0),
    min_d7_return_rate: float = Query(default=0.08, ge=0.0, le=1.0),
) -> OperationalDashboardResponse:
    dashboard = await service.operational_dashboard(
        metric_date=metric_date,
        outbox_lag_seconds=outbox_lag_seconds,
        outbox_failed_messages=outbox_failed_messages,
        outbox_dead_letter_messages=outbox_dead_letter_messages,
        max_chronicle_failure_rate=max_chronicle_failure_rate,
        max_chronicle_latency_seconds=max_chronicle_latency_seconds,
        min_chronicle_open_rate=min_chronicle_open_rate,
        min_notification_interaction_rate=min_notification_interaction_rate,
        min_daily_return_rate=min_daily_return_rate,
        min_d1_return_rate=min_d1_return_rate,
        min_d7_return_rate=min_d7_return_rate,
    )
    return OperationalDashboardResponse(
        metric_date=dashboard.metric_date,
        queue_pending=dashboard.queue_pending,
        queue_processing=dashboard.queue_processing,
        queue_failed=dashboard.queue_failed,
        queue_dead_letter=dashboard.queue_dead_letter,
        queue_published=dashboard.queue_published,
        queue_oldest_pending_age_seconds=dashboard.queue_oldest_pending_age_seconds,
        chronicle_attempts=dashboard.chronicle_attempts,
        chronicle_success_rate=dashboard.chronicle_success_rate,
        simulation_failures=dashboard.simulation_failures,
        avg_chronicle_latency_seconds=dashboard.avg_chronicle_latency_seconds,
        p95_chronicle_latency_seconds=dashboard.p95_chronicle_latency_seconds,
        chronicle_open_rate=dashboard.chronicle_open_rate,
        notification_interaction_rate=dashboard.notification_interaction_rate,
        decision_completed_players=getattr(dashboard, "decision_completed_players", 0),
        return_after_consequence_players=getattr(dashboard, "return_after_consequence_players", 0),
        registration_players=getattr(dashboard, "registration_players", 0),
        onboarding_completed_players=getattr(dashboard, "onboarding_completed_players", 0),
        daily_runs_enqueued_players=getattr(dashboard, "daily_runs_enqueued_players", 0),
        action_submitted_players=getattr(dashboard, "action_submitted_players", 0),
        historical_sites_viewed_players=getattr(dashboard, "historical_sites_viewed_players", 0),
        expeditions_submitted_players=getattr(dashboard, "expeditions_submitted_players", 0),
        expedition_results_viewed_players=getattr(
            dashboard, "expedition_results_viewed_players", 0
        ),
        storyteller_fallbacks=getattr(dashboard, "storyteller_fallbacks", 0),
        storyteller_failures=getattr(dashboard, "storyteller_failures", 0),
        chronicle_open_players=getattr(dashboard, "chronicle_open_players", 0),
        worker_failure_ticks=getattr(dashboard, "worker_failure_ticks", 0),
        worker_failures=getattr(dashboard, "worker_failures", 0),
        registration_to_onboarding_rate=getattr(dashboard, "registration_to_onboarding_rate", 0.0),
        onboarding_to_daily_run_rate=getattr(dashboard, "onboarding_to_daily_run_rate", 0.0),
        action_to_chronicle_open_rate=getattr(dashboard, "action_to_chronicle_open_rate", 0.0),
        site_to_expedition_rate=getattr(dashboard, "site_to_expedition_rate", 0.0),
        expedition_to_result_rate=getattr(dashboard, "expedition_to_result_rate", 0.0),
        avg_time_to_first_chronicle_seconds=getattr(
            dashboard, "avg_time_to_first_chronicle_seconds", 0.0
        ),
        daily_return_rate=dashboard.daily_return_rate,
        d1_return_rate=dashboard.d1_return_rate,
        d7_return_rate=dashboard.d7_return_rate,
        npc_events_generated=dashboard.npc_events_generated,
        thresholds=AlertThresholdsResponse.model_validate(dashboard.thresholds),
        alerts=[OperationalAlertResponse.model_validate(alert) for alert in dashboard.alerts],
    )
