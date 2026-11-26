from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.application.story_issue_contract import StoryIssueDeclaration
from wuxia.application.story_issue_projection import StoryIssueProjectionService
from wuxia.domain.event_sourcing.events import (
    EventMetadata,
    StoryThreadResolvedEvent,
    StoryThreadSupersededEvent,
)
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.domain.story_prioritization import POLICY_VERSION, StoryThreadTransition
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.story_issues import (
    StoryIssueParticipantORM,
    StoryIssueThreadEventORM,
    StoryIssueThreadORM,
)
from wuxia.infrastructure.event_sourcing.outbox import EventOutbox
from wuxia.infrastructure.event_sourcing.postgres_event_store import PostgresEventStore


class StoryIssueOutcomeService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._projection = StoryIssueProjectionService(session)
        self._store = PostgresEventStore(lambda: session, outbox=EventOutbox(lambda: session))

    async def record_relationship_outcome(
        self,
        *,
        actor_id: uuid.UUID,
        sect_id: uuid.UUID,
        thread_id: uuid.UUID,
        root_event_id: uuid.UUID,
        evidence_event_ids: tuple[uuid.UUID, ...],
        transition: StoryThreadTransition,
        idempotency_key: str,
        occurred_at: datetime,
        replacement_thread_id: uuid.UUID | None = None,
    ) -> uuid.UUID:
        if transition not in {StoryThreadTransition.RESOLVE, StoryThreadTransition.SUPERSEDE}:
            raise ValueError(
                "An explicit relationship outcome must resolve or supersede an episode."
            )
        if not idempotency_key.strip() or len(idempotency_key) > 160:
            raise ValueError("idempotency_key must contain 1-160 characters.")
        if occurred_at.tzinfo is None:
            raise ValueError("Outcome time must be timezone-aware.")
        evidence_ids = tuple(sorted(set(evidence_event_ids), key=str))
        if not evidence_ids or len(evidence_ids) > 32:
            raise ValueError("An outcome requires 1-32 distinct canonical evidence events.")
        if (transition == StoryThreadTransition.SUPERSEDE) != (replacement_thread_id is not None):
            raise ValueError("Only supersession requires a replacement episode.")
        request = {
            "actor_id": str(actor_id),
            "thread_id": str(thread_id),
            "root_event_id": str(root_event_id),
            "evidence_event_ids": [str(value) for value in evidence_ids],
            "transition": transition.value,
            "replacement_thread_id": str(replacement_thread_id) if replacement_thread_id else None,
        }
        request_hash = hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()
        event_id = uuid.uuid5(sect_id, f"story-thread-outcome-v1:{idempotency_key}")
        async with self._session.begin_nested():
            sect = await self._session.scalar(
                select(SectORM).where(SectORM.id == sect_id).with_for_update()
            )
            if sect is None or sect.player_id != actor_id:
                raise ValueError("Only the owning player may declare a relationship outcome.")
            existing = await self._session.get(EventORM, event_id)
            if existing is not None:
                if (
                    existing.sect_id != sect_id
                    or existing.context.get("request_hash") != request_hash
                ):
                    raise ValueError("Conflicting relationship outcome idempotency key.")
                return event_id
            thread = await self._session.scalar(
                select(StoryIssueThreadORM)
                .where(
                    StoryIssueThreadORM.id == thread_id,
                    StoryIssueThreadORM.sect_id == sect_id,
                )
                .with_for_update()
            )
            if thread is None or thread.root_event_id != root_event_id:
                raise ValueError("Outcome must identify the exact same-sect episode root.")
            root = await self._session.get(EventORM, root_event_id)
            if root is None or root.context.get("system") != "relationship":
                raise ValueError("This command accepts only canonical relationship episodes.")
            thread_ids = [thread_id]
            if replacement_thread_id is not None:
                thread_ids.append(replacement_thread_id)
            links = (
                await self._session.execute(
                    select(StoryIssueThreadEventORM.thread_id, StoryIssueThreadEventORM.event_id)
                    .join(EventORM, EventORM.id == StoryIssueThreadEventORM.event_id)
                    .join(
                        StoryIssueThreadORM,
                        StoryIssueThreadORM.id == StoryIssueThreadEventORM.thread_id,
                    )
                    .where(
                        StoryIssueThreadEventORM.thread_id.in_(thread_ids),
                        StoryIssueThreadEventORM.event_id.in_(evidence_ids),
                        EventORM.sect_id == sect_id,
                        StoryIssueThreadORM.sect_id == sect_id,
                    )
                )
            ).all()
            if {link.event_id for link in links} != set(evidence_ids) or {
                link.thread_id for link in links
            } != set(thread_ids):
                raise ValueError("Evidence must cite each affected episode's canonical history.")
            participants = tuple(
                (
                    await self._session.scalars(
                        select(StoryIssueParticipantORM.agent_id)
                        .join(AgentORM, AgentORM.id == StoryIssueParticipantORM.agent_id)
                        .where(
                            StoryIssueParticipantORM.thread_id == thread_id,
                            AgentORM.sect_id == sect_id,
                        )
                        .order_by(StoryIssueParticipantORM.agent_id)
                        .limit(501)
                    )
                ).all()
            )
            if len(participants) != 2:
                raise ValueError(
                    "A relationship episode must identify exactly two affected people."
                )
            declaration = StoryIssueDeclaration(
                schema_version=1,
                policy_version=POLICY_VERSION,
                source_family=(
                    "relationship_resolution"
                    if transition == StoryThreadTransition.RESOLVE
                    else "relationship_supersession"
                ),
                simulation_date=await self._projection.latest_committed_simulation_date(sect_id),
                thread_id=thread_id,
                transition=transition,
                target_root_event_id=root_event_id,
                supersedes_thread_id=replacement_thread_id,
            )
            payload = {
                "system": "story_issue_outcome",
                "request_hash": request_hash,
                "outcome": "explicit_resolution"
                if transition == StoryThreadTransition.RESOLVE
                else "explicit_absorption",
                "evidence_event_ids": request["evidence_event_ids"],
                "source_event_id": str(root_event_id),
                "story_issue": declaration.model_dump(mode="json", exclude_none=True),
            }
            self._session.add(
                EventORM(
                    id=event_id,
                    sect_id=sect_id,
                    event_type=EventType.CONFLICT,
                    severity=0.0,
                    context=payload,
                    occurred_at=occurred_at,
                    simulation_date=declaration.simulation_date,
                )
            )
            await self._session.flush()
            self._session.add_all(
                [
                    EventParticipantORM(
                        event_id=event_id,
                        agent_id=agent_id,
                        role=EventParticipantRole.WITNESS,
                    )
                    for agent_id in participants
                ]
            )
            await self._session.flush()
            event_class = (
                StoryThreadResolvedEvent
                if transition == StoryThreadTransition.RESOLVE
                else StoryThreadSupersededEvent
            )
            await self._store.append_many_in_session(
                self._session,
                [
                    event_class(
                        meta=EventMetadata(
                            event_id=event_id,
                            stream_id=sect_id,
                            actor_id=actor_id,
                            sect_id=sect_id,
                            occurred_at=occurred_at,
                            simulation_date=declaration.simulation_date,
                            causation_id=root_event_id,
                        ),
                        payload=payload,
                    )
                ],
            )
            await self._projection.apply_explicit_transition(
                thread_id=thread_id,
                event_id=event_id,
                sect_id=sect_id,
                transition=transition,
                supersedes_thread_id=replacement_thread_id,
            )
        return event_id
