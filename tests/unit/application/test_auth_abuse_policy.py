from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone
from types import SimpleNamespace

from wuxia.application.auth_service import AuthService
from wuxia.core.config import settings


class _SessionNoop:
    pass


def test_exponential_backoff_growth_and_cap() -> None:
    base = 10
    cap = 40

    first = AuthService._compute_exponential_backoff_seconds(
        overflow_attempts=1,
        base_seconds=base,
        max_seconds=cap,
    )
    second = AuthService._compute_exponential_backoff_seconds(
        overflow_attempts=2,
        base_seconds=base,
        max_seconds=cap,
    )
    fifth = AuthService._compute_exponential_backoff_seconds(
        overflow_attempts=5,
        base_seconds=base,
        max_seconds=cap,
    )

    assert first == 10
    assert second == 20
    assert fifth == 40


def test_lockout_seconds_start_at_threshold() -> None:
    below = AuthService._compute_lockout_seconds(
        failed_attempts=settings.auth_login_lockout_threshold - 1,
    )
    at_threshold = AuthService._compute_lockout_seconds(
        failed_attempts=settings.auth_login_lockout_threshold,
    )

    assert below == 0
    assert at_threshold >= settings.auth_login_lockout_base_seconds


def test_failed_login_resets_when_outside_failure_window() -> None:
    service = AuthService(_SessionNoop())  # type: ignore[arg-type]
    old_failure = datetime.now(tz=timezone.utc) - timedelta(
        seconds=settings.auth_login_failure_window_seconds + 10,
    )
    user = SimpleNamespace(
        failed_login_attempts=4,
        last_failed_login_at=old_failure,
        lockout_until=None,
    )

    lockout_seconds = service._record_failed_login_attempt(
        user=user,  # type: ignore[arg-type]
        now=datetime.now(tz=timezone.utc),
    )

    assert user.failed_login_attempts == 1
    assert lockout_seconds == 0
