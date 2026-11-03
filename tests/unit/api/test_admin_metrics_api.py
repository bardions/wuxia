from __future__ import annotations

import uuid
from datetime import date

import pytest
from httpx import ASGITransport, AsyncClient

from wuxia.api import dependencies
from wuxia.application.auth_service import Principal
from wuxia.main import app


class _MetricsServiceStub:
    async def auth_abuse_counters(self, *, metric_date: date):
        assert metric_date == date(2026, 9, 4)
        return type(
            "AuthAbuseCounters",
            (),
            {
                "metric_date": date(2026, 9, 4),
                "login_failed": 7,
                "login_locked": 2,
                "refresh_reuse_detected": 1,
                "register_rate_limited": 3,
                "login_rate_limited": 5,
                "refresh_rate_limited": 4,
                "logout_rate_limited": 1,
                "total_rate_limited": 13,
                "total_abuse_events": 23,
                "unique_ip_hashes": 6,
            },
        )()

    async def sect_evolution_trend(self, *, start_date: date, end_date: date):
        assert start_date == date(2026, 9, 2)
        assert end_date == date(2026, 9, 4)
        return [
            type(
                "Point",
                (),
                {
                    "metric_date": date(2026, 9, 2),
                    "discoveries": 3,
                    "drifts": 1,
                    "composite_reveals": 2,
                },
            )(),
            type(
                "Point",
                (),
                {
                    "metric_date": date(2026, 9, 3),
                    "discoveries": 1,
                    "drifts": 0,
                    "composite_reveals": 1,
                },
            )(),
            type(
                "Point",
                (),
                {
                    "metric_date": date(2026, 9, 4),
                    "discoveries": 0,
                    "drifts": 2,
                    "composite_reveals": 0,
                },
            )(),
        ]

    async def sect_evolution_by_sect(self, *, start_date: date, end_date: date, limit: int):
        assert start_date == date(2026, 9, 2)
        assert end_date == date(2026, 9, 4)
        assert limit == 10
        return [
            type(
                "SectSummary",
                (),
                {
                    "sect_id": "11111111-1111-1111-1111-111111111111",
                    "sect_name": "Azure Court",
                    "discoveries": 3,
                    "drifts": 1,
                    "composite_reveals": 2,
                    "latest_event_at": None,
                    "trend_direction": "rising",
                },
            )(),
            type(
                "SectSummary",
                (),
                {
                    "sect_id": "22222222-2222-2222-2222-222222222222",
                    "sect_name": "Iron Gale Sect",
                    "discoveries": 0,
                    "drifts": 2,
                    "composite_reveals": 0,
                    "latest_event_at": None,
                    "trend_direction": "drifting",
                },
            )(),
        ]

    async def sect_evolution_dashboard_summary(
        self, *, start_date: date, end_date: date, limit: int
    ):
        assert start_date == date(2026, 9, 2)
        assert end_date == date(2026, 9, 4)
        assert limit == 2
        return type(
            "DashboardSummary",
            (),
            {
                "start_date": date(2026, 9, 2),
                "end_date": date(2026, 9, 4),
                "total_sects": 2,
                "total_discoveries": 3,
                "total_drifts": 1,
                "total_composite_reveals": 2,
                "auth_abuse_counters": type(
                    "AuthAbuseCounters",
                    (),
                    {
                        "metric_date": date(2026, 9, 4),
                        "login_failed": 7,
                        "login_locked": 2,
                        "refresh_reuse_detected": 1,
                        "register_rate_limited": 3,
                        "login_rate_limited": 5,
                        "refresh_rate_limited": 4,
                        "logout_rate_limited": 1,
                        "total_rate_limited": 13,
                        "total_abuse_events": 23,
                        "unique_ip_hashes": 6,
                    },
                )(),
                "top_rising_sects": self.sect_evolution_by_sect(
                    start_date=start_date, end_date=end_date, limit=10
                )
                .__await__()
                .__next__()
                if False
                else [
                    type(
                        "SectSummary",
                        (),
                        {
                            "sect_id": "11111111-1111-1111-1111-111111111111",
                            "sect_name": "Azure Court",
                            "discoveries": 3,
                            "drifts": 1,
                            "composite_reveals": 2,
                            "latest_event_at": None,
                            "trend_direction": "rising",
                        },
                    )(),
                ],
                "drifting_sects": [
                    type(
                        "SectSummary",
                        (),
                        {
                            "sect_id": "22222222-2222-2222-2222-222222222222",
                            "sect_name": "Iron Gale Sect",
                            "discoveries": 0,
                            "drifts": 2,
                            "composite_reveals": 0,
                            "latest_event_at": None,
                            "trend_direction": "drifting",
                        },
                    )(),
                ],
            },
        )()

    async def operational_dashboard(
        self,
        *,
        metric_date: date,
        outbox_lag_seconds: int | None,
        outbox_failed_messages: int | None,
        outbox_dead_letter_messages: int | None,
        max_chronicle_failure_rate: float,
        max_chronicle_latency_seconds: float,
        min_chronicle_open_rate: float,
        min_notification_interaction_rate: float,
        min_daily_return_rate: float,
        min_d1_return_rate: float = 0.15,
        min_d7_return_rate: float = 0.08,
    ):
        assert metric_date == date(2026, 9, 4)
        assert outbox_lag_seconds == 60
        assert outbox_failed_messages == 3
        assert outbox_dead_letter_messages == 0
        assert max_chronicle_failure_rate == 0.15
        assert max_chronicle_latency_seconds == 1200
        assert min_chronicle_open_rate == 0.25
        assert min_notification_interaction_rate == 0.2
        assert min_daily_return_rate == 0.1
        return type(
            "OperationalDashboard",
            (),
            {
                "metric_date": date(2026, 9, 4),
                "queue_pending": 4,
                "queue_processing": 1,
                "queue_failed": 2,
                "queue_dead_letter": 0,
                "queue_published": 18,
                "queue_oldest_pending_age_seconds": 90,
                "chronicle_attempts": 7,
                "chronicle_success_rate": 0.88,
                "simulation_failures": 2,
                "avg_chronicle_latency_seconds": 410.5,
                "p95_chronicle_latency_seconds": 903.1,
                "chronicle_open_rate": 0.42,
                "notification_interaction_rate": 0.35,
                "daily_return_rate": 0.27,
                "d1_return_rate": 0.24,
                "d7_return_rate": 0.11,
                "decision_completed_players": 9,
                "return_after_consequence_players": 4,
                "registration_players": 12,
                "onboarding_completed_players": 10,
                "daily_runs_enqueued_players": 8,
                "action_submitted_players": 7,
                "historical_sites_viewed_players": 6,
                "expeditions_submitted_players": 5,
                "expedition_results_viewed_players": 4,
                "storyteller_fallbacks": 3,
                "storyteller_failures": 1,
                "worker_failure_ticks": 2,
                "worker_failures": 3,
                "registration_to_onboarding_rate": 0.8,
                "onboarding_to_daily_run_rate": 0.75,
                "action_to_chronicle_open_rate": 0.6,
                "site_to_expedition_rate": 0.5,
                "expedition_to_result_rate": 0.4,
                "avg_time_to_first_chronicle_seconds": 600.0,
                "npc_events_generated": 3,
                "thresholds": type(
                    "AlertThresholds",
                    (),
                    {
                        "outbox_lag_seconds": 60,
                        "outbox_failed_messages": 3,
                        "outbox_dead_letter_messages": 0,
                        "max_chronicle_failure_rate": 0.15,
                        "max_chronicle_latency_seconds": 1200.0,
                        "min_chronicle_open_rate": 0.25,
                        "min_notification_interaction_rate": 0.2,
                        "min_daily_return_rate": 0.1,
                        "min_d1_return_rate": 0.15,
                        "min_d7_return_rate": 0.08,
                    },
                )(),
                "alerts": [
                    type(
                        "OperationalAlert",
                        (),
                        {
                            "code": "OUTBOX_LAG",
                            "severity": "critical",
                            "triggered": True,
                            "value": 90.0,
                            "threshold": 60.0,
                            "message": "Oldest pending outbox age exceeds threshold.",
                        },
                    )(),
                    type(
                        "OperationalAlert",
                        (),
                        {
                            "code": "CHRONICLE_FAILURE_RATE",
                            "severity": "warning",
                            "triggered": False,
                            "value": 0.12,
                            "threshold": 0.15,
                            "message": "Chronicle failure rate exceeded threshold.",
                        },
                    )(),
                ],
            },
        )()


