"""Dedicated worker execution plane for closed-alpha operations."""

from __future__ import annotations

import asyncio
import hashlib
import logging
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TypeVar

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.application.archive_service import ArchiveService
from wuxia.application.backend_services import _apply_sect_to_orm, _sect_from_orm
from wuxia.application.expedition_resolution_service import ExpeditionResolutionService
from wuxia.application.historical_site_projection import (
    process_pending_archive_fire_projections,
    process_pending_site_origin_projections,
)
from wuxia.application.sect_evolution_service import SectEvolutionScoringService
from wuxia.application.simulation_service import DailySimulationWorker
from wuxia.application.site_origin_producer import SiteOriginEventProducer
from wuxia.application.treaty_lifecycle import fulfill_due_treaties
from wuxia.domain.archive.snapshot import Season
from wuxia.domain.events.models import EventType
from wuxia.domain.sect.models import SectMasteryKind, SectTier
from wuxia.domain.sect.npc_cycles import NpcDecisionKind, derive_npc_daily_decision
from wuxia.domain.sect.rival_sects import RivalSect, RivalSectEventType
from wuxia.domain.sites.lifecycle import SiteOriginFamily
from wuxia.domain.sites.source_predicates import (
    SiteArtifactProfile,
    SiteDangerTier,
    SiteResolutionProfile,
    VisibilityScope,
)
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.realm_history import NpcSectDecisionORM
from wuxia.infrastructure.database.orm.rival_sects import (
    InterSectRelationORM,
    RivalSectDailyEventORM,
    RivalSectORM,
)
from wuxia.infrastructure.database.orm.sect_action_idempotency import SectActionIdempotencyORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.worker_metrics import WorkerFailureTickORM
from wuxia.infrastructure.database.repositories import SQLAlchemySectActionIdempotencyRepository
from wuxia.infrastructure.event_sourcing.outbox import EventOutbox

T = TypeVar("T")


@dataclass(slots=True)
class WorkerPlaneConfig:
    worker_id: str
    poll_seconds: float = 2.0
    lease_seconds: int = 60
    completion_limit: int = 25
    finalize_limit: int = 5
    outbox_stale_seconds: int = 300
    shadow_mode: bool = False
    archive_snapshot_interval_days: int = 90
    npc_decision_limit: int = 100
    alpha_history_layer_enabled: bool = False


@dataclass(slots=True)
class WorkerTickResult:
    timestamp: datetime
    claimed_runs: int = 0
    finalized_runs: int = 0
    completion_items_processed: int = 0
    action_lifecycles_completed: int = 0
    treaty_lifecycles_completed: int = 0
    expeditions_resolved: int = 0
    stale_outbox_requeued: int = 0
    snapshots_generated: int = 0
    failures: int = 0

    @property
    def did_work(self) -> bool:
        return any(
            [
                self.claimed_runs > 0,
                self.finalized_runs > 0,
                self.completion_items_processed > 0,
                self.action_lifecycles_completed > 0,
                self.treaty_lifecycles_completed > 0,
                self.expeditions_resolved > 0,
                self.stale_outbox_requeued > 0,
                self.snapshots_generated > 0,
            ]
        )


