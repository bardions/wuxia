from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def _sample(
    *,
    ready_status: int = 200,
    queue_failed: int = 0,
    queue_dead_letter: int = 0,
    lag_seconds: int = 90,
    success_rate: float = 0.95,
    avg_latency: float = 400.0,
    p95_latency: float = 700.0,
    simulation_failures: int = 0,
    chronicle_attempts: int = 12,
) -> dict:
    return {
        "sampled_at": "2026-09-08T00:00:00Z",
        "ready_status": ready_status,
        "ready_body": {"status": "ok" if ready_status == 200 else "degraded"},
        "dashboard": {
            "queue_pending": 2,
            "queue_processing": 1,
            "queue_failed": queue_failed,
            "queue_dead_letter": queue_dead_letter,
            "queue_published": 12,
            "queue_oldest_pending_age_seconds": lag_seconds,
            "chronicle_attempts": chronicle_attempts,
            "chronicle_success_rate": success_rate,
            "simulation_failures": simulation_failures,
            "worker_failure_ticks": 1,
            "worker_failures": 0,
            "storyteller_fallbacks": 2,
            "storyteller_failures": 0,
            "registration_players": 10,
            "onboarding_completed_players": 8,
            "daily_runs_enqueued_players": 7,
            "action_submitted_players": 6,
            "chronicle_open_players": 5,
            "historical_sites_viewed_players": 4,
            "expeditions_submitted_players": 3,
            "expedition_results_viewed_players": 2,
            "registration_to_onboarding_rate": 0.8,
            "onboarding_to_daily_run_rate": 0.875,
            "action_to_chronicle_open_rate": 0.75,
            "site_to_expedition_rate": 0.75,
            "expedition_to_result_rate": 2 / 3,
            "avg_time_to_first_chronicle_seconds": 600.0,
            "avg_chronicle_latency_seconds": avg_latency,
            "p95_chronicle_latency_seconds": p95_latency,
            "chronicle_open_rate": 0.0,
            "notification_interaction_rate": 0.0,
            "daily_return_rate": 0.0,
            "thresholds": {
                "outbox_lag_seconds": 120,
                "outbox_failed_messages": 10,
                "outbox_dead_letter_messages": 0,
                "max_chronicle_failure_rate": 0.1,
                "max_chronicle_latency_seconds": 900.0,
                "min_chronicle_open_rate": 0.0,
                "min_notification_interaction_rate": 0.0,
                "min_daily_return_rate": 0.0,
            },
            "alerts": [],
        },
    }


def test_render_alpha_rehearsal_report_passes_when_within_thresholds(tmp_path: Path) -> None:
    sample_path = tmp_path / "samples.ndjson"
    report_path = tmp_path / "report.md"
    sample_path.write_text(
        "\n".join(json.dumps(sample) for sample in (_sample(chronicle_attempts=0), _sample()))
        + "\n",
        encoding="utf-8",
    )

    result = subprocess.run(
        [
            sys.executable,
            "scripts/render_alpha_rehearsal_report.py",
            "--samples",
            str(sample_path),
            "--report",
            str(report_path),
            "--environment",
            "staging",
            "--resource-group",
            "wuxia-staging-rg",
            "--api-app",
            "wuxia-api-staging",
            "--worker-app",
            "wuxia-worker-staging",
            "--target-user-range",
            "50-100",
            "--metric-date",
            "2026-09-08",
            "--duration-minutes",
            "15",
        ],
        cwd=Path(__file__).resolve().parents[2],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    report = report_path.read_text(encoding="utf-8")
    assert "Overall result: PASS" in report
    assert "sampled thresholds only; not Sprint 13 signoff" in report
    assert "| Chronicle activity | 12 | > 0 on metric date | PASS |" in report
    assert "Target user range: 50-100 (declared; not verified by this report)" in report
    assert "Max queue dead-letter: 0" in report
    assert "Max worker failure ticks: 1" in report
    assert "Max storyteller fallbacks: 2" in report
    assert "- Chronicles opened: 5" in report
    assert "- Expedition results viewed: 2" in report
    assert "Registration to onboarding: 80.00%" in report
    assert "Max average registration-to-first-Chronicle time: 600.00s" in report


def test_render_alpha_rehearsal_report_fails_when_thresholds_are_breached(tmp_path: Path) -> None:
    sample_path = tmp_path / "samples.ndjson"
    report_path = tmp_path / "report.md"
    sample_path.write_text(
        json.dumps(
            _sample(
                ready_status=503,
                queue_failed=11,
                queue_dead_letter=1,
                lag_seconds=180,
                success_rate=0.7,
                avg_latency=1200.0,
                p95_latency=1800.0,
                simulation_failures=2,
            )
        )
        + "\n",
        encoding="utf-8",
    )

    result = subprocess.run(
        [
            sys.executable,
            "scripts/render_alpha_rehearsal_report.py",
            "--samples",
            str(sample_path),
            "--report",
            str(report_path),
            "--environment",
            "staging",
            "--resource-group",
            "wuxia-staging-rg",
            "--api-app",
            "wuxia-api-staging",
            "--worker-app",
            "wuxia-worker-staging",
            "--target-user-range",
            "50-100",
            "--metric-date",
            "2026-09-08",
            "--duration-minutes",
            "15",
        ],
        cwd=Path(__file__).resolve().parents[2],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 1
    report = report_path.read_text(encoding="utf-8")
    assert "Overall result: FAIL" in report
    assert "Dead-letter messages" in report
    assert "Worker failures" in report


def test_render_alpha_rehearsal_report_fails_activity_gate_when_no_attempts(
    tmp_path: Path,
) -> None:
    sample_path = tmp_path / "samples.ndjson"
    report_path = tmp_path / "report.md"
    sample = _sample(success_rate=0.0, chronicle_attempts=0)
    sample["dashboard"]["alerts"] = [{"code": "CHRONICLE_FAILURE_RATE", "triggered": True}]
    sample_path.write_text(json.dumps(sample) + "\n", encoding="utf-8")

    result = subprocess.run(
        [
            sys.executable,
            "scripts/render_alpha_rehearsal_report.py",
            "--samples",
            str(sample_path),
            "--report",
            str(report_path),
            "--environment",
            "staging",
            "--resource-group",
            "wuxia-staging-rg",
            "--api-app",
            "wuxia-api-staging",
            "--worker-app",
            "wuxia-worker-staging",
            "--target-user-range",
            "50-100",
            "--metric-date",
            "2026-09-08",
            "--duration-minutes",
            "15",
        ],
        cwd=Path(__file__).resolve().parents[2],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 1, result.stderr
    report = report_path.read_text(encoding="utf-8")
    assert "Overall result: FAIL" in report
    assert "| Chronicle activity | 0 | > 0 on metric date | FAIL |" in report
    assert "| Chronicle failure rate | n/a (0 attempts) | <= 10.00% | N/A |" in report
    assert "CHRONICLE_FAILURE_RATE" not in report
