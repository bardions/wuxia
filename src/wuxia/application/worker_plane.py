"""Dedicated worker execution plane for closed-alpha operations."""
from __future__ import annotations

import asyncio
import hashlib
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TypeVar

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.application.archive_service import ArchiveService
from wuxia.application.simulation_service import DailySimulationWorker
from wuxia.domain.archive.snapshot import Season
from wuxia.infrastructure.event_sourcing.outbox import EventOutbox

T = TypeVar("T")


@dataclass(slots=True)
class WorkerPlaneConfig:
    worker_id: str
    poll_seconds: float = 2.0
    lease_seconds: int = 60
    completion_limit: int = 25
    outbox_stale_seconds: int = 300
    shadow_mode: bool = False


@dataclass(slots=True)
class WorkerTickResult:
    timestamp: datetime
    claimed_runs: int = 0
    finalized_runs: int = 0
    completion_items_processed: int = 0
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

    async def run_finalize_once(self) -> bool:
        async def _finalize(session: AsyncSession) -> bool:
            worker = DailySimulationWorker(session)
            run = await worker.claim_next(
                lease_owner=self._config.worker_id,
                lease_seconds=self._config.lease_seconds,
            )
            if run is None:
                return False

            try:
                await worker.commit_and_finalize(run=run)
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
                return False
            return True

        finalized = await self._with_advisory_lock("worker:run-finalization", _finalize)
        return bool(finalized)

    async def run_outbox_once(self, *, limit: int | None = None) -> int:
        batch_limit = limit if limit is not None else self._config.completion_limit

        async def _process(session: AsyncSession) -> int:
            worker = DailySimulationWorker(session)
            return await worker.process_pending_chronicle_completions(limit=batch_limit)

        processed = await self._with_advisory_lock("worker:chronicle-completion", _process)
        return int(processed or 0)

    async def run_archive_snapshot_once(self, *, year: int = 1, season: Season = Season.SPRING) -> bool:
        """Scheduled worker job to materialize seasonal world snapshots."""
        async def _snapshot(session: AsyncSession) -> bool:
            service = ArchiveService(session)
            await service.materialize_seasonal_snapshot(year=year, season=season)
            return True

        snapshot = await self._with_advisory_lock("worker:archive-snapshot", _snapshot)
        return bool(snapshot)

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
            return result

        try:
            finalized = await self.run_finalize_once()
            if finalized:
                result.claimed_runs = 1
                result.finalized_runs = 1
        except Exception:  # noqa: BLE001
            result.failures += 1
            self._logger.exception("worker finalize loop failed")

        try:
            result.completion_items_processed = await self.run_outbox_once()
        except Exception:  # noqa: BLE001
            result.failures += 1
            self._logger.exception("worker outbox loop failed")

        return result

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
