import uuid
from datetime import UTC, date, datetime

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

        if "GROUP BY player_engagement_events.event_type" in str(_query):
            return _Result(
                [
                    ("registration_completed", 5),
                    ("onboarding_completed", 4),
                    ("daily_run_enqueued", 3),
                    ("action_submitted", 2),
                    ("historical_sites_viewed", 1),
                    ("historical_expedition_submitted", 1),
                    ("historical_expedition_result_viewed", 1),
                ]
            )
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

        query_text = str(_query).lower()
        if "auth_audit_events" in query_text:
            return _Result([])
        return _Result(self._rows)

    async def scalar(self, _query):
        return 0


class _AuthAbuseMetricsSession:
    def __init__(self, rows: list[tuple[str, int]], *, unique_ip_hashes: int) -> None:
        self._rows = rows
        self._unique_ip_hashes = unique_ip_hashes

    async def execute(self, _query):
        class _Result:
            def __init__(self, rows):
                self._rows = rows

            def all(self):
                return self._rows

        return _Result(self._rows)

    async def scalar(self, _query):
        return self._unique_ip_hashes


class _OpsDashboardSession:
    def __init__(self) -> None:
        self._oldest_pending = datetime(2026, 9, 4, 10, 0, tzinfo=UTC)

    async def execute(self, query):
        class _Result:
            def __init__(self, rows):
                self._rows = rows

            def all(self):
                return self._rows

            def one(self):
                return self._rows[0]

        text_query = str(query)
        if "GROUP BY event_outbox.status" in text_query:
            return _Result(
                [
                    ("pending", 2),
                    ("processing", 1),
                    ("failed", 4),
                    ("dead_letter", 1),
                    ("published", 22),
                ]
            )
        if "percentile_cont" in text_query:
            return _Result([(1200.0, 2400.0)])
        return _Result([])

    async def scalar(self, query):
        text_query = str(query)
        if "min(event_outbox.created_at)" in text_query:
            return self._oldest_pending
        return 0


@pytest.mark.asyncio
async def test_daily_metrics_computes_kpis() -> None:
    # scalar order follows MetricsService.daily_metrics query sequence.
    session = _ScalarSession(
        [
            3,  # daily_active_sects
            4,  # runs_attempted
            3,  # runs_success
            120.0,  # qi_generated
            80.0,  # qi_spent
            14,  # events_generated
            31,  # agent_actions
            1,  # simulation_failures
            2,  # worker_failure_ticks
            3,  # worker_failures
            12,  # story_chain_throughput
            9,  # story_chain_retries
            2,  # story_chain_dead_letters
            4,  # active_players_today
            2,  # chronicle_open_players
            3,  # decision_completed_players
            1,  # return_after_consequence_players
            2,  # storyteller_fallbacks
            1,  # storyteller_failures
            1800.0,  # average time to first Chronicle
            8,  # notifications_total
            3,  # notifications_interacted
            2,  # returning_players
            4,  # yesterday_active_players
            1,  # d1_returned_players
            4,  # d1_cohort_size
            2,  # d7_returned_players
            4,  # d7_cohort_size
            5,  # sect_evolution_discoveries
            2,  # sect_evolution_drifts
            3,  # sect_evolution_composite_reveals
            6,  # npc_events_generated
        ]
    )
    service = MetricsService(session)  # type: ignore[arg-type]

    metrics = await service.daily_metrics(metric_date=date(2026, 9, 2))

    assert metrics.daily_active_sects == 3
    assert metrics.chronicle_attempts == 4
    assert metrics.chronicle_success_rate == 0.75
    assert metrics.qi_generated == 120.0
    assert metrics.qi_spent == 80.0
    assert metrics.events_generated == 14
    assert metrics.agent_actions == 31
    assert metrics.simulation_failures == 1
    assert metrics.worker_failure_ticks == 2
    assert metrics.worker_failures == 3
    assert metrics.story_chain_throughput == 12
    assert metrics.story_chain_retries == 9
    assert metrics.story_chain_dead_letters == 2
    assert metrics.chronicle_open_rate == 0.5
    assert metrics.registration_players == 5
    assert metrics.onboarding_completed_players == 4
    assert metrics.daily_runs_enqueued_players == 3
    assert metrics.action_submitted_players == 2
    assert metrics.historical_sites_viewed_players == 1
    assert metrics.expeditions_submitted_players == 1
    assert metrics.expedition_results_viewed_players == 1
    assert metrics.storyteller_fallbacks == 2
    assert metrics.storyteller_failures == 1
    assert metrics.avg_time_to_first_chronicle_seconds == 1800.0
    assert metrics.registration_to_onboarding_rate == 0.8
    assert metrics.onboarding_to_daily_run_rate == 0.75
    assert metrics.action_to_chronicle_open_rate == 1.0
    assert metrics.site_to_expedition_rate == 1.0
    assert metrics.expedition_to_result_rate == 1.0
    assert metrics.notification_interaction_rate == 0.375
    assert metrics.daily_return_rate == 0.5
    assert metrics.d1_return_rate == 0.25
    assert metrics.d7_return_rate == 0.5
    assert metrics.sect_evolution_discoveries == 5
    assert metrics.sect_evolution_drifts == 2
    assert metrics.sect_evolution_composite_reveals == 3
    assert metrics.npc_events_generated == 6
    assert metrics.ai_cost_per_chronicle_usd > 0.0