class WorkerPlane:
    """Runs claim/finalize, outbox completion, and recovery loops with DB-backed locks."""

    def __init__(
        self,
        session_factory: Callable[[], AsyncSession],
        config: WorkerPlaneConfig,
        *,
        logger: logging.Logger | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._config = config
        self._logger = logger or logging.getLogger("wuxia.worker")

    @staticmethod
    def _advisory_lock_id(lock_name: str) -> int:
        digest = hashlib.sha256(lock_name.encode("utf-8")).digest()
        return int.from_bytes(digest[:8], byteorder="big", signed=False) % ((1 << 63) - 1)

    async def _with_advisory_lock(
        self,
        lock_name: str,
        operation: Callable[[AsyncSession], Awaitable[T]],
    ) -> T | None:
        lock_id = self._advisory_lock_id(lock_name)
        async with self._session_factory() as session:
            acquired = await session.execute(
                text("SELECT pg_try_advisory_lock(:lock_id)"),
                {"lock_id": lock_id},
            )
            has_lock = bool(acquired.scalar_one())
            if not has_lock:
                await session.rollback()
                return None

            try:
                value = await operation(session)
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.execute(
                    text("SELECT pg_advisory_unlock(:lock_id)"),
                    {"lock_id": lock_id},
                )
                await session.commit()
            return value

    async def run_stale_recovery_once(self) -> int:
        async def _recover(_session: AsyncSession) -> int:
            outbox = EventOutbox(self._session_factory)
            return await outbox.requeue_stale_processing(
                older_than_seconds=self._config.outbox_stale_seconds
            )

        recovered = await self._with_advisory_lock("worker:outbox-recovery", _recover)
        return int(recovered or 0)

    async def run_finalize_once(self, *, limit: int | None = None) -> int:
        batch_limit = limit if limit is not None else self._config.finalize_limit

        async def _finalize(session: AsyncSession) -> int:
            worker = DailySimulationWorker(session)
            finalized_count = 0
            for _ in range(max(1, batch_limit)):
                run = await worker.claim_next(
                    lease_owner=self._config.worker_id,
                    lease_seconds=self._config.lease_seconds,
                )
                if run is None:
                    break
                try:
                    await worker.commit_and_finalize(run=run)
                    finalized_count += 1
                except Exception as exc:  # noqa: BLE001
                    await worker.mark_failed(
                        run=run,
                        error_code="SIM_WORKER_FAILURE",
                        error_message=str(exc),
                    )
                    self._logger.exception(
                        "worker run finalization failed",
                        extra={"run_id": str(run.id)},
                    )
            return finalized_count

        finalized = await self._with_advisory_lock("worker:run-finalization", _finalize)
        return int(finalized or 0)

    async def run_outbox_once(self, *, limit: int | None = None) -> int:
        batch_limit = limit if limit is not None else self._config.completion_limit

        async def _process(session: AsyncSession) -> int:
            worker = DailySimulationWorker(session)
            completed = await worker.process_pending_chronicle_completions(limit=batch_limit)
            if not self._config.alpha_history_layer_enabled:
                return completed
            projected = await process_pending_archive_fire_projections(
                session,
                limit=batch_limit,
                worker_id=f"{self._config.worker_id}:historical-sites",
                lease_seconds=self._config.lease_seconds,
            )
            origin_sites = await process_pending_site_origin_projections(
                session,
                limit=batch_limit,
                worker_id=f"{self._config.worker_id}:site-origins",
                lease_seconds=self._config.lease_seconds,
            )
            return completed + projected + origin_sites

        processed = await self._with_advisory_lock("worker:chronicle-completion", _process)
        return int(processed or 0)

    async def run_action_lifecycle_once(self, *, limit: int | None = None) -> int:
        batch_limit = limit if limit is not None else self._config.completion_limit

        async def _complete(session: AsyncSession) -> int:
            now = datetime.now(tz=UTC)
            repository = SQLAlchemySectActionIdempotencyRepository(session)
            due_rows = (
                (
                    await session.execute(
                        select(SectActionIdempotencyORM)
                        .where(
                            SectActionIdempotencyORM.status == "committed",
                            SectActionIdempotencyORM.expected_return_at <= now,
                        )
                        .order_by(SectActionIdempotencyORM.expected_return_at.asc())
                        .limit(batch_limit)
                    )
                )
                .scalars()
                .all()
            )
            completed = await repository.complete_due(now=now, limit=batch_limit)
            await self._record_research_evidence_for_due_rows(session, due_rows)
            if not self._config.alpha_history_layer_enabled:
                return completed
            producer = SiteOriginEventProducer(session)
            for row in due_rows:
                payload = row.response_payload or {}
                action = str(payload.get("action", ""))
                if action not in {"expedition", "split_expedition", "grouped_expedition"}:
                    continue
                resolution_event_id = row.resolution_event_id or payload.get("event_id")
                if resolution_event_id is None:
                    continue
                source_event_id = uuid.UUID(str(resolution_event_id))
                site_id = uuid.uuid5(source_event_id, "verified-frontier-ruin-v1")
                profile = SiteResolutionProfile(
                    site_name="Frontier Archive Ruin",
                    danger_tier=SiteDangerTier.MORTAL,
                    primary_affinity=SectMasteryKind.SCHOLAR.value,
                    base_required_power=1.0,
                    discovered_at=row.expected_return_at,
                    artifacts=(
                        SiteArtifactProfile(
                            id=uuid.uuid5(site_id, "archive-fragment"),
                            name="Weathered Archive Fragment",
                            mastery_affinity=SectMasteryKind.SCHOLAR.value,
                            prestige_value=5.0,
                            lore_summary="A fragment recovered from a surveyed frontier archive.",
                        ),
                    ),
                    investigation_progress=100.0,
                )
                await producer.record_source_outcome(
                    family=SiteOriginFamily.DISCOVERY,
                    actor_id=row.player_id,
                    sect_id=row.sect_id,
                    idempotency_key=f"sect-action:{row.id}",
                    subject_id=source_event_id,
                    region_id=uuid.uuid5(
                        uuid.NAMESPACE_URL,
                        f"wuxia:sect-frontier-region-v1:{row.sect_id}",
                    ),
                    visibility_scope=VisibilityScope.PRIVATE,
                    public_exposure=False,
                    source_facts={
                        "verification_state": "verified",
                        "discovery_kind": "expedition_survey",
                        "site_state": "ruined",
                        "action_event_id": str(source_event_id),
                        "resolution_profile": profile.to_payload(),
                    },
                    occurred_at=row.expected_return_at,
                )
            return completed

        completed = await self._with_advisory_lock("worker:action-lifecycle", _complete)
        return int(completed or 0)

    async def run_treaty_lifecycle_once(self, *, limit: int | None = None) -> int:
        batch_limit = limit if limit is not None else self._config.completion_limit

        async def _fulfill(session: AsyncSession) -> int:
            return await fulfill_due_treaties(session, now=datetime.now(tz=UTC), limit=batch_limit)

        completed = await self._with_advisory_lock("worker:treaty-lifecycle", _fulfill)
        return int(completed or 0)

    async def run_expedition_resolution_once(self, *, limit: int | None = None) -> int:
        if not self._config.alpha_history_layer_enabled:
            return 0
        batch_limit = limit if limit is not None else self._config.completion_limit

        async def _resolve(session: AsyncSession) -> int:
            service = ExpeditionResolutionService(session)
            return await service.resolve_pending(limit=batch_limit)

        resolved = await self._with_advisory_lock("worker:expedition-resolution", _resolve)
        return int(resolved or 0)

    @staticmethod
    async def _record_research_evidence_for_due_rows(
        session: AsyncSession,
        due_rows: list[SectActionIdempotencyORM],
    ) -> None:
        evidence_service = SectEvolutionScoringService()
        for row in due_rows:
            payload = row.response_payload if isinstance(row.response_payload, dict) else {}
            if payload.get("action") != "research" or not payload.get("acting_agent_id"):
                continue
            event_id_raw = row.resolution_event_id or payload.get("event_id")
            if not event_id_raw:
                continue
            event_id = uuid.UUID(str(event_id_raw))
            event = await session.get(EventORM, event_id)
            sect_row = await session.get(SectORM, row.sect_id, with_for_update=True)
            if event is None or sect_row is None:
                continue
            participant_rows = (
                await session.execute(
                    select(EventParticipantORM.agent_id, EventParticipantORM.role)
                    .where(EventParticipantORM.event_id == event_id)
                    .order_by(EventParticipantORM.agent_id.asc())
                )
            ).all()
            participants = [
                (agent_id, role.value if hasattr(role, "value") else str(role))
                for agent_id, role in participant_rows
            ]
            sect = _sect_from_orm(sect_row)
            updated = evidence_service.record_event_evidence(
                sect,
                event_id=event.id,
                event_type=event.event_type.value,
                context=event.context,
                participant_ids=participants,
                occurred_at=event.occurred_at,
                simulation_date=event.simulation_date,
            )
            if updated:
                _apply_sect_to_orm(sect, sect_row)

    async def run_archive_snapshot_once(
        self, *, year: int = 1, season: Season = Season.SPRING
    ) -> bool:
        """Scheduled worker job to materialize seasonal world snapshots."""

        async def _snapshot(session: AsyncSession) -> bool:
            service = ArchiveService(session)
            await service.materialize_seasonal_snapshot(year=year, season=season)
            return True

        snapshot = await self._with_advisory_lock("worker:archive-snapshot", _snapshot)
        return bool(snapshot)

    async def run_archive_snapshot_if_due(self) -> bool:
        """Materialize one snapshot when the simulation calendar reaches a 90-day boundary."""

        async def _schedule(session: AsyncSession) -> bool:
            latest_date = await session.scalar(
                select(func.max(DailySimulationRunORM.simulation_date)).where(
                    DailySimulationRunORM.status == "completed"
                )
            )
            if latest_date is None:
                return False
            simulation_day = latest_date.toordinal()
            interval = max(1, self._config.archive_snapshot_interval_days)
            if simulation_day % interval != 0:
                return False
            season_index = (simulation_day // 90) % 4
            season = (Season.SPRING, Season.SUMMER, Season.AUTUMN, Season.WINTER)[season_index]
            year = max(1, simulation_day // 360)
            service = ArchiveService(session)
            await service.materialize_seasonal_snapshot(
                simulation_day=simulation_day,
                year=year,
                season=season,
            )
            return True

        created = await self._with_advisory_lock("worker:archive-snapshot", _schedule)
        return bool(created)

    async def run_npc_decisions_once(self, *, simulation_day: int | None = None) -> int:
        """Materialize deterministic NPC decisions for rival relations once per simulation day."""
        day = simulation_day or datetime.now(tz=UTC).date().toordinal()

        async def _decide(session: AsyncSession) -> int:
            rows = (
                await session.execute(
                    select(InterSectRelationORM, RivalSectORM)
                    .join(RivalSectORM, RivalSectORM.id == InterSectRelationORM.rival_sect_id)
                    .order_by(InterSectRelationORM.id.asc())
                    .limit(self._config.npc_decision_limit)
                )
            ).all()
            created = 0
            for relation, rival in rows:
                domain_rival = RivalSect(
                    id=rival.id,
                    name=rival.name,
                    tier=rival.tier if isinstance(rival.tier, SectTier) else SectTier(rival.tier),
                    doctrine=rival.doctrine,
                    aggression=rival.aggression,
                    cunning=rival.cunning,
                    commerce=rival.commerce,
                    martial_pressure=rival.martial_pressure,
                    qi_reserve=rival.qi_reserve,
                    preferred_locale=rival.preferred_locale,
                    created_at=rival.created_at,
                )
                decision = derive_npc_daily_decision(rival_sect=domain_rival, simulation_day=day)
                event_id = uuid.uuid5(
                    uuid.NAMESPACE_URL, f"npc-decision:{rival.id}:{relation.player_sect_id}:{day}"
                )
                if await session.get(EventORM, event_id) is not None:
                    continue
                event_type = {
                    NpcDecisionKind.DIPLOMACY: (EventType.DIPLOMACY, RivalSectEventType.DIPLOMACY),
                    NpcDecisionKind.TRADE: (EventType.TRADE, RivalSectEventType.TRADE),
                    NpcDecisionKind.ESPIONAGE: (EventType.ESPIONAGE, RivalSectEventType.ESPIONAGE),
                    NpcDecisionKind.COMPETITION: (
                        EventType.COMPETITION,
                        RivalSectEventType.COMPETITION,
                    ),
                }[decision.decision_kind]
                now = datetime.now(tz=UTC)
                session.add(
                    EventORM(
                        id=event_id,
                        sect_id=relation.player_sect_id,
                        event_type=event_type[0],
                        severity=decision.pressure_score,
                        context={
                            "system": "npc_decision_cycle",
                            "npc_sect_id": str(rival.id),
                            "decision_kind": decision.decision_kind.value,
                            "simulation_day": day,
                            "signals": decision.rationale_signals,
                        },
                        occurred_at=now,
                    )
                )
                session.add(
                    RivalSectDailyEventORM(
                        id=uuid.uuid5(uuid.NAMESPACE_URL, f"npc-rival-event:{event_id}"),
                        player_sect_id=relation.player_sect_id,
                        rival_sect_id=rival.id,
                        event_type=event_type[1],
                        severity=decision.pressure_score,
                        headline=f"{rival.name} pursues {decision.decision_kind.value}",
                        summary=(
                            f"{rival.name} made a deterministic "
                            f"{decision.decision_kind.value} move in the realm cycle."
                        ),
                        payload={"simulation_day": day, "signals": decision.rationale_signals},
                        occurred_at=now,
                    )
                )
                session.add(
                    NpcSectDecisionORM(
                        id=uuid.uuid5(uuid.NAMESPACE_URL, f"npc-history-row:{event_id}"),
                        npc_sect_id=rival.id,
                        target_sect_id=relation.player_sect_id,
                        simulation_day=day,
                        decision_kind=decision.decision_kind.value,
                        pressure_score=decision.pressure_score,
                        signals=decision.rationale_signals,
                        canonical_event_id=event_id,
                        created_at=now,
                    )
                )
                relation.updated_at = now
                relation.last_contact_at = now
                if decision.decision_kind is NpcDecisionKind.ESPIONAGE:
                    relation.espionage_pressure = min(1.0, relation.espionage_pressure + 0.05)
                elif decision.decision_kind is NpcDecisionKind.COMPETITION:
                    relation.competition_focus = min(1.0, relation.competition_focus + 0.05)
                elif decision.decision_kind is NpcDecisionKind.DIPLOMACY:
                    relation.trust_score = min(100, relation.trust_score + 2)
                else:
                    relation.trade_openness = min(1.0, relation.trade_openness + 0.05)
                created += 1
            await session.flush()
            return created

        created = await self._with_advisory_lock("worker:npc-decision-cycle", _decide)
        return int(created or 0)

    async def run_once(self) -> WorkerTickResult:
        result = WorkerTickResult(timestamp=datetime.now(tz=UTC))

        try:
            result.stale_outbox_requeued = await self.run_stale_recovery_once()
        except Exception:  # noqa: BLE001
            result.failures += 1
            self._logger.exception("worker stale recovery loop failed")

        if self._config.shadow_mode:
            self._logger.info(
                "worker shadow mode tick",
                extra={
                    "stale_outbox_requeued": result.stale_outbox_requeued,
                    "failures": result.failures,
                },
            )
            await self._persist_failure_tick(result)
            return result

        try:
            finalized = await self.run_finalize_once()
            result.claimed_runs = finalized
            result.finalized_runs = finalized
        except Exception:  # noqa: BLE001
            result.failures += 1
            self._logger.exception("worker finalize loop failed")

        try:
            result.completion_items_processed = await self.run_outbox_once()
        except Exception:  # noqa: BLE001
            result.failures += 1
            self._logger.exception("worker outbox loop failed")

        try:
            result.action_lifecycles_completed = await self.run_action_lifecycle_once()
        except Exception:  # noqa: BLE001
            result.failures += 1
            self._logger.exception("worker action lifecycle loop failed")

        try:
            result.treaty_lifecycles_completed = await self.run_treaty_lifecycle_once()
        except Exception:  # noqa: BLE001
            result.failures += 1
            self._logger.exception("worker treaty lifecycle loop failed")

        try:
            result.expeditions_resolved = await self.run_expedition_resolution_once()
        except Exception:  # noqa: BLE001
            result.failures += 1
            self._logger.exception("worker expedition resolution loop failed")

        try:
            if await self.run_archive_snapshot_if_due():
                result.snapshots_generated = 1
        except Exception:  # noqa: BLE001
            result.failures += 1
            self._logger.exception("worker archive snapshot loop failed")

        try:
            await self.run_npc_decisions_once()
        except Exception:  # noqa: BLE001
            result.failures += 1
            self._logger.exception("worker NPC decision loop failed")

        await self._persist_failure_tick(result)
        return result

    async def _persist_failure_tick(self, result: WorkerTickResult) -> None:
        if result.failures <= 0:
            return
        try:
            async with self._session_factory() as session:
                session.add(
                    WorkerFailureTickORM(
                        worker_id=self._config.worker_id,
                        occurred_at=result.timestamp,
                        failure_count=result.failures,
                    )
                )
                await session.commit()
        except Exception:  # noqa: BLE001
            self._logger.exception("worker failure metric persistence failed")

    async def run_forever(self, *, stop_event: asyncio.Event) -> None:
        self._logger.info("worker plane started", extra={"worker_id": self._config.worker_id})
        while not stop_event.is_set():
            result = await self.run_once()
            if result.did_work or result.failures > 0:
                self._logger.info(
                    "worker tick",
                    extra={
                        "claimed_runs": result.claimed_runs,
                        "finalized_runs": result.finalized_runs,
                        "completion_items_processed": result.completion_items_processed,
                        "treaty_lifecycles_completed": result.treaty_lifecycles_completed,
                        "stale_outbox_requeued": result.stale_outbox_requeued,
                        "failures": result.failures,
                    },
                )
                continue

            try:
                await asyncio.wait_for(stop_event.wait(), timeout=self._config.poll_seconds)
            except TimeoutError:
                continue

        self._logger.info("worker plane stopped", extra={"worker_id": self._config.worker_id})
