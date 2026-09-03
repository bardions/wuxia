from datetime import date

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
    assert metrics.ai_cost_per_chronicle_usd > 0.0