@pytest.mark.asyncio
async def test_sect_evolution_trend_returns_daily_points() -> None:
    session = _ScalarSession(
        [
            # 2026-09-02 daily metrics, scalar query order.
            3,
            4,
            3,
            120.0,
            80.0,
            14,
            31,
            1,
            0,
            0,
            12,
            9,
            2,
            4,
            2,
            3,
            1,
            0,
            0,
            8.0,
            8,
            3,
            2,
            4,
            1,
            4,
            2,
            4,
            5,
            2,
            3,
            6,
            # 2026-09-03 daily metrics, scalar query order.
            2,
            1,
            3,
            100.0,
            75.0,
            11,
            28,
            0,
            0,
            0,
            5,
            2,
            1,
            2,
            1,
            1,
            1,
            0,
            0,
            5.0,
            2,
            1,
            1,
            1,
            1,
            1,
            1,
            1,
            1,
            1,
            0,
            2,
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
                datetime(2026, 9, 4, 12, 0, tzinfo=UTC),
                {"system": "sect_evolution", "is_drift": False, "discovery_type": "composite"},
            ),
            (
                uuid.UUID("11111111-1111-1111-1111-111111111111"),
                "Azure Court",
                datetime(2026, 9, 3, 12, 0, tzinfo=UTC),
                {"system": "sect_evolution", "is_drift": False, "discovery_type": "mastery"},
            ),
            (
                uuid.UUID("22222222-2222-2222-2222-222222222222"),
                "Iron Gale Sect",
                datetime(2026, 9, 4, 10, 0, tzinfo=UTC),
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
                datetime(2026, 9, 4, 12, 0, tzinfo=UTC),
                {"system": "sect_evolution", "is_drift": False, "discovery_type": "composite"},
            ),
            (
                uuid.UUID("11111111-1111-1111-1111-111111111111"),
                "Azure Court",
                datetime(2026, 9, 3, 12, 0, tzinfo=UTC),
                {"system": "sect_evolution", "is_drift": False, "discovery_type": "mastery"},
            ),
            (
                uuid.UUID("22222222-2222-2222-2222-222222222222"),
                "Iron Gale Sect",
                datetime(2026, 9, 4, 10, 0, tzinfo=UTC),
                {"system": "sect_evolution", "is_drift": True, "discovery_type": "mastery_drift"},
            ),
            (
                uuid.UUID("33333333-3333-3333-3333-333333333333"),
                "Silent Archive",
                datetime(2026, 9, 4, 9, 0, tzinfo=UTC),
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
    assert summary.auth_abuse_counters.metric_date == date(2026, 9, 4)
    assert summary.auth_abuse_counters.total_abuse_events == 0
    assert [item.sect_name for item in summary.top_rising_sects] == [
        "Azure Court",
        "Silent Archive",
    ]
    assert [item.sect_name for item in summary.drifting_sects] == ["Iron Gale Sect"]


@pytest.mark.asyncio
async def test_auth_abuse_counters_aggregate_daily_events() -> None:
    session = _AuthAbuseMetricsSession(
        [
            ("login_failed", 7),
            ("login_locked", 2),
            ("register_rate_limited", 3),
            ("login_rate_limited", 5),
            ("refresh_rate_limited", 4),
            ("logout_rate_limited", 1),
            ("refresh_reuse_detected", 1),
        ],
        unique_ip_hashes=6,
    )
    service = MetricsService(session)  # type: ignore[arg-type]

    counters = await service.auth_abuse_counters(metric_date=date(2026, 9, 4))

    assert counters.metric_date == date(2026, 9, 4)
    assert counters.login_failed == 7
    assert counters.login_locked == 2
    assert counters.refresh_reuse_detected == 1
    assert counters.register_rate_limited == 3
    assert counters.login_rate_limited == 5
    assert counters.refresh_rate_limited == 4
    assert counters.logout_rate_limited == 1
    assert counters.total_rate_limited == 13
    assert counters.total_abuse_events == 23
    assert counters.unique_ip_hashes == 6


@pytest.mark.asyncio
async def test_operational_dashboard_emits_threshold_alerts() -> None:
    session = _OpsDashboardSession()
    service = MetricsService(session)  # type: ignore[arg-type]

    async def _daily_metrics_stub(*, metric_date: date):
        assert metric_date == date(2026, 9, 4)
        return type(
            "DailyMetrics",
            (),
            {
                "chronicle_attempts": 5,
                "chronicle_success_rate": 0.8,
                "simulation_failures": 2,
                "chronicle_open_rate": 0.1,
                "chronicle_open_players": 4,
                "notification_interaction_rate": 0.1,
                "decision_completed_players": 7,
                "return_after_consequence_players": 3,
                "registration_players": 10,
                "onboarding_completed_players": 8,
                "daily_runs_enqueued_players": 6,
                "action_submitted_players": 5,
                "historical_sites_viewed_players": 4,
                "expeditions_submitted_players": 3,
                "expedition_results_viewed_players": 2,
                "storyteller_fallbacks": 1,
                "storyteller_failures": 1,
                "worker_failure_ticks": 2,
                "worker_failures": 3,
                "registration_to_onboarding_rate": 0.8,
                "onboarding_to_daily_run_rate": 0.75,
                "action_to_chronicle_open_rate": 0.8,
                "site_to_expedition_rate": 0.75,
                "expedition_to_result_rate": 0.67,
                "avg_time_to_first_chronicle_seconds": 720.0,
                "daily_return_rate": 0.05,
                "d1_return_rate": 0.04,
                "d7_return_rate": 0.02,
                "npc_events_generated": 1,
            },
        )()

    service.daily_metrics = _daily_metrics_stub  # type: ignore[method-assign]
    dashboard = await service.operational_dashboard(
        metric_date=date(2026, 9, 4),
        outbox_lag_seconds=60,
        outbox_failed_messages=3,
        outbox_dead_letter_messages=0,
        max_chronicle_failure_rate=0.1,
        max_chronicle_latency_seconds=900.0,
        min_chronicle_open_rate=0.2,
        min_notification_interaction_rate=0.2,
        min_daily_return_rate=0.2,
        min_d1_return_rate=0.15,
        min_d7_return_rate=0.08,
    )

    assert dashboard.queue_pending == 2
    assert dashboard.chronicle_attempts == 5
    assert dashboard.queue_failed == 4
    assert dashboard.queue_dead_letter == 1
    assert dashboard.avg_chronicle_latency_seconds == 1200.0
    assert dashboard.p95_chronicle_latency_seconds == 2400.0
    assert dashboard.npc_events_generated == 1
    assert any(alert.code == "OUTBOX_LAG" and alert.triggered for alert in dashboard.alerts)
    assert any(
        alert.code == "OUTBOX_FAILED_GROWTH" and alert.triggered for alert in dashboard.alerts
    )
    assert any(alert.code == "OUTBOX_DEAD_LETTER" and alert.triggered for alert in dashboard.alerts)
    assert any(
        alert.code == "CHRONICLE_FAILURE_RATE" and alert.triggered for alert in dashboard.alerts
    )
    assert any(alert.code == "CHRONICLE_LATENCY" and alert.triggered for alert in dashboard.alerts)
    assert any(
        alert.code == "CHRONICLE_OPEN_RATE" and alert.triggered for alert in dashboard.alerts
    )
    assert any(alert.code == "D1_RETURN_RATE" and alert.triggered for alert in dashboard.alerts)
    assert any(alert.code == "D7_RETURN_RATE" and alert.triggered for alert in dashboard.alerts)


@pytest.mark.asyncio
async def test_operational_dashboard_ignores_chronicle_failure_alert_when_no_attempts() -> None:
    session = _OpsDashboardSession()
    service = MetricsService(session)  # type: ignore[arg-type]

    async def _daily_metrics_stub(*, metric_date: date):
        assert metric_date == date(2026, 9, 4)
        return type(
            "DailyMetrics",
            (),
            {
                "chronicle_attempts": 0,
                "chronicle_success_rate": 0.0,
                "simulation_failures": 0,
                "chronicle_open_rate": 0.0,
                "chronicle_open_players": 0,
                "notification_interaction_rate": 0.0,
                "decision_completed_players": 0,
                "return_after_consequence_players": 0,
                "registration_players": 0,
                "onboarding_completed_players": 0,
                "daily_runs_enqueued_players": 0,
                "action_submitted_players": 0,
                "historical_sites_viewed_players": 0,
                "expeditions_submitted_players": 0,
                "expedition_results_viewed_players": 0,
                "storyteller_fallbacks": 0,
                "storyteller_failures": 0,
                "worker_failure_ticks": 0,
                "worker_failures": 0,
                "registration_to_onboarding_rate": 0.0,
                "onboarding_to_daily_run_rate": 0.0,
                "action_to_chronicle_open_rate": 0.0,
                "site_to_expedition_rate": 0.0,
                "expedition_to_result_rate": 0.0,
                "avg_time_to_first_chronicle_seconds": 0.0,
                "daily_return_rate": 0.0,
                "d1_return_rate": 0.0,
                "d7_return_rate": 0.0,
                "npc_events_generated": 0,
            },
        )()

    service.daily_metrics = _daily_metrics_stub  # type: ignore[method-assign]
    dashboard = await service.operational_dashboard(
        metric_date=date(2026, 9, 4),
        outbox_lag_seconds=60,
        outbox_failed_messages=3,
        outbox_dead_letter_messages=0,
        max_chronicle_failure_rate=0.1,
        max_chronicle_latency_seconds=900.0,
        min_chronicle_open_rate=0.0,
        min_notification_interaction_rate=0.0,
        min_daily_return_rate=0.0,
    )

    failure_alert = next(
        alert for alert in dashboard.alerts if alert.code == "CHRONICLE_FAILURE_RATE"
    )
    assert dashboard.chronicle_attempts == 0
    assert failure_alert.triggered is False
    assert failure_alert.value == 0.0