@pytest.mark.asyncio
async def test_admin_sect_evolution_trend_endpoint_returns_time_buckets() -> None:
    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=uuid.uuid4(),
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    def _metrics_service_override() -> _MetricsServiceStub:
        return _MetricsServiceStub()

    def _admin_guard_override() -> None:
        return None

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_metrics_service] = _metrics_service_override
    app.dependency_overrides[dependencies.require_admin] = _admin_guard_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(
                "/api/v1/admin/events/metrics/sect-evolution-trend?start_date=2026-09-02&end_date=2026-09-04"
            )
        assert response.status_code == 200
        body = response.json()
        assert len(body) == 3
        assert body[0]["metric_date"] == "2026-09-02"
        assert body[0]["discoveries"] == 3
        assert body[2]["drifts"] == 2
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_admin_sect_evolution_trend_endpoint_rejects_invalid_date_range() -> None:
    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=uuid.uuid4(),
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    def _metrics_service_override() -> _MetricsServiceStub:
        return _MetricsServiceStub()

    def _admin_guard_override() -> None:
        return None

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_metrics_service] = _metrics_service_override
    app.dependency_overrides[dependencies.require_admin] = _admin_guard_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(
                "/api/v1/admin/events/metrics/sect-evolution-trend?start_date=2026-09-05&end_date=2026-09-04"
            )
        assert response.status_code == 400
        body = response.json()
        assert body["error"]["code"] == "INVALID_DATE_RANGE"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_admin_sect_evolution_by_sect_endpoint_returns_comparison_rows() -> None:
    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=uuid.uuid4(),
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    def _metrics_service_override() -> _MetricsServiceStub:
        return _MetricsServiceStub()

    def _admin_guard_override() -> None:
        return None

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_metrics_service] = _metrics_service_override
    app.dependency_overrides[dependencies.require_admin] = _admin_guard_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(
                "/api/v1/admin/events/metrics/sect-evolution-by-sect?start_date=2026-09-02&end_date=2026-09-04&limit=10"
            )
        assert response.status_code == 200
        body = response.json()
        assert len(body) == 2
        assert body[0]["sect_name"] == "Azure Court"
        assert body[0]["trend_direction"] == "rising"
        assert body[1]["sect_name"] == "Iron Gale Sect"
        assert body[1]["trend_direction"] == "drifting"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_admin_sect_evolution_dashboard_endpoint_returns_ranked_summary() -> None:
    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=uuid.uuid4(),
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    def _metrics_service_override() -> _MetricsServiceStub:
        return _MetricsServiceStub()

    def _admin_guard_override() -> None:
        return None

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_metrics_service] = _metrics_service_override
    app.dependency_overrides[dependencies.require_admin] = _admin_guard_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(
                "/api/v1/admin/events/metrics/sect-evolution-dashboard?start_date=2026-09-02&end_date=2026-09-04&limit=2"
            )
        assert response.status_code == 200
        body = response.json()
        assert body["total_sects"] == 2
        assert body["total_discoveries"] == 3
        assert body["auth_abuse_counters"]["metric_date"] == "2026-09-04"
        assert body["auth_abuse_counters"]["total_rate_limited"] == 13
        assert body["top_rising_sects"][0]["sect_name"] == "Azure Court"
        assert body["drifting_sects"][0]["sect_name"] == "Iron Gale Sect"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_admin_operational_dashboard_endpoint_returns_threshold_alert_view() -> None:
    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=uuid.uuid4(),
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    def _metrics_service_override() -> _MetricsServiceStub:
        return _MetricsServiceStub()

    def _admin_guard_override() -> None:
        return None

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_metrics_service] = _metrics_service_override
    app.dependency_overrides[dependencies.require_admin] = _admin_guard_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(
                "/api/v1/admin/events/metrics/operational-dashboard"
                "?metric_date=2026-09-04"
                "&outbox_lag_seconds=60"
                "&outbox_failed_messages=3"
                "&outbox_dead_letter_messages=0"
                "&max_chronicle_failure_rate=0.15"
                "&max_chronicle_latency_seconds=1200"
                "&min_chronicle_open_rate=0.25"
                "&min_notification_interaction_rate=0.2"
                "&min_daily_return_rate=0.1"
            )
        assert response.status_code == 200
        body = response.json()
        assert body["queue_pending"] == 4
        assert body["chronicle_attempts"] == 7
        assert body["decision_completed_players"] == 9
        assert body["return_after_consequence_players"] == 4
        assert body["registration_players"] == 12
        assert body["onboarding_completed_players"] == 10
        assert body["daily_runs_enqueued_players"] == 8
        assert body["action_submitted_players"] == 7
        assert body["historical_sites_viewed_players"] == 6
        assert body["expeditions_submitted_players"] == 5
        assert body["expedition_results_viewed_players"] == 4
        assert body["storyteller_fallbacks"] == 3
        assert body["storyteller_failures"] == 1
        assert body["worker_failure_ticks"] == 2
        assert body["worker_failures"] == 3
        assert body["registration_to_onboarding_rate"] == 0.8
        assert body["onboarding_to_daily_run_rate"] == 0.75
        assert body["action_to_chronicle_open_rate"] == 0.6
        assert body["site_to_expedition_rate"] == 0.5
        assert body["expedition_to_result_rate"] == 0.4
        assert body["avg_time_to_first_chronicle_seconds"] == 600.0
        assert body["thresholds"]["outbox_lag_seconds"] == 60
        assert body["alerts"][0]["code"] == "OUTBOX_LAG"
        assert body["alerts"][0]["triggered"] is True
        assert body["alerts"][1]["code"] == "CHRONICLE_FAILURE_RATE"
    finally:
        app.dependency_overrides.clear()
