"""Daily operational and product metrics service."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import TypedDict

from sqlalchemy import String, cast, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.core.config import settings
from wuxia.infrastructure.database.orm.activities import ActivityORM
from wuxia.infrastructure.database.orm.auth import AuthAuditEventORM
from wuxia.infrastructure.database.orm.chronicles import DailyChronicleORM
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.player_engagement_events import PlayerEngagementEventORM
from wuxia.infrastructure.database.orm.player_notifications import PlayerNotificationORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.qi_allocations import QiAllocationORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.story_event_chains import StoryEventChainORM
from wuxia.infrastructure.database.orm.worker_metrics import WorkerFailureTickORM
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM, WorldEventORM


@dataclass(frozen=True)
class DailyMetrics:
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
    chronicle_open_players: int
    decision_completed_players: int
    return_after_consequence_players: int
    registration_players: int
    onboarding_completed_players: int
    daily_runs_enqueued_players: int
    action_submitted_players: int
    historical_sites_viewed_players: int
    expeditions_submitted_players: int
    expedition_results_viewed_players: int
    storyteller_fallbacks: int
    storyteller_failures: int
    worker_failure_ticks: int
    worker_failures: int
    registration_to_onboarding_rate: float
    onboarding_to_daily_run_rate: float
    action_to_chronicle_open_rate: float
    site_to_expedition_rate: float
    expedition_to_result_rate: float
    avg_time_to_first_chronicle_seconds: float
    notification_interaction_rate: float
    daily_return_rate: float
    d1_return_rate: float
    d7_return_rate: float
    sect_evolution_discoveries: int
    sect_evolution_drifts: int
    sect_evolution_composite_reveals: int
    ai_cost_per_chronicle_usd: float
    npc_events_generated: int = 0


@dataclass(frozen=True)
class SectEvolutionTrendPoint:
    metric_date: date
    discoveries: int
    drifts: int
    composite_reveals: int


@dataclass(frozen=True)
class SectEvolutionSectSummary:
    sect_id: str
    sect_name: str
    discoveries: int
    drifts: int
    composite_reveals: int
    latest_event_at: datetime | None
    trend_direction: str


class _SectEvolutionBucket(TypedDict):
    sect_id: str
    sect_name: str
    discoveries: int
    drifts: int
    composite_reveals: int
    latest_event_at: datetime | None


@dataclass(frozen=True)
class SectEvolutionDashboardSummary:
    start_date: date
    end_date: date
    total_sects: int
    total_discoveries: int
    total_drifts: int
    total_composite_reveals: int
    auth_abuse_counters: AuthAbuseCounters
    top_rising_sects: tuple[SectEvolutionSectSummary, ...]
    drifting_sects: tuple[SectEvolutionSectSummary, ...]


@dataclass(frozen=True)
class AuthAbuseCounters:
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


@dataclass(frozen=True)
class AlertThresholds:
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


@dataclass(frozen=True)
class OperationalAlert:
    code: str
    severity: str
    triggered: bool
    value: float
    threshold: float
    message: str


@dataclass(frozen=True)
class OperationalDashboard:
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
    chronicle_open_players: int
    notification_interaction_rate: float
    decision_completed_players: int
    return_after_consequence_players: int
    registration_players: int
    onboarding_completed_players: int
    daily_runs_enqueued_players: int
    action_submitted_players: int
    historical_sites_viewed_players: int
    expeditions_submitted_players: int
    expedition_results_viewed_players: int
    storyteller_fallbacks: int
    storyteller_failures: int
    worker_failure_ticks: int
    worker_failures: int
    registration_to_onboarding_rate: float
    onboarding_to_daily_run_rate: float
    action_to_chronicle_open_rate: float
    site_to_expedition_rate: float
    expedition_to_result_rate: float
    avg_time_to_first_chronicle_seconds: float
    daily_return_rate: float
    d1_return_rate: float
    d7_return_rate: float
    thresholds: AlertThresholds
    alerts: tuple[OperationalAlert, ...]
    npc_events_generated: int = 0


class MetricsService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def sect_evolution_trend(
        self,
        *,
        start_date: date,
        end_date: date,
    ) -> list[SectEvolutionTrendPoint]:
        if end_date < start_date:
            raise ValueError("end_date must be greater than or equal to start_date")

        points: list[SectEvolutionTrendPoint] = []
        current_date = start_date
        while current_date <= end_date:
            daily = await self.daily_metrics(metric_date=current_date)
            points.append(
                SectEvolutionTrendPoint(
                    metric_date=current_date,
                    discoveries=daily.sect_evolution_discoveries,
                    drifts=daily.sect_evolution_drifts,
                    composite_reveals=daily.sect_evolution_composite_reveals,
                )
            )
            current_date += timedelta(days=1)
        return points

    async def sect_evolution_by_sect(
        self,
        *,
        start_date: date,
        end_date: date,
        limit: int = 20,
    ) -> list[SectEvolutionSectSummary]:
        if end_date < start_date:
            raise ValueError("end_date must be greater than or equal to start_date")
        start_dt, _ = _day_bounds_utc(start_date)
        _, end_dt = _day_bounds_utc(end_date)
        start_naive = start_dt.replace(tzinfo=None)
        end_naive = end_dt.replace(tzinfo=None)
        if limit <= 0:
            return []

        rows = (
            await self._session.execute(
                select(
                    EventORM.sect_id,
                    SectORM.name,
                    EventORM.occurred_at,
                    EventORM.context,
                )
                .join(SectORM, SectORM.id == EventORM.sect_id)
                .where(
                    EventORM.occurred_at >= start_naive,
                    EventORM.occurred_at < end_naive,
                    cast(EventORM.event_type, String) == "discovery",
                    EventORM.context["system"].as_string() == "sect_evolution",
                )
                .order_by(EventORM.occurred_at.desc(), EventORM.id.desc())
            )
        ).all()

        by_sect: dict[str, _SectEvolutionBucket] = {}
        for sect_id, sect_name, occurred_at, context in rows:
            key = str(sect_id)
            bucket = by_sect.setdefault(
                key,
                {
                    "sect_id": key,
                    "sect_name": str(sect_name),
                    "discoveries": 0,
                    "drifts": 0,
                    "composite_reveals": 0,
                    "latest_event_at": occurred_at,
                },
            )
            latest_event_at = bucket["latest_event_at"]
            if latest_event_at is None or (
                occurred_at is not None and occurred_at > latest_event_at
            ):
                bucket["latest_event_at"] = occurred_at
            is_drift = isinstance(context, dict) and bool(context.get("is_drift", False))
            discovery_type = context.get("discovery_type") if isinstance(context, dict) else None
            if is_drift:
                bucket["drifts"] = int(bucket["drifts"]) + 1
            else:
                bucket["discoveries"] = int(bucket["discoveries"]) + 1
            if discovery_type == "composite":
                bucket["composite_reveals"] = int(bucket["composite_reveals"]) + 1

        summaries = [
            SectEvolutionSectSummary(
                sect_id=bucket["sect_id"],
                sect_name=bucket["sect_name"],
                discoveries=int(bucket["discoveries"]),
                drifts=int(bucket["drifts"]),
                composite_reveals=int(bucket["composite_reveals"]),
                latest_event_at=bucket["latest_event_at"],
                trend_direction=_trend_direction(
                    discoveries=int(bucket["discoveries"]),
                    drifts=int(bucket["drifts"]),
                ),
            )
            for bucket in by_sect.values()
        ]
        summaries.sort(
            key=lambda item: (
                -(item.discoveries - item.drifts),
                -item.composite_reveals,
                -(item.discoveries + item.drifts),
                item.sect_name,
            )
        )
        return summaries[:limit]

    async def sect_evolution_dashboard_summary(
        self,
        *,
        start_date: date,
        end_date: date,
        limit: int = 5,
    ) -> SectEvolutionDashboardSummary:
        if end_date < start_date:
            raise ValueError("end_date must be greater than or equal to start_date")
        auth_counters = await self.auth_abuse_counters(metric_date=end_date)
        summaries = await self.sect_evolution_by_sect(
            start_date=start_date,
            end_date=end_date,
            limit=max(limit * 4, limit),
        )
        total_discoveries = sum(item.discoveries for item in summaries)
        total_drifts = sum(item.drifts for item in summaries)
        total_composite_reveals = sum(item.composite_reveals for item in summaries)
        rising = [item for item in summaries if item.discoveries > item.drifts]
        drifting = [item for item in summaries if item.drifts > 0]
        drifting.sort(
            key=lambda item: (
                -item.drifts,
                item.discoveries,
                -item.composite_reveals,
                item.sect_name,
            )
        )
        return SectEvolutionDashboardSummary(
            start_date=start_date,
            end_date=end_date,
            total_sects=len(summaries),
            total_discoveries=total_discoveries,
            total_drifts=total_drifts,
            total_composite_reveals=total_composite_reveals,
            auth_abuse_counters=auth_counters,
            top_rising_sects=tuple(rising[:limit]),
            drifting_sects=tuple(drifting[:limit]),
        )

    async def daily_metrics(self, *, metric_date: date) -> DailyMetrics:
        start_dt, end_dt = _day_bounds_utc(metric_date)
        start_naive = start_dt.replace(tzinfo=None)
        end_naive = end_dt.replace(tzinfo=None)

        activity_sects = select(ActivityORM.sect_id).where(
            ActivityORM.recorded_at >= start_naive,
            ActivityORM.recorded_at < end_naive,
        )
        event_sects = select(EventORM.sect_id).where(
            EventORM.occurred_at >= start_naive,
            EventORM.occurred_at < end_naive,
        )
        run_sects = select(DailySimulationRunORM.sect_id).where(
            DailySimulationRunORM.simulation_date == metric_date
        )
        allocation_sects = select(QiAllocationORM.sect_id).where(
            QiAllocationORM.allocated_at >= start_naive,
            QiAllocationORM.allocated_at < end_naive,
        )
        union_sects = activity_sects.union(event_sects, run_sects, allocation_sects).subquery()
        daily_active_sects = await self._session.scalar(
            select(func.count()).select_from(union_sects)
        )

        runs_attempted = await self._session.scalar(
            select(func.count())
            .select_from(DailySimulationRunORM)
            .where(
                DailySimulationRunORM.simulation_date == metric_date,
                DailySimulationRunORM.status.in_(
                    ["chronicle_pending", "completed", "failed", "dead_letter"]
                ),
            )
        )
        runs_success = await self._session.scalar(
            select(func.count())
            .select_from(DailyChronicleORM)
            .where(DailyChronicleORM.simulation_date == metric_date)
        )
        attempted = int(runs_attempted or 0)
        success = int(runs_success or 0)
        chronicle_success_rate = round((success / attempted) if attempted else 0.0, 4)

        qi_generated = await self._session.scalar(
            select(func.coalesce(func.sum(ActivityORM.raw_qi), 0.0)).where(
                ActivityORM.recorded_at >= start_naive,
                ActivityORM.recorded_at < end_naive,
            )
        )

        qi_spent = await self._session.scalar(
            select(
                func.coalesce(
                    func.sum(
                        QiAllocationORM.reserve_qi
                        + QiAllocationORM.operations_qi
                        + QiAllocationORM.development_qi
                        + QiAllocationORM.agent_pool_qi
                        + QiAllocationORM.emergency_qi
                    ),
                    0.0,
                )
            ).where(
                QiAllocationORM.allocated_at >= start_naive,
                QiAllocationORM.allocated_at < end_naive,
            )
        )

        events_generated = await self._session.scalar(
            select(func.count())
            .select_from(EventORM)
            .where(
                EventORM.occurred_at >= start_naive,
                EventORM.occurred_at < end_naive,
            )
        )

        agent_actions = await self._session.scalar(
            select(func.count())
            .select_from(WorldEventORM)
            .where(
                WorldEventORM.occurred_at >= start_dt,
                WorldEventORM.occurred_at < end_dt,
                WorldEventORM.actor_id.is_not(None),
            )
        )

        simulation_failures = await self._session.scalar(
            select(func.count())
            .select_from(DailySimulationRunORM)
            .where(
                DailySimulationRunORM.simulation_date == metric_date,
                DailySimulationRunORM.status.in_(["failed", "dead_letter"]),
            )
        )
        worker_failure_ticks = await self._session.scalar(
            select(func.count())
            .select_from(WorkerFailureTickORM)
            .where(
                WorkerFailureTickORM.occurred_at >= start_dt,
                WorkerFailureTickORM.occurred_at < end_dt,
            )
        )
        worker_failures = await self._session.scalar(
            select(func.coalesce(func.sum(WorkerFailureTickORM.failure_count), 0)).where(
                WorkerFailureTickORM.occurred_at >= start_dt,
                WorkerFailureTickORM.occurred_at < end_dt,
            )
        )

        story_chain_throughput = await self._session.scalar(
            select(func.count())
            .select_from(StoryEventChainORM)
            .where(
                StoryEventChainORM.created_at >= start_naive,
                StoryEventChainORM.created_at < end_naive,
                StoryEventChainORM.status == "published",
            )
        )
        story_chain_retries = await self._session.scalar(
            select(func.coalesce(func.sum(StoryEventChainORM.retry_count), 0))
            .select_from(StoryEventChainORM)
            .where(
                StoryEventChainORM.created_at >= start_naive,
                StoryEventChainORM.created_at < end_naive,
            )
        )
        story_chain_dead_letters = await self._session.scalar(
            select(func.count())
            .select_from(StoryEventChainORM)
            .where(
                StoryEventChainORM.created_at >= start_naive,
                StoryEventChainORM.created_at < end_naive,
                StoryEventChainORM.status == "dead_letter",
            )
        )

        active_players_today = await self._session.scalar(
            select(func.count(func.distinct(PlayerORM.id)))
            .select_from(PlayerORM)
            .where(
                PlayerORM.last_active_at >= start_dt,
                PlayerORM.last_active_at < end_dt,
            )
        )
        chronicle_open_players = await self._session.scalar(
            select(func.count(func.distinct(PlayerEngagementEventORM.player_id)))
            .select_from(PlayerEngagementEventORM)
            .where(
                PlayerEngagementEventORM.created_at >= start_dt,
                PlayerEngagementEventORM.created_at < end_dt,
                PlayerEngagementEventORM.event_type == "chronicle_open",
            )
        )
        active_player_count = float(active_players_today or 0)
        chronicle_open_rate = (
            round(float(chronicle_open_players or 0) / active_player_count, 4)
            if active_player_count
            else 0.0
        )
        decision_completed_players = await self._session.scalar(
            select(func.count(func.distinct(PlayerEngagementEventORM.player_id)))
            .select_from(PlayerEngagementEventORM)
            .where(
                PlayerEngagementEventORM.created_at >= start_dt,
                PlayerEngagementEventORM.created_at < end_dt,
                PlayerEngagementEventORM.event_type == "decision_completed",
            )
        )
        return_after_consequence_players = await self._session.scalar(
            select(func.count(func.distinct(PlayerEngagementEventORM.player_id)))
            .select_from(PlayerEngagementEventORM)
            .where(
                PlayerEngagementEventORM.created_at >= start_dt,
                PlayerEngagementEventORM.created_at < end_dt,
                PlayerEngagementEventORM.event_type == "return_after_consequence",
            )
        )

        funnel_types = (
            "registration_completed",
            "onboarding_completed",
            "daily_run_enqueued",
            "action_submitted",
            "chronicle_open",
            "historical_sites_viewed",
            "historical_expedition_submitted",
            "historical_expedition_result_viewed",
        )
        funnel_rows = (
            await self._session.execute(
                select(
                    PlayerEngagementEventORM.event_type,
                    func.count(func.distinct(PlayerEngagementEventORM.player_id)),
                )
                .where(
                    PlayerEngagementEventORM.created_at >= start_dt,
                    PlayerEngagementEventORM.created_at < end_dt,
                    PlayerEngagementEventORM.event_type.in_(funnel_types),
                )
                .group_by(PlayerEngagementEventORM.event_type)
            )
        ).all()
        funnel_players = {str(event_type): int(count) for event_type, count in funnel_rows}
        storyteller_fallbacks = await self._session.scalar(
            select(func.count())
            .select_from(DailyChronicleORM)
            .where(
                DailyChronicleORM.simulation_date == metric_date,
                DailyChronicleORM.used_fallback.is_(True),
            )
        )
        storyteller_failures = await self._session.scalar(
            select(func.count())
            .select_from(DailyChronicleORM)
            .where(
                DailyChronicleORM.simulation_date == metric_date,
                DailyChronicleORM.generation_mode == "deterministic_failure",
            )
        )
        registrations = funnel_players.get("registration_completed", 0)
        onboardings = funnel_players.get("onboarding_completed", 0)
        daily_runs = funnel_players.get("daily_run_enqueued", 0)
        actions = funnel_players.get("action_submitted", 0)
        chronicle_opens = int(chronicle_open_players or 0)
        sites_viewed = funnel_players.get("historical_sites_viewed", 0)
        expeditions = funnel_players.get("historical_expedition_submitted", 0)
        expedition_results = funnel_players.get("historical_expedition_result_viewed", 0)

        def _conversion(numerator: int, denominator: int) -> float:
            return round(numerator / denominator, 4) if denominator else 0.0

        first_chronicles = (
            select(
                SectORM.player_id.label("player_id"),
                func.min(DailyChronicleORM.generated_at).label("first_generated_at"),
            )
            .join(DailyChronicleORM, DailyChronicleORM.sect_id == SectORM.id)
            .group_by(SectORM.player_id)
            .subquery()
        )
        avg_time_to_first_chronicle_seconds = await self._session.scalar(
            select(
                func.avg(
                    func.extract(
                        "epoch",
                        first_chronicles.c.first_generated_at - PlayerORM.created_at,
                    )
                )
            )
            .select_from(first_chronicles)
            .join(PlayerORM, PlayerORM.id == first_chronicles.c.player_id)
            .where(
                first_chronicles.c.first_generated_at >= start_dt,
                first_chronicles.c.first_generated_at < end_dt,
                PlayerORM.created_at <= first_chronicles.c.first_generated_at,
            )
        )

        notifications_total = await self._session.scalar(
            select(func.count())
            .select_from(PlayerNotificationORM)
            .where(
                PlayerNotificationORM.created_at >= start_dt,
                PlayerNotificationORM.created_at < end_dt,
            )
        )
        notifications_interacted = await self._session.scalar(
            select(func.count())
            .select_from(PlayerEngagementEventORM)
            .where(
                PlayerEngagementEventORM.created_at >= start_dt,
                PlayerEngagementEventORM.created_at < end_dt,
                PlayerEngagementEventORM.event_type.in_(
                    ["notification_acknowledge", "notification_dismiss"]
                ),
            )
        )
        notification_interaction_rate = (
            round((float(notifications_interacted or 0) / float(notifications_total or 0)), 4)
            if (notifications_total or 0)
            else 0.0
        )

        yesterday_start = start_dt - timedelta(days=1)
        yesterday_end = start_dt
        returning_players = await self._session.scalar(
            select(func.count(func.distinct(PlayerORM.id)))
            .select_from(PlayerORM)
            .where(
                PlayerORM.last_active_at >= start_dt,
                PlayerORM.last_active_at < end_dt,
                PlayerORM.id.in_(
                    select(PlayerORM.id).where(
                        PlayerORM.last_active_at >= yesterday_start,
                        PlayerORM.last_active_at < yesterday_end,
                    )
                ),
            )
        )
        yesterday_active_players = await self._session.scalar(
            select(func.count(func.distinct(PlayerORM.id)))
            .select_from(PlayerORM)
            .where(
                PlayerORM.last_active_at >= yesterday_start,
                PlayerORM.last_active_at < yesterday_end,
            )
        )
        daily_return_rate = (
            round((float(returning_players or 0) / float(yesterday_active_players or 0)), 4)
            if (yesterday_active_players or 0)
            else 0.0
        )

        cohort_players = (
            select(PlayerEngagementEventORM.player_id)
            .where(
                PlayerEngagementEventORM.created_at >= start_dt,
                PlayerEngagementEventORM.created_at < end_dt,
            )
            .distinct()
            .subquery()
        )

        async def _cohort_return_rate(days: int) -> float:
            window_start = end_dt + timedelta(days=days - 1)
            window_end = end_dt + timedelta(days=days)
            returned = await self._session.scalar(
                select(func.count(func.distinct(PlayerEngagementEventORM.player_id))).where(
                    PlayerEngagementEventORM.player_id.in_(select(cohort_players.c.player_id)),
                    PlayerEngagementEventORM.created_at >= window_start,
                    PlayerEngagementEventORM.created_at < window_end,
                )
            )
            cohort_size = await self._session.scalar(
                select(func.count()).select_from(cohort_players)
            )
            return round(float(returned or 0) / float(cohort_size or 0), 4) if cohort_size else 0.0

        d1_return_rate = await _cohort_return_rate(1)
        d7_return_rate = await _cohort_return_rate(7)

        sect_evolution_discoveries = await self._session.scalar(
            select(func.count())
            .select_from(EventORM)
            .where(
                EventORM.occurred_at >= start_naive,
                EventORM.occurred_at < end_naive,
                cast(EventORM.event_type, String) == "discovery",
                EventORM.context["system"].as_string() == "sect_evolution",
                EventORM.context["is_drift"].as_boolean() == False,  # noqa: E712
            )
        )
        sect_evolution_drifts = await self._session.scalar(
            select(func.count())
            .select_from(EventORM)
            .where(
                EventORM.occurred_at >= start_naive,
                EventORM.occurred_at < end_naive,
                cast(EventORM.event_type, String) == "discovery",
                EventORM.context["system"].as_string() == "sect_evolution",
                EventORM.context["is_drift"].as_boolean() == True,  # noqa: E712
            )
        )
        sect_evolution_composite_reveals = await self._session.scalar(
            select(func.count())
            .select_from(EventORM)
            .where(
                EventORM.occurred_at >= start_naive,
                EventORM.occurred_at < end_naive,
                cast(EventORM.event_type, String) == "discovery",
                EventORM.context["system"].as_string() == "sect_evolution",
                EventORM.context["discovery_type"].as_string() == "composite",
            )
        )
        npc_events_generated = await self._session.scalar(
            select(func.count())
            .select_from(EventORM)
            .where(
                EventORM.occurred_at >= start_naive,
                EventORM.occurred_at < end_naive,
                EventORM.context["system"].as_string() == "npc_decision_cycle",
            )
        )

        chronicles_today = (
            await self._session.execute(
                select(DailyChronicleORM.prompt_tokens, DailyChronicleORM.completion_tokens).where(
                    DailyChronicleORM.simulation_date == metric_date
                )
            )
        ).all()
        ai_cost_per_chronicle = 0.0
        if chronicles_today:
            total_cost = 0.0
            for prompt_tokens, completion_tokens in chronicles_today:
                prompt_cost = (
                    float(prompt_tokens or 0) / 1000.0
                ) * settings.ai_prompt_cost_per_1k_tokens_usd
                completion_cost = (
                    float(completion_tokens or 0) / 1000.0
                ) * settings.ai_completion_cost_per_1k_tokens_usd
                total_cost += prompt_cost + completion_cost
            ai_cost_per_chronicle = round(total_cost / len(chronicles_today), 6)

        return DailyMetrics(
            metric_date=metric_date,
            daily_active_sects=int(daily_active_sects or 0),
            chronicle_attempts=attempted,
            chronicle_success_rate=chronicle_success_rate,
            qi_generated=round(float(qi_generated or 0.0), 4),
            qi_spent=round(float(qi_spent or 0.0), 4),
            events_generated=int(events_generated or 0),
            agent_actions=int(agent_actions or 0),
            simulation_failures=int(simulation_failures or 0),
            story_chain_throughput=int(story_chain_throughput or 0),
            story_chain_retries=int(story_chain_retries or 0),
            story_chain_dead_letters=int(story_chain_dead_letters or 0),
            chronicle_open_rate=chronicle_open_rate,
            decision_completed_players=int(decision_completed_players or 0),
            return_after_consequence_players=int(return_after_consequence_players or 0),
            registration_players=funnel_players.get("registration_completed", 0),
            onboarding_completed_players=funnel_players.get("onboarding_completed", 0),
            daily_runs_enqueued_players=funnel_players.get("daily_run_enqueued", 0),
            action_submitted_players=funnel_players.get("action_submitted", 0),
            historical_sites_viewed_players=funnel_players.get("historical_sites_viewed", 0),
            expeditions_submitted_players=funnel_players.get("historical_expedition_submitted", 0),
            expedition_results_viewed_players=funnel_players.get(
                "historical_expedition_result_viewed", 0
            ),
            storyteller_fallbacks=int(storyteller_fallbacks or 0),
            storyteller_failures=int(storyteller_failures or 0),
            chronicle_open_players=int(chronicle_open_players or 0),
            worker_failure_ticks=int(worker_failure_ticks or 0),
            worker_failures=int(worker_failures or 0),
            registration_to_onboarding_rate=_conversion(onboardings, registrations),
            onboarding_to_daily_run_rate=_conversion(daily_runs, onboardings),
            action_to_chronicle_open_rate=_conversion(chronicle_opens, actions),
            site_to_expedition_rate=_conversion(expeditions, sites_viewed),
            expedition_to_result_rate=_conversion(expedition_results, expeditions),
            avg_time_to_first_chronicle_seconds=round(
                float(avg_time_to_first_chronicle_seconds or 0.0), 2
            ),
            notification_interaction_rate=notification_interaction_rate,
            daily_return_rate=daily_return_rate,
            d1_return_rate=d1_return_rate,
            d7_return_rate=d7_return_rate,
            sect_evolution_discoveries=int(sect_evolution_discoveries or 0),
            sect_evolution_drifts=int(sect_evolution_drifts or 0),
            sect_evolution_composite_reveals=int(sect_evolution_composite_reveals or 0),
            ai_cost_per_chronicle_usd=ai_cost_per_chronicle,
            npc_events_generated=int(npc_events_generated or 0),
        )

    async def auth_abuse_counters(self, *, metric_date: date) -> AuthAbuseCounters:
        start_dt, end_dt = _day_bounds_utc(metric_date)
        event_types = (
            "login_failed",
            "login_locked",
            "refresh_reuse_detected",
            "register_rate_limited",
            "login_rate_limited",
            "refresh_rate_limited",
            "logout_rate_limited",
        )

        counts_rows = (
            await self._session.execute(
                select(
                    AuthAuditEventORM.event_type,
                    func.count().label("count"),
                )
                .where(
                    AuthAuditEventORM.occurred_at >= start_dt,
                    AuthAuditEventORM.occurred_at < end_dt,
                    AuthAuditEventORM.event_type.in_(event_types),
                )
                .group_by(AuthAuditEventORM.event_type)
            )
        ).all()

        counts = {event_type: int(count or 0) for event_type, count in counts_rows}
        unique_ip_hashes = await self._session.scalar(
            select(func.count(func.distinct(AuthAuditEventORM.ip_hash))).where(
                AuthAuditEventORM.occurred_at >= start_dt,
                AuthAuditEventORM.occurred_at < end_dt,
                AuthAuditEventORM.event_type.in_(event_types),
                AuthAuditEventORM.ip_hash.is_not(None),
            )
        )

        register_rate_limited = int(counts.get("register_rate_limited", 0))
        login_rate_limited = int(counts.get("login_rate_limited", 0))
        refresh_rate_limited = int(counts.get("refresh_rate_limited", 0))
        logout_rate_limited = int(counts.get("logout_rate_limited", 0))
        total_rate_limited = (
            register_rate_limited + login_rate_limited + refresh_rate_limited + logout_rate_limited
        )

        return AuthAbuseCounters(
            metric_date=metric_date,
            login_failed=int(counts.get("login_failed", 0)),
            login_locked=int(counts.get("login_locked", 0)),
            refresh_reuse_detected=int(counts.get("refresh_reuse_detected", 0)),
            register_rate_limited=register_rate_limited,
            login_rate_limited=login_rate_limited,
            refresh_rate_limited=refresh_rate_limited,
            logout_rate_limited=logout_rate_limited,
            total_rate_limited=total_rate_limited,
            total_abuse_events=sum(int(value) for value in counts.values()),
            unique_ip_hashes=int(unique_ip_hashes or 0),
        )

    async def operational_dashboard(
        self,
        *,
        metric_date: date,
        outbox_lag_seconds: int | None = None,
        outbox_failed_messages: int | None = None,
        outbox_dead_letter_messages: int | None = None,
        max_chronicle_failure_rate: float = 0.1,
        max_chronicle_latency_seconds: float = 900.0,
        min_chronicle_open_rate: float = 0.2,
        min_notification_interaction_rate: float = 0.2,
        min_daily_return_rate: float = 0.2,
        min_d1_return_rate: float = 0.15,
        min_d7_return_rate: float = 0.08,
    ) -> OperationalDashboard:
        thresholds = AlertThresholds(
            outbox_lag_seconds=(
                int(outbox_lag_seconds)
                if outbox_lag_seconds is not None
                else int(settings.readiness_outbox_lag_seconds)
            ),
            outbox_failed_messages=(
                int(outbox_failed_messages)
                if outbox_failed_messages is not None
                else int(settings.readiness_outbox_failed_messages)
            ),
            outbox_dead_letter_messages=(
                int(outbox_dead_letter_messages)
                if outbox_dead_letter_messages is not None
                else int(settings.readiness_outbox_dead_letter_messages)
            ),
            max_chronicle_failure_rate=max_chronicle_failure_rate,
            max_chronicle_latency_seconds=max_chronicle_latency_seconds,
            min_chronicle_open_rate=min_chronicle_open_rate,
            min_notification_interaction_rate=min_notification_interaction_rate,
            min_daily_return_rate=min_daily_return_rate,
            min_d1_return_rate=min_d1_return_rate,
            min_d7_return_rate=min_d7_return_rate,
        )

        daily = await self.daily_metrics(metric_date=metric_date)
        status_rows = (
            await self._session.execute(
                select(EventOutboxORM.status, func.count()).group_by(EventOutboxORM.status)
            )
        ).all()
        status_counts = {str(status): int(count or 0) for status, count in status_rows}

        oldest_pending_created_at = await self._session.scalar(
            select(func.min(EventOutboxORM.created_at)).where(EventOutboxORM.status == "pending")
        )
        now = datetime.now(tz=UTC)
        pending_age_seconds = 0
        if oldest_pending_created_at is not None:
            pending_age_seconds = int(max((now - oldest_pending_created_at).total_seconds(), 0))

        chronicle_latency_expr = func.extract(
            "epoch",
            DailyChronicleORM.generated_at - DailySimulationRunORM.committed_at,
        )
        avg_latency_seconds, p95_latency_seconds = (
            await self._session.execute(
                select(
                    func.avg(chronicle_latency_expr),
                    func.percentile_cont(0.95).within_group(chronicle_latency_expr),
                )
                .select_from(DailyChronicleORM)
                .join(
                    DailySimulationRunORM,
                    DailySimulationRunORM.id == DailyChronicleORM.run_id,
                )
                .where(
                    DailySimulationRunORM.simulation_date == metric_date,
                    DailySimulationRunORM.committed_at.is_not(None),
                    DailyChronicleORM.generated_at.is_not(None),
                )
            )
        ).one()

        avg_latency = round(float(avg_latency_seconds or 0.0), 2)
        p95_latency = round(float(p95_latency_seconds or 0.0), 2)
        has_chronicle_attempts = int(daily.chronicle_attempts) > 0
        failure_rate = (
            round(1.0 - float(daily.chronicle_success_rate), 4) if has_chronicle_attempts else 0.0
        )

        alerts = (
            OperationalAlert(
                code="OUTBOX_LAG",
                severity="critical",
                triggered=pending_age_seconds > thresholds.outbox_lag_seconds,
                value=float(pending_age_seconds),
                threshold=float(thresholds.outbox_lag_seconds),
                message="Oldest pending outbox age exceeds threshold.",
            ),
            OperationalAlert(
                code="OUTBOX_FAILED_GROWTH",
                severity="warning",
                triggered=int(status_counts.get("failed", 0)) > thresholds.outbox_failed_messages,
                value=float(status_counts.get("failed", 0)),
                threshold=float(thresholds.outbox_failed_messages),
                message="Failed outbox messages exceeded threshold.",
            ),
            OperationalAlert(
                code="OUTBOX_DEAD_LETTER",
                severity="critical",
                triggered=int(status_counts.get("dead_letter", 0))
                > thresholds.outbox_dead_letter_messages,
                value=float(status_counts.get("dead_letter", 0)),
                threshold=float(thresholds.outbox_dead_letter_messages),
                message="Dead-letter outbox messages exceeded threshold.",
            ),
            OperationalAlert(
                code="CHRONICLE_FAILURE_RATE",
                severity="warning",
                triggered=has_chronicle_attempts
                and (failure_rate > thresholds.max_chronicle_failure_rate),
                value=float(failure_rate),
                threshold=float(thresholds.max_chronicle_failure_rate),
                message="Chronicle failure rate exceeded threshold.",
            ),
            OperationalAlert(
                code="CHRONICLE_LATENCY",
                severity="warning",
                triggered=avg_latency > thresholds.max_chronicle_latency_seconds,
                value=float(avg_latency),
                threshold=float(thresholds.max_chronicle_latency_seconds),
                message="Average chronicle completion latency exceeded threshold.",
            ),
            OperationalAlert(
                code="CHRONICLE_OPEN_RATE",
                severity="warning",
                triggered=float(daily.chronicle_open_rate) < thresholds.min_chronicle_open_rate,
                value=float(daily.chronicle_open_rate),
                threshold=float(thresholds.min_chronicle_open_rate),
                message="Chronicle open rate dropped below threshold.",
            ),
            OperationalAlert(
                code="NOTIFICATION_INTERACTION_RATE",
                severity="warning",
                triggered=float(daily.notification_interaction_rate)
                < thresholds.min_notification_interaction_rate,
                value=float(daily.notification_interaction_rate),
                threshold=float(thresholds.min_notification_interaction_rate),
                message="Notification interaction rate dropped below threshold.",
            ),
            OperationalAlert(
                code="DAILY_RETURN_RATE",
                severity="warning",
                triggered=float(daily.daily_return_rate) < thresholds.min_daily_return_rate,
                value=float(daily.daily_return_rate),
                threshold=float(thresholds.min_daily_return_rate),
                message="Day-over-day return dropped below threshold.",
            ),
            OperationalAlert(
                code="D1_RETURN_RATE",
                severity="warning",
                triggered=float(daily.d1_return_rate) < thresholds.min_d1_return_rate,
                value=float(daily.d1_return_rate),
                threshold=float(thresholds.min_d1_return_rate),
                message="D1 cohort return rate dropped below threshold.",
            ),
            OperationalAlert(
                code="D7_RETURN_RATE",
                severity="warning",
                triggered=float(daily.d7_return_rate) < thresholds.min_d7_return_rate,
                value=float(daily.d7_return_rate),
                threshold=float(thresholds.min_d7_return_rate),
                message="D7 cohort return rate dropped below threshold.",
            ),
        )

        return OperationalDashboard(
            metric_date=metric_date,
            queue_pending=int(status_counts.get("pending", 0)),
            queue_processing=int(status_counts.get("processing", 0)),
            queue_failed=int(status_counts.get("failed", 0)),
            queue_dead_letter=int(status_counts.get("dead_letter", 0)),
            queue_published=int(status_counts.get("published", 0)),
            queue_oldest_pending_age_seconds=pending_age_seconds,
            chronicle_attempts=int(daily.chronicle_attempts),
            chronicle_success_rate=float(daily.chronicle_success_rate),
            simulation_failures=int(daily.simulation_failures),
            avg_chronicle_latency_seconds=avg_latency,
            p95_chronicle_latency_seconds=p95_latency,
            chronicle_open_rate=float(daily.chronicle_open_rate),
            notification_interaction_rate=float(daily.notification_interaction_rate),
            decision_completed_players=int(getattr(daily, "decision_completed_players", 0)),
            return_after_consequence_players=int(
                getattr(daily, "return_after_consequence_players", 0)
            ),
            registration_players=int(daily.registration_players),
            onboarding_completed_players=int(daily.onboarding_completed_players),
            daily_runs_enqueued_players=int(daily.daily_runs_enqueued_players),
            action_submitted_players=int(daily.action_submitted_players),
            historical_sites_viewed_players=int(daily.historical_sites_viewed_players),
            expeditions_submitted_players=int(daily.expeditions_submitted_players),
            expedition_results_viewed_players=int(daily.expedition_results_viewed_players),
            storyteller_fallbacks=int(daily.storyteller_fallbacks),
            storyteller_failures=int(daily.storyteller_failures),
            chronicle_open_players=int(daily.chronicle_open_players),
            worker_failure_ticks=int(daily.worker_failure_ticks),
            worker_failures=int(daily.worker_failures),
            registration_to_onboarding_rate=float(daily.registration_to_onboarding_rate),
            onboarding_to_daily_run_rate=float(daily.onboarding_to_daily_run_rate),
            action_to_chronicle_open_rate=float(daily.action_to_chronicle_open_rate),
            site_to_expedition_rate=float(daily.site_to_expedition_rate),
            expedition_to_result_rate=float(daily.expedition_to_result_rate),
            avg_time_to_first_chronicle_seconds=float(daily.avg_time_to_first_chronicle_seconds),
            daily_return_rate=float(daily.daily_return_rate),
            d1_return_rate=float(daily.d1_return_rate),
            d7_return_rate=float(daily.d7_return_rate),
            thresholds=thresholds,
            alerts=alerts,
            npc_events_generated=int(daily.npc_events_generated),
        )


def _day_bounds_utc(metric_date: date) -> tuple[datetime, datetime]:
    start = datetime.combine(metric_date, time.min, tzinfo=UTC)
    end = start + timedelta(days=1)
    return start, end


def _trend_direction(*, discoveries: int, drifts: int) -> str:
    if discoveries > drifts:
        return "rising"
    if drifts > discoveries:
        return "drifting"
    if discoveries == 0 and drifts == 0:
        return "quiet"
    return "mixed"
