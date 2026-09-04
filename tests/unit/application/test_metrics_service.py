from datetime import date, datetime, timezone
import uuid

import pytest

from wuxia.application.metrics_service import MetricsService


class _ScalarSession:
    def __init__(self, values: list[object]) -> None:
        self._values = list(values)

    async def scalar(self, _query):
        if not self._values:
            return 0
        return self._values.pop(0)

    async def execute(self, _query):
        class _Result:
            def __init__(self, rows):
                self._rows = rows

            def all(self):
                return self._rows

        # prompt_tokens, completion_tokens rows
        return _Result([(1000, 500), (500, 500)])


class _SectTrendSession:
    def __init__(self, rows: list[tuple[object, object, object, object]]) -> None:
        self._rows = rows

    async def execute(self, _query):
        class _Result:
            def __init__(self, rows):
                self._rows = rows

            def all(self):
                return self._rows

        return _Result(self._rows)


@pytest.mark.asyncio
async def test_daily_metrics_computes_kpis() -> None:
    # scalar order follows MetricsService.daily_metrics query sequence.
    session = _ScalarSession(
        [
            3,    # daily_active_sects
            4,    # runs_attempted
            3,    # runs_success
            120.0,  # qi_generated
            80.0,   # qi_spent
            14,   # events_generated
            31,   # agent_actions
            1,    # simulation_failures
            12,   # story_chain_throughput
            9,    # story_chain_retries
            2,    # story_chain_dead_letters
            5,    # sect_evolution_discoveries
            2,    # sect_evolution_drifts
            3,    # sect_evolution_composite_reveals
        ]
    )
    service = MetricsService(session)  # type: ignore[arg-type]

    metrics = await service.daily_metrics(metric_date=date(2026, 9, 2))

    assert metrics.daily_active_sects == 3
    assert metrics.chronicle_success_rate == 0.75
    assert metrics.qi_generated == 120.0
    assert metrics.qi_spent == 80.0
    assert metrics.events_generated == 14
    assert metrics.agent_actions == 31
    assert metrics.simulation_failures == 1
    assert metrics.story_chain_throughput == 12
    assert metrics.story_chain_retries == 9
    assert metrics.story_chain_dead_letters == 2
    assert metrics.sect_evolution_discoveries == 5
    assert metrics.sect_evolution_drifts == 2
    assert metrics.sect_evolution_composite_reveals == 3
    assert metrics.ai_cost_per_chronicle_usd > 0.0


@pytest.mark.asyncio
async def test_sect_evolution_trend_returns_daily_points() -> None:
    session = _ScalarSession(
        [
            3, 4, 3, 120.0, 80.0, 14, 31, 1, 12, 9, 2, 5, 2, 3,
            2, 2, 2, 100.0, 75.0, 11, 28, 0, 8, 4, 1, 1, 1, 0,
        ]
    )
    service = MetricsService(session)  # type: ignore[arg-type]

    points = await service.sect_evolution_trend(
        start_date=date(2026, 9, 2),
        end_date=date(2026, 9, 3),
    )

    assert len(points) == 2
    assert points[0].metric_date == date(2026, 9, 2)
    assert points[0].discoveries == 5
    assert points[0].drifts == 2
    assert points[0].composite_reveals == 3
    assert points[1].metric_date == date(2026, 9, 3)
    assert points[1].discoveries == 1
    assert points[1].drifts == 1
    assert points[1].composite_reveals == 0


@pytest.mark.asyncio
async def test_sect_evolution_by_sect_aggregates_and_sorts_summaries() -> None:
    session = _SectTrendSession(
        [
            (
                uuid.UUID("11111111-1111-1111-1111-111111111111"),
                "Azure Court",
                datetime(2026, 9, 4, 12, 0, tzinfo=timezone.utc),
                {"system": "sect_evolution", "is_drift": False, "discovery_type": "composite"},
            ),
            (
                uuid.UUID("11111111-1111-1111-1111-111111111111"),
                "Azure Court",
                datetime(2026, 9, 3, 12, 0, tzinfo=timezone.utc),
                {"system": "sect_evolution", "is_drift": False, "discovery_type": "mastery"},
            ),
            (
                uuid.UUID("22222222-2222-2222-2222-222222222222"),
                "Iron Gale Sect",
                datetime(2026, 9, 4, 10, 0, tzinfo=timezone.utc),
                {"system": "sect_evolution", "is_drift": True, "discovery_type": "mastery_drift"},
            ),
        ]
    )
    service = MetricsService(session)  # type: ignore[arg-type]

    summaries = await service.sect_evolution_by_sect(
        start_date=date(2026, 9, 2),
        end_date=date(2026, 9, 4),
        limit=10,
    )

    assert len(summaries) == 2
    assert summaries[0].sect_name == "Azure Court"
    assert summaries[0].discoveries == 2
    assert summaries[0].drifts == 0
    assert summaries[0].composite_reveals == 1
    assert summaries[0].trend_direction == "rising"
    assert summaries[1].sect_name == "Iron Gale Sect"
    assert summaries[1].drifts == 1
    assert summaries[1].trend_direction == "drifting"


@pytest.mark.asyncio
async def test_sect_evolution_dashboard_summary_ranks_rising_and_drifting_sects() -> None:
    session = _SectTrendSession(
        [
            (
                uuid.UUID("11111111-1111-1111-1111-111111111111"),
                "Azure Court",
                datetime(2026, 9, 4, 12, 0, tzinfo=timezone.utc),
                {"system": "sect_evolution", "is_drift": False, "discovery_type": "composite"},
            ),
            (
                uuid.UUID("11111111-1111-1111-1111-111111111111"),
                "Azure Court",
                datetime(2026, 9, 3, 12, 0, tzinfo=timezone.utc),
                {"system": "sect_evolution", "is_drift": False, "discovery_type": "mastery"},
            ),
            (
                uuid.UUID("22222222-2222-2222-2222-222222222222"),
                "Iron Gale Sect",
                datetime(2026, 9, 4, 10, 0, tzinfo=timezone.utc),
                {"system": "sect_evolution", "is_drift": True, "discovery_type": "mastery_drift"},
            ),
            (
                uuid.UUID("33333333-3333-3333-3333-333333333333"),
                "Silent Archive",
                datetime(2026, 9, 4, 9, 0, tzinfo=timezone.utc),
                {"system": "sect_evolution", "is_drift": False, "discovery_type": "mastery"},
            ),
        ]
    )
    service = MetricsService(session)  # type: ignore[arg-type]

    summary = await service.sect_evolution_dashboard_summary(
        start_date=date(2026, 9, 2),
        end_date=date(2026, 9, 4),
        limit=2,
    )

    assert summary.total_sects == 3
    assert summary.total_discoveries == 3
    assert summary.total_drifts == 1
    assert summary.total_composite_reveals == 1
    assert [item.sect_name for item in summary.top_rising_sects] == ["Azure Court", "Silent Archive"]
    assert [item.sect_name for item in summary.drifting_sects] == ["Iron Gale Sect"]
