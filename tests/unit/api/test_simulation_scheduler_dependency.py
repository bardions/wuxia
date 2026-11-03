from __future__ import annotations

from types import SimpleNamespace

from wuxia.api.dependencies import get_simulation_scheduler
from wuxia.application.simulation_service import (
    JobSimulationScheduler,
    LegacySimulationScheduler,
    SimulationSchedulerMode,
)
from wuxia.core.config import settings


def test_get_simulation_scheduler_honors_job_mode(monkeypatch) -> None:
    monkeypatch.setattr(settings, "simulation_scheduler_mode", SimulationSchedulerMode.JOB)

    scheduler = get_simulation_scheduler(SimpleNamespace())

    assert isinstance(scheduler, JobSimulationScheduler)
    assert scheduler.mode == SimulationSchedulerMode.JOB


def test_get_simulation_scheduler_honors_legacy_mode(monkeypatch) -> None:
    monkeypatch.setattr(settings, "simulation_scheduler_mode", SimulationSchedulerMode.LEGACY)

    scheduler = get_simulation_scheduler(SimpleNamespace())

    assert isinstance(scheduler, LegacySimulationScheduler)
    assert scheduler.mode == SimulationSchedulerMode.LEGACY
