"""Transactional projection for forgotten, fragmented, and rediscovered knowledge."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.domain.discoveries.lifecycle import (
    DiscoveryFragment,
    DiscoveryLifecycle,
    DiscoveryLifecycleRejection,
    DiscoveryLifecycleState,
    DiscoveryTransition,
    RecoveryEvidence,
    RecoveryEvidenceKind,
    fragment_digest,
)
from wuxia.domain.event_sourcing.events import EventMetadata, LostDiscoveryTransitionEvent
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.lost_discoveries import (
    DiscoveryFragmentORM,
    DiscoveryTransitionORM,
    LostDiscoveryORM,
    RecoveryEvidenceORM,
)
from wuxia.infrastructure.database.orm.world_events import WorldEventORM
from wuxia.infrastructure.event_sourcing.outbox import EventOutbox
from wuxia.infrastructure.event_sourcing.postgres_event_store import PostgresEventStore


class LostDiscoveryService:
    """Apply source-validated discovery lifecycle transitions without committing."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._event_store = PostgresEventStore(
            lambda: session,
            outbox=EventOutbox(lambda: session),
        )

    async def open_hypothesis(
        self,
        *,
        source_event_id: uuid.UUID,
        discovery_key: str,
    ) -> tuple[LostDiscoveryORM, DiscoveryTransition]:
        key = discovery_key.strip().lower()
        if not key or len(key) > 160:
            raise ValueError("discovery_key must contain 1-160 characters")
        source = await self._require_source(source_event_id)
        if source.kind != "discovery.hypothesis":
            raise ValueError("hypothesis requires a canonical discovery.hypothesis event")
        candidate = source.payload.get("discovery_candidate")
        if not isinstance(candidate, dict) or candidate.get("discovery_key") != key:
            raise ValueError("canonical source lacks matching discovery_candidate facts")
        discovery_kind = candidate.get("discovery_kind")
        if not isinstance(discovery_kind, str) or not discovery_kind.strip():
            raise ValueError("discovery_candidate requires a non-empty discovery_kind")

        discovery_id = DiscoveryLifecycle.discovery_id(
            source_event_id=source.event_id,
            discovery_key=key,
        )
        await self._session.execute(
            insert(LostDiscoveryORM)
            .values(
                id=discovery_id,
                sect_id=source.sect_id,
                discovery_key=key,
                discovery_kind=discovery_kind,
                source_event_id=source.event_id,
                lifecycle_state=DiscoveryLifecycleState.UNKNOWN.value,
                version=0,
                last_transition_event_id=None,
                created_at=source.occurred_at,
                updated_at=source.occurred_at,
            )
            .on_conflict_do_nothing(constraint="uq_lost_discovery_sect_key")
        )
        row = await self._session.scalar(
            select(LostDiscoveryORM)
            .where(
                LostDiscoveryORM.sect_id == source.sect_id, LostDiscoveryORM.discovery_key == key
            )
            .with_for_update()
        )
        if row is None or row.id != discovery_id or row.source_event_id != source.event_id:
            raise ValueError("discovery key is already bound to a different canonical source")

        existing_transition = await self._get_transition(
            discovery_id=discovery_id,
            source_event_id=source.event_id,
            target=DiscoveryLifecycleState.HYPOTHESIS,
        )
        if existing_transition is not None:
            return row, await self._transition_from_row(existing_transition)

        transition = DiscoveryLifecycle.transition(
            discovery_id=discovery_id,
            from_state=DiscoveryLifecycleState(row.lifecycle_state),
            to_state=DiscoveryLifecycleState.HYPOTHESIS,
            source_event_id=source.event_id,
            current_version=row.version,
        )
        if isinstance(transition, DiscoveryLifecycleRejection):
            raise ValueError(f"hypothesis transition rejected: {transition.value}")
        await self._persist_transition(row=row, source=source, transition=transition)
        return row, transition

    async def transition(
        self,
        *,
        discovery_id: uuid.UUID,
        source_event_id: uuid.UUID,
        to_state: DiscoveryLifecycleState,
    ) -> DiscoveryTransition:
        source = await self._require_source(source_event_id)
        row = await self._session.scalar(
            select(LostDiscoveryORM)
            .where(LostDiscoveryORM.id == discovery_id, LostDiscoveryORM.sect_id == source.sect_id)
            .with_for_update()
        )
        if row is None:
            raise ValueError("discovery does not exist in the source event's sect")
        lifecycle_facts = source.payload.get("discovery_lifecycle")
        if (
            not isinstance(lifecycle_facts, dict)
            or lifecycle_facts.get("discovery_id") != str(discovery_id)
            or lifecycle_facts.get("to_state") != to_state.value
        ):
            raise ValueError("canonical source lacks matching discovery_lifecycle facts")
        if to_state is DiscoveryLifecycleState.LOST and source.kind != "discovery.forgotten":
            raise ValueError("lost transition requires a canonical discovery.forgotten event")
        if (
            to_state is DiscoveryLifecycleState.FRAGMENTED
            and source.kind != "discovery.fragment.recorded"
        ):
            raise ValueError(
                "fragmented transition requires a canonical discovery.fragment.recorded event"
            )
        if (
            to_state
            in {
                DiscoveryLifecycleState.DISCOVERY,
                DiscoveryLifecycleState.TRADITION,
                DiscoveryLifecycleState.LEGACY,
            }
            and source.kind != "discovery.milestone"
        ):
            raise ValueError("milestone transition requires a canonical discovery.milestone event")
        if (
            to_state is DiscoveryLifecycleState.REDISCOVERED
            and source.kind != "discovery.rediscovered"
        ):
            raise ValueError("rediscovery requires a canonical discovery.rediscovered event")

        existing_transition = await self._get_transition(
            discovery_id=discovery_id,
            source_event_id=source_event_id,
            target=to_state,
        )
        if existing_transition is not None:
            return await self._transition_from_row(existing_transition)

        fragment_rows: list[DiscoveryFragmentORM] = []
        if to_state is DiscoveryLifecycleState.FRAGMENTED:
            fragment_rows = await self._persist_fragments(
                discovery_id=discovery_id,
                source_event_id=source.event_id,
                occurred_at=source.occurred_at,
                facts=lifecycle_facts,
            )
        fragments = tuple(self._fragment_from_row(fragment) for fragment in fragment_rows)
        evidence_rows: list[RecoveryEvidenceORM] = []
        if to_state is DiscoveryLifecycleState.REDISCOVERED:
            evidence_rows = await self._persist_recovery_evidence(
                discovery_id=discovery_id,
                transition_source=source,
                facts=lifecycle_facts,
            )
            all_fragment_rows = (
                await self._session.scalars(
                    select(DiscoveryFragmentORM)
                    .where(DiscoveryFragmentORM.discovery_id == discovery_id)
                    .order_by(DiscoveryFragmentORM.id)
                )
            ).all()
            fragments = tuple(self._fragment_from_row(fragment) for fragment in all_fragment_rows)
        evidence = tuple(self._evidence_from_row(item) for item in evidence_rows)

        transition = DiscoveryLifecycle.transition(
            discovery_id=discovery_id,
            from_state=DiscoveryLifecycleState(row.lifecycle_state),
            to_state=to_state,
            source_event_id=source.event_id,
            current_version=row.version,
            fragments=fragments,
            recovery_evidence=evidence,
        )
        if isinstance(transition, DiscoveryLifecycleRejection):
            raise ValueError(f"discovery transition rejected: {transition.value}")
        await self._persist_transition(row=row, source=source, transition=transition)
        return transition

    async def _persist_fragments(
        self,
        *,
        discovery_id: uuid.UUID,
        source_event_id: uuid.UUID,
        occurred_at: datetime,
        facts: dict[str, Any],
    ) -> list[DiscoveryFragmentORM]:
        raw_fragments = facts.get("fragments")
        if not isinstance(raw_fragments, list) or not raw_fragments:
            raise ValueError("fragmented transition requires structured fragments")
        for raw in raw_fragments:
            if not isinstance(raw, dict):
                raise ValueError("fragment entries must be structured objects")
            key = raw.get("fragment_key")
            kind = raw.get("fragment_kind")
            content = raw.get("structured_content")
            if (
                not isinstance(key, str)
                or not isinstance(kind, str)
                or not isinstance(content, dict)
            ):
                raise ValueError("fragment requires key, kind, and structured_content")
            digest = fragment_digest(content)
            fragment_id = uuid.uuid5(source_event_id, f"discovery-fragment-v1:{discovery_id}:{key}")
            await self._session.execute(
                insert(DiscoveryFragmentORM)
                .values(
                    id=fragment_id,
                    discovery_id=discovery_id,
                    source_event_id=source_event_id,
                    fragment_key=key,
                    fragment_kind=kind,
                    content_digest=digest,
                    created_at=occurred_at,
                )
                .on_conflict_do_nothing(constraint="uq_discovery_fragment_replay")
            )
        return list(
            (
                await self._session.scalars(
                    select(DiscoveryFragmentORM)
                    .where(
                        DiscoveryFragmentORM.discovery_id == discovery_id,
                        DiscoveryFragmentORM.source_event_id == source_event_id,
                    )
                    .order_by(DiscoveryFragmentORM.id)
                )
            ).all()
        )

    async def _persist_recovery_evidence(
        self,
        *,
        discovery_id: uuid.UUID,
        transition_source: WorldEventORM,
        facts: dict[str, Any],
    ) -> list[RecoveryEvidenceORM]:
        raw_evidence = facts.get("recovery_evidence")
        if not isinstance(raw_evidence, list) or not raw_evidence:
            raise ValueError("rediscovery requires recovery_evidence")
        created: list[RecoveryEvidenceORM] = []
        for raw in raw_evidence:
            if not isinstance(raw, dict):
                raise ValueError("recovery evidence entries must be structured objects")
            try:
                evidence_kind = RecoveryEvidenceKind(str(raw["evidence_kind"]))
                fragment_id = uuid.UUID(str(raw["fragment_id"]))
                evidence_source_id = uuid.UUID(str(raw["source_event_id"]))
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError("recovery evidence has invalid source, kind, or fragment") from exc
            if evidence_source_id == transition_source.event_id:
                raise ValueError("recovery evidence must cite a separate canonical source event")
            evidence_source = await self._require_source(evidence_source_id)
            if evidence_source.sect_id != transition_source.sect_id:
                raise ValueError("recovery evidence must be in the same sect stream")
            evidence_facts = evidence_source.payload.get("recovery_evidence")
            if (
                evidence_source.kind != "discovery.recovery.evidence"
                or not isinstance(evidence_facts, dict)
                or evidence_facts.get("discovery_id") != str(discovery_id)
                or evidence_facts.get("fragment_id") != str(fragment_id)
                or evidence_facts.get("evidence_kind") != evidence_kind.value
            ):
                raise ValueError(
                    "recovery evidence source event does not attest the submitted evidence"
                )
            fragment = await self._session.scalar(
                select(DiscoveryFragmentORM).where(
                    DiscoveryFragmentORM.id == fragment_id,
                    DiscoveryFragmentORM.discovery_id == discovery_id,
                )
            )
            if fragment is None:
                raise ValueError("recovery evidence must reference a persisted fragment")
            evidence_id = uuid.uuid5(
                evidence_source_id,
                f"recovery-evidence-v1:{discovery_id}:{fragment_id}:{evidence_kind.value}",
            )
            await self._session.execute(
                insert(RecoveryEvidenceORM)
                .values(
                    id=evidence_id,
                    discovery_id=discovery_id,
                    source_event_id=evidence_source_id,
                    fragment_id=fragment_id,
                    evidence_kind=evidence_kind.value,
                    created_at=evidence_source.occurred_at,
                )
                .on_conflict_do_nothing(constraint="uq_discovery_recovery_evidence_replay")
            )
            created.append(
                RecoveryEvidenceORM(
                    id=evidence_id,
                    discovery_id=discovery_id,
                    source_event_id=evidence_source_id,
                    fragment_id=fragment_id,
                    evidence_kind=evidence_kind.value,
                    created_at=evidence_source.occurred_at,
                )
            )
        return created

    async def _persist_transition(
        self,
        *,
        row: LostDiscoveryORM,
        source: WorldEventORM,
        transition: DiscoveryTransition,
    ) -> None:
        row.lifecycle_state = transition.to_state.value
        row.version = transition.version
        row.last_transition_event_id = transition.id
        row.updated_at = source.occurred_at
        self._session.add(
            DiscoveryTransitionORM(
                id=transition.id,
                discovery_id=row.id,
                source_event_id=source.event_id,
                from_state=transition.from_state.value,
                to_state=transition.to_state.value,
                version=transition.version,
                occurred_at=source.occurred_at,
            )
        )
        payload = {
            "discovery_id": str(row.id),
            "discovery_key": row.discovery_key,
            "discovery_kind": row.discovery_kind,
            "source_event_id": str(source.event_id),
            "from_state": transition.from_state.value,
            "to_state": transition.to_state.value,
            "version": transition.version,
            "fragment_ids": [str(value) for value in transition.fragment_ids],
            "recovery_evidence_ids": [str(value) for value in transition.recovery_evidence_ids],
        }
        self._session.add(
            EventORM(
                id=transition.id,
                sect_id=row.sect_id,
                event_type=EventType.DISCOVERY,
                severity=0.7,
                context={"system": "lost_discovery_lifecycle", **payload},
                occurred_at=source.occurred_at,
            )
        )
        self._session.add(
            EventParticipantORM(
                event_id=transition.id,
                agent_id=source.actor_id,
                role=EventParticipantRole.INITIATOR,
            )
        )
        await self._event_store.append_many_in_session(
            self._session,
            [
                LostDiscoveryTransitionEvent(
                    meta=EventMetadata(
                        event_id=transition.id,
                        stream_id=row.sect_id,
                        actor_id=source.actor_id,
                        sect_id=row.sect_id,
                        occurred_at=source.occurred_at,
                        correlation_id=source.event_id,
                        causation_id=source.event_id,
                    ),
                    payload=payload,
                )
            ],
        )
        await self._session.flush()

    async def _require_source(self, source_event_id: uuid.UUID) -> WorldEventORM:
        source = await self._session.scalar(
            select(WorldEventORM).where(WorldEventORM.event_id == source_event_id)
        )
        if source is None:
            raise ValueError("source evidence must reference a canonical world event")
        initiator_id = await self._session.scalar(
            select(EventParticipantORM.agent_id)
            .join(AgentORM, AgentORM.id == EventParticipantORM.agent_id)
            .where(
                EventParticipantORM.event_id == source.event_id,
                EventParticipantORM.agent_id == source.actor_id,
                EventParticipantORM.role == EventParticipantRole.INITIATOR,
                AgentORM.sect_id == source.sect_id,
            )
        )
        if initiator_id is None:
            raise ValueError("discovery source requires a persisted same-sect initiating person")
        return source

    async def _get_transition(
        self,
        *,
        discovery_id: uuid.UUID,
        source_event_id: uuid.UUID,
        target: DiscoveryLifecycleState,
    ) -> DiscoveryTransitionORM | None:
        event_id = uuid.uuid5(
            source_event_id,
            f"discovery-transition-v1:{discovery_id}:{target.value}",
        )
        return await self._session.get(DiscoveryTransitionORM, event_id)

    async def _transition_from_row(self, row: DiscoveryTransitionORM) -> DiscoveryTransition:
        event = await self._session.scalar(
            select(WorldEventORM).where(WorldEventORM.event_id == row.id)
        )
        payload = event.payload if event is not None and isinstance(event.payload, dict) else {}
        return DiscoveryTransition(
            id=row.id,
            discovery_id=row.discovery_id,
            source_event_id=row.source_event_id,
            from_state=DiscoveryLifecycleState(row.from_state),
            to_state=DiscoveryLifecycleState(row.to_state),
            version=row.version,
            fragment_ids=tuple(
                sorted(
                    (uuid.UUID(str(value)) for value in payload.get("fragment_ids", [])),
                    key=str,
                )
            ),
            recovery_evidence_ids=tuple(
                sorted(
                    (uuid.UUID(str(value)) for value in payload.get("recovery_evidence_ids", [])),
                    key=str,
                )
            ),
        )

    @staticmethod
    def _fragment_from_row(row: DiscoveryFragmentORM) -> DiscoveryFragment:
        return DiscoveryFragment(
            id=row.id,
            discovery_id=row.discovery_id,
            source_event_id=row.source_event_id,
            fragment_key=row.fragment_key,
            fragment_kind=row.fragment_kind,
            content_digest=row.content_digest,
        )

    @staticmethod
    def _evidence_from_row(row: RecoveryEvidenceORM) -> RecoveryEvidence:
        return RecoveryEvidence(
            id=row.id,
            discovery_id=row.discovery_id,
            source_event_id=row.source_event_id,
            evidence_kind=RecoveryEvidenceKind(row.evidence_kind),
            fragment_id=row.fragment_id,
        )
