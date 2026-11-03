"""Worker process entrypoint for closed-alpha execution plane."""

from __future__ import annotations

import asyncio
import signal

from wuxia.application.worker_plane import WorkerPlane, WorkerPlaneConfig
from wuxia.core.config import settings
from wuxia.core.logging import configure_logging
from wuxia.infrastructure.database.session import AsyncSessionLocal


def _build_config() -> WorkerPlaneConfig:
    return WorkerPlaneConfig(
        worker_id=settings.worker_instance_id,
        poll_seconds=settings.worker_poll_seconds,
        lease_seconds=settings.worker_lease_seconds,
        completion_limit=settings.worker_completion_limit,
        finalize_limit=settings.worker_finalize_limit,
        npc_decision_limit=settings.worker_npc_decision_limit,
        outbox_stale_seconds=settings.worker_outbox_stale_seconds,
        shadow_mode=settings.worker_shadow_mode,
        archive_snapshot_interval_days=settings.archive_snapshot_interval_days,
        alpha_history_layer_enabled=settings.alpha_history_layer_enabled,
    )


async def run_worker() -> None:
    configure_logging()
    stop_event = asyncio.Event()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, stop_event.set)

    plane = WorkerPlane(AsyncSessionLocal, _build_config())
    await plane.run_forever(stop_event=stop_event)


def main() -> None:
    asyncio.run(run_worker())


if __name__ == "__main__":
    main()
