"""Daily operational and product metrics service."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.core.config import settings
from wuxia.infrastructure.database.orm.activities import ActivityORM
from wuxia.infrastructure.database.orm.chronicles import DailyChronicleORM
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.qi_allocations import QiAllocationORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.story_event_chains import StoryEventChainORM
from wuxia.infrastructure.database.orm.world_events import WorldEventORM


@dataclass(frozen=True)
class DailyMetrics:
    metric_date: date
    daily_active_sects: int
    chronicle_success_rate: float
    qi_generated: float
    qi_spent: float
    events_generated: int
    agent_actions: int
    simulation_failures: int
    story_chain_throughput: int
    story_chain_retries: int
    story_chain_dead_letters: int
    ai_cost_per_chronicle_usd: float


class MetricsService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def daily_metrics(self, *, metric_date: date) -> DailyMetrics:
        start_dt, end_dt = _day_bounds_utc(metric_date)

        activity_sects = select(ActivityORM.sect_id).where(
            ActivityORM.recorded_at >= start_dt,
            ActivityORM.recorded_at < end_dt,
        )
        event_sects = select(EventORM.sect_id).where(
            EventORM.occurred_at >= start_dt,
            EventORM.occurred_at < end_dt,
        )
        run_sects = select(DailySimulationRunORM.sect_id).where(
            DailySimulationRunORM.simulation_date == metric_date
        )
        allocation_sects = select(QiAllocationORM.sect_id).where(
            QiAllocationORM.allocated_at >= start_dt,
            QiAllocationORM.allocated_at < end_dt,
        )
        union_sects = activity_sects.union(event_sects, run_sects, allocation_sects).subquery()
        daily_active_sects = await self._session.scalar(select(func.count()).select_from(union_sects))

        runs_attempted = await self._session.scalar(
            select(func.count())
            .select_from(DailySimulationRunORM)
            .where(
                DailySimulationRunORM.simulation_date == metric_date,
                DailySimulationRunORM.status.in_(["chronicle_pending", "completed", "failed", "dead_letter"]),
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
                ActivityORM.recorded_at >= start_dt,
                ActivityORM.recorded_at < end_dt,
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
                QiAllocationORM.allocated_at >= start_dt,
                QiAllocationORM.allocated_at < end_dt,
            )
        )

        events_generated = await self._session.scalar(
            select(func.count())
            .select_from(EventORM)
            .where(
                EventORM.occurred_at >= start_dt,
                EventORM.occurred_at < end_dt,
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

        story_chain_throughput = await self._session.scalar(
            select(func.count())
            .select_from(StoryEventChainORM)
            .where(
                StoryEventChainORM.created_at >= start_dt,
                StoryEventChainORM.created_at < end_dt,
                StoryEventChainORM.status == "published",
            )
        )
        story_chain_retries = await self._session.scalar(
            select(func.coalesce(func.sum(StoryEventChainORM.retry_count), 0))
            .select_from(StoryEventChainORM)
            .where(
                StoryEventChainORM.created_at >= start_dt,
                StoryEventChainORM.created_at < end_dt,
            )
        )
        story_chain_dead_letters = await self._session.scalar(
            select(func.count())
            .select_from(StoryEventChainORM)
            .where(
                StoryEventChainORM.created_at >= start_dt,
                StoryEventChainORM.created_at < end_dt,
                StoryEventChainORM.status == "dead_letter",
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
                prompt_cost = (float(prompt_tokens or 0) / 1000.0) * settings.ai_prompt_cost_per_1k_tokens_usd
                completion_cost = (float(completion_tokens or 0) / 1000.0) * settings.ai_completion_cost_per_1k_tokens_usd
                total_cost += prompt_cost + completion_cost
            ai_cost_per_chronicle = round(total_cost / len(chronicles_today), 6)

        return DailyMetrics(
            metric_date=metric_date,
            daily_active_sects=int(daily_active_sects or 0),
            chronicle_success_rate=chronicle_success_rate,
            qi_generated=round(float(qi_generated or 0.0), 4),
            qi_spent=round(float(qi_spent or 0.0), 4),
            events_generated=int(events_generated or 0),
            agent_actions=int(agent_actions or 0),
            simulation_failures=int(simulation_failures or 0),
            story_chain_throughput=int(story_chain_throughput or 0),
            story_chain_retries=int(story_chain_retries or 0),
            story_chain_dead_letters=int(story_chain_dead_letters or 0),
            ai_cost_per_chronicle_usd=ai_cost_per_chronicle,
        )


def _day_bounds_utc(metric_date: date) -> tuple[datetime, datetime]:
    start = datetime.combine(metric_date, time.min, tzinfo=timezone.utc)
    end = start + timedelta(days=1)
    return start, end
