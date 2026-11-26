from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from time import perf_counter

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.domain.story_prioritization import (
    MAX_CANDIDATES,
    StoryCharacterUpdate,
    StoryIssueCandidate,
    StoryIssueSelection,
    StoryThread,
    StoryThreadStatus,
    select_story_issue,
)
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.story_issues import (
    StoryIssueParticipantORM,
    StoryIssueThreadEventORM,
    StoryIssueThreadORM,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class StoryIssueSnapshotData:
    selection: StoryIssueSelection
    latest_events: dict[uuid.UUID, EventORM]
    source_event_ids_by_thread: dict[uuid.UUID, tuple[uuid.UUID, ...]]


async def get_story_issue_snapshot(
    session: AsyncSession,
    *,
    sect_id: uuid.UUID,
) -> StoryIssueSnapshotData:
    started_at = perf_counter()
    as_of_simulation_date = await session.scalar(
        select(func.max(DailySimulationRunORM.simulation_date)).where(
            DailySimulationRunORM.sect_id == sect_id,
            DailySimulationRunORM.committed_at.is_not(None),
        )
    )
    thread_rows = list(
        (
            await session.scalars(
                select(StoryIssueThreadORM)
                .where(
                    StoryIssueThreadORM.sect_id == sect_id,
                    StoryIssueThreadORM.status.in_(
                        [
                            StoryThreadStatus.OPEN.value,
                            StoryThreadStatus.ACTIVE.value,
                            StoryThreadStatus.ESCALATING.value,
                        ]
                    ),
                )
                .order_by(
                    StoryIssueThreadORM.human_stakes.desc(),
                    StoryIssueThreadORM.consequence_visibility.desc(),
                    StoryIssueThreadORM.relationship_impact.desc(),
                    StoryIssueThreadORM.continuity.desc(),
                    StoryIssueThreadORM.novelty.desc(),
                    StoryIssueThreadORM.last_advanced_simulation_date.desc(),
                    StoryIssueThreadORM.root_event_id,
                )
                .limit(MAX_CANDIDATES)
            )
        ).all()
    )

    thread_ids = [row.id for row in thread_rows]
    participant_rows: list[StoryIssueParticipantORM] = []
    if thread_ids:
        participant_rows = list(
            (
                await session.scalars(
                    select(StoryIssueParticipantORM)
                    .where(StoryIssueParticipantORM.thread_id.in_(thread_ids))
                    .order_by(
                        StoryIssueParticipantORM.priority.desc(),
                        StoryIssueParticipantORM.last_occurred_at.desc(),
                        StoryIssueParticipantORM.agent_id,
                    )
                    .limit(MAX_CANDIDATES * 2)
                )
            ).all()
        )
    participants_by_thread: dict[uuid.UUID, list[uuid.UUID]] = {}
    for participant in participant_rows:
        participants_by_thread.setdefault(participant.thread_id, []).append(participant.agent_id)

    latest_event_ids = {row.latest_event_id for row in thread_rows}
    latest_events: dict[uuid.UUID, EventORM] = {}
    if latest_event_ids:
        latest_events = {
            event.id: event
            for event in (
                await session.scalars(
                    select(EventORM)
                    .where(EventORM.sect_id == sect_id, EventORM.id.in_(latest_event_ids))
                    .limit(MAX_CANDIDATES)
                )
            ).all()
        }

    candidates: list[StoryIssueCandidate] = []
    for row in thread_rows:
        participant_ids = tuple(sorted(set(participants_by_thread.get(row.id, ())), key=str))
        latest_event = latest_events.get(row.latest_event_id)
        if not participant_ids or latest_event is None:
            continue
        source_event_ids = tuple(dict.fromkeys((row.root_event_id, row.latest_event_id)))
        candidates.append(
            StoryIssueCandidate(
                thread=StoryThread(
                    thread_id=row.id,
                    sect_id=row.sect_id,
                    status=StoryThreadStatus(row.status),
                    root_event_id=row.root_event_id,
                    source_event_ids=source_event_ids,
                    participant_ids=participant_ids,
                    unresolved_question=row.unresolved_question,
                    unresolved_consequence_event_id=row.unresolved_consequence_event_id,
                    opened_simulation_date=row.opened_simulation_date,
                    last_advanced_simulation_date=row.last_advanced_simulation_date,
                    superseded_by_thread_id=row.superseded_by_thread_id,
                ),
                human_stakes=row.human_stakes,
                consequence_visibility=row.consequence_visibility,
                relationship_impact=row.relationship_impact,
                continuity=row.continuity,
                novelty=row.novelty,
                latest_event_id=row.latest_event_id,
                latest_event_at=latest_event.occurred_at,
            )
        )

    character_updates_by_agent: dict[uuid.UUID, StoryCharacterUpdate] = {}
    for participant in participant_rows:
        character_updates_by_agent.setdefault(
            participant.agent_id,
            StoryCharacterUpdate(
                agent_id=participant.agent_id,
                source_event_id=participant.last_event_id,
                occurred_at=participant.last_occurred_at,
                priority=participant.priority,
            ),
        )
        if len(character_updates_by_agent) >= MAX_CANDIDATES:
            break

    if as_of_simulation_date is not None:
        day_start = datetime.combine(as_of_simulation_date, time.min)
        day_end = day_start + timedelta(days=1)
        daily_event_rows = (
            await session.execute(
                select(EventORM, EventParticipantORM.agent_id)
                .join(EventParticipantORM, EventParticipantORM.event_id == EventORM.id)
                .join(AgentORM, AgentORM.id == EventParticipantORM.agent_id)
                .where(
                    EventORM.sect_id == sect_id,
                    EventORM.occurred_at >= day_start,
                    EventORM.occurred_at < day_end,
                    AgentORM.sect_id == sect_id,
                )
                .order_by(
                    EventORM.severity.desc(),
                    EventORM.occurred_at.desc(),
                    EventORM.id,
                    EventParticipantORM.agent_id,
                )
                .limit(MAX_CANDIDATES)
            )
        ).all()
        for event, agent_id in daily_event_rows:
            character_updates_by_agent.setdefault(
                agent_id,
                StoryCharacterUpdate(
                    agent_id=agent_id,
                    source_event_id=event.id,
                    occurred_at=event.occurred_at,
                    priority=round(max(0.0, event.severity) * 100),
                ),
            )
            if len(character_updates_by_agent) >= MAX_CANDIDATES:
                break
    character_updates = list(character_updates_by_agent.values())
    selection = select_story_issue(
        sect_id=sect_id,
        as_of_simulation_date=as_of_simulation_date,
        candidates=candidates,
        character_updates=character_updates,
    )
    selected_candidates = [
        candidate
        for candidate in (selection.main_story, *selection.secondary_stories)
        if candidate is not None
    ]
    source_event_ids_by_thread = {
        candidate.thread.thread_id: list(
            dict.fromkeys(
                (candidate.thread.root_event_id, candidate.latest_event_id)
            )
        )
        for candidate in selected_candidates
    }
    selected_thread_ids = list(source_event_ids_by_thread)
    if selected_thread_ids:
        source_rows = (
            await session.scalars(
                select(StoryIssueThreadEventORM)
                .where(StoryIssueThreadEventORM.thread_id.in_(selected_thread_ids))
                .order_by(
                    StoryIssueThreadEventORM.simulation_date,
                    StoryIssueThreadEventORM.occurred_at,
                    StoryIssueThreadEventORM.event_id,
                )
                .limit(MAX_CANDIDATES)
            )
        ).all()
        for source_row in source_rows:
            event_ids = source_event_ids_by_thread[source_row.thread_id]
            if source_row.event_id not in event_ids:
                event_ids.append(source_row.event_id)

    logger.info(
        "story_issue_snapshot_read",
        extra={
            "policy_version": selection.policy_version,
            "candidate_count": len(candidates),
            "candidate_limit_reached": len(thread_rows) == MAX_CANDIDATES,
            "main_story_count": int(selection.main_story is not None),
            "secondary_story_count": len(selection.secondary_stories),
            "character_update_count": len(selection.character_updates),
            "query_duration_ms": round((perf_counter() - started_at) * 1000, 3),
        },
    )
    return StoryIssueSnapshotData(
        selection=selection,
        latest_events=latest_events,
        source_event_ids_by_thread={
            thread_id: tuple(event_ids)
            for thread_id, event_ids in source_event_ids_by_thread.items()
        },
    )