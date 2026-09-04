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
            type("Point", (), {"metric_date": date(2026, 9, 2), "discoveries": 3, "drifts": 1, "composite_reveals": 2})(),
            type("Point", (), {"metric_date": date(2026, 9, 3), "discoveries": 1, "drifts": 0, "composite_reveals": 1})(),
            type("Point", (), {"metric_date": date(2026, 9, 4), "discoveries": 0, "drifts": 2, "composite_reveals": 0})(),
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

    async def sect_evolution_dashboard_summary(self, *, start_date: date, end_date: date, limit: int):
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
                "top_rising_sects": self.sect_evolution_by_sect(start_date=start_date, end_date=end_date, limit=10).__await__().__next__() if False else [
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
            response = await client.get("/api/v1/admin/events/metrics/sect-evolution-trend?start_date=2026-09-02&end_date=2026-09-04")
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
            response = await client.get("/api/v1/admin/events/metrics/sect-evolution-trend?start_date=2026-09-05&end_date=2026-09-04")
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
            response = await client.get("/api/v1/admin/events/metrics/sect-evolution-by-sect?start_date=2026-09-02&end_date=2026-09-04&limit=10")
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
            response = await client.get("/api/v1/admin/events/metrics/sect-evolution-dashboard?start_date=2026-09-02&end_date=2026-09-04&limit=2")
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
async def test_admin_auth_abuse_metrics_endpoint_returns_counters() -> None:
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
            response = await client.get("/api/v1/admin/events/metrics/auth-abuse?metric_date=2026-09-04")
        assert response.status_code == 200
        body = response.json()
        assert body["metric_date"] == "2026-09-04"
        assert body["login_failed"] == 7
        assert body["login_locked"] == 2
        assert body["total_rate_limited"] == 13
        assert body["unique_ip_hashes"] == 6
    finally:
        app.dependency_overrides.clear()