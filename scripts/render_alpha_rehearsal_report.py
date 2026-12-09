#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class GateResult:
    label: str
    observed: str
    threshold: str
    passed: bool | None


@dataclass(slots=True)
class Summary:
    sample_count: int
    ready_failures: int
    max_queue_pending: int
    max_queue_failed: int
    max_queue_dead_letter: int
    max_queue_oldest_pending_age_seconds: int
    min_chronicle_attempts: int
    had_any_chronicle_attempts: bool
    min_chronicle_success_rate: float
    max_avg_chronicle_latency_seconds: float
    max_p95_chronicle_latency_seconds: float
    max_simulation_failures: int
    max_worker_failure_ticks: int
    max_worker_failures: int
    max_storyteller_fallbacks: int
    max_storyteller_failures: int
    funnel_peaks: dict[str, int]
    min_funnel_conversion_rates: dict[str, float]
    max_time_to_first_chronicle_seconds: float
    triggered_alert_counts: dict[str, int]
    thresholds: dict[str, float]


def _load_samples(path: Path) -> list[dict]:
    samples: list[dict] = []
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        samples.append(json.loads(line))
    if not samples:
        raise ValueError(f"No samples found in {path}")
    return samples


def _summarize(
    samples: list[dict],
    *,
    p95_threshold_seconds: float,
    max_simulation_failures: int,
    max_worker_failures_threshold: int,
    max_storyteller_failures_threshold: int,
) -> tuple[Summary, list[GateResult]]:
    max_queue_pending = 0
    max_queue_failed = 0
    max_queue_dead_letter = 0
    max_queue_oldest_pending_age_seconds = 0
    min_chronicle_attempts = 0
    had_any_chronicle_attempts = False
    min_chronicle_success_rate = 1.0
    max_avg_chronicle_latency_seconds = 0.0
    max_p95_chronicle_latency_seconds = 0.0
    max_sim_failures = 0
    max_worker_failure_ticks = 0
    max_worker_failures = 0
    max_storyteller_fallbacks = 0
    max_storyteller_failures = 0
    funnel_peaks = {
        key: 0
        for key in (
            "registration_players",
            "onboarding_completed_players",
            "daily_runs_enqueued_players",
            "action_submitted_players",
            "chronicle_open_players",
            "chronicle_open_players",
            "historical_sites_viewed_players",
            "expeditions_submitted_players",
            "expedition_results_viewed_players",
        )
    }
    conversion_keys = (
        "registration_to_onboarding_rate",
        "onboarding_to_daily_run_rate",
        "action_to_chronicle_open_rate",
        "site_to_expedition_rate",
        "expedition_to_result_rate",
    )
    min_funnel_conversion_rates: dict[str, float] = {}
    max_time_to_first_chronicle_seconds = 0.0
    ready_failures = 0
    triggered_alert_counts: dict[str, int] = {}
    thresholds: dict[str, float] | None = None

    for sample in samples:
        dashboard = sample["dashboard"]
        ready_status = int(sample.get("ready_status", 0))
        if ready_status != 200:
            ready_failures += 1

        max_queue_pending = max(max_queue_pending, int(dashboard.get("queue_pending", 0)))
        max_queue_failed = max(max_queue_failed, int(dashboard.get("queue_failed", 0)))
        max_queue_dead_letter = max(
            max_queue_dead_letter, int(dashboard.get("queue_dead_letter", 0))
        )
        max_queue_oldest_pending_age_seconds = max(
            max_queue_oldest_pending_age_seconds,
            int(dashboard.get("queue_oldest_pending_age_seconds", 0)),
        )
        chronicle_attempts = int(dashboard.get("chronicle_attempts", 0))
        if chronicle_attempts > 0:
            had_any_chronicle_attempts = True
            min_chronicle_attempts = (
                chronicle_attempts
                if min_chronicle_attempts == 0
                else min(min_chronicle_attempts, chronicle_attempts)
            )
            min_chronicle_success_rate = min(
                min_chronicle_success_rate,
                float(dashboard.get("chronicle_success_rate", 0.0)),
            )
        max_avg_chronicle_latency_seconds = max(
            max_avg_chronicle_latency_seconds,
            float(dashboard.get("avg_chronicle_latency_seconds", 0.0)),
        )
        max_p95_chronicle_latency_seconds = max(
            max_p95_chronicle_latency_seconds,
            float(dashboard.get("p95_chronicle_latency_seconds", 0.0)),
        )
        max_sim_failures = max(max_sim_failures, int(dashboard.get("simulation_failures", 0)))
        max_worker_failure_ticks = max(
            max_worker_failure_ticks,
            int(dashboard.get("worker_failure_ticks", 0)),
        )
        max_worker_failures = max(max_worker_failures, int(dashboard.get("worker_failures", 0)))
        max_storyteller_fallbacks = max(
            max_storyteller_fallbacks,
            int(dashboard.get("storyteller_fallbacks", 0)),
        )
        max_storyteller_failures = max(
            max_storyteller_failures,
            int(dashboard.get("storyteller_failures", 0)),
        )
        for key in funnel_peaks:
            funnel_peaks[key] = max(funnel_peaks[key], int(dashboard.get(key, 0)))
        for key in conversion_keys:
            value = float(dashboard.get(key, 0.0))
            min_funnel_conversion_rates[key] = (
                min(min_funnel_conversion_rates[key], value)
                if key in min_funnel_conversion_rates
                else value
            )
        max_time_to_first_chronicle_seconds = max(
            max_time_to_first_chronicle_seconds,
            float(dashboard.get("avg_time_to_first_chronicle_seconds", 0.0)),
        )

        if thresholds is None:
            first_thresholds = dashboard.get("thresholds", {})
            thresholds = {
                "outbox_lag_seconds": float(first_thresholds.get("outbox_lag_seconds", 0.0)),
                "outbox_failed_messages": float(
                    first_thresholds.get("outbox_failed_messages", 0.0)
                ),
                "outbox_dead_letter_messages": float(
                    first_thresholds.get("outbox_dead_letter_messages", 0.0)
                ),
                "max_chronicle_failure_rate": float(
                    first_thresholds.get("max_chronicle_failure_rate", 0.0)
                ),
                "max_chronicle_latency_seconds": float(
                    first_thresholds.get("max_chronicle_latency_seconds", 0.0)
                ),
                "max_chronicle_p95_latency_seconds": float(p95_threshold_seconds),
                "max_simulation_failures": float(max_simulation_failures),
                "max_worker_failures": float(max_worker_failures_threshold),
                "max_storyteller_failures": float(max_storyteller_failures_threshold),
            }

        for alert in dashboard.get("alerts", []):
            if alert.get("triggered"):
                code = str(alert.get("code", "UNKNOWN"))
                if code == "CHRONICLE_FAILURE_RATE" and chronicle_attempts == 0:
                    continue
                triggered_alert_counts[code] = triggered_alert_counts.get(code, 0) + 1

    assert thresholds is not None

    results = [
        GateResult(
            label="Readiness responses",
            observed=f"{ready_failures} non-200 samples",
            threshold="0 non-200 samples",
            passed=ready_failures == 0,
        ),
        GateResult(
            label="Outbox lag",
            observed=f"{max_queue_oldest_pending_age_seconds}s",
            threshold=f"<= {int(thresholds['outbox_lag_seconds'])}s",
            passed=max_queue_oldest_pending_age_seconds <= thresholds["outbox_lag_seconds"],
        ),
        GateResult(
            label="Failed outbox messages",
            observed=str(max_queue_failed),
            threshold=f"<= {int(thresholds['outbox_failed_messages'])}",
            passed=max_queue_failed <= thresholds["outbox_failed_messages"],
        ),
        GateResult(
            label="Dead-letter messages",
            observed=str(max_queue_dead_letter),
            threshold=f"<= {int(thresholds['outbox_dead_letter_messages'])}",
            passed=max_queue_dead_letter <= thresholds["outbox_dead_letter_messages"],
        ),
        GateResult(
            label="Chronicle activity",
            observed=str(min_chronicle_attempts),
            threshold="> 0 on metric date",
            passed=had_any_chronicle_attempts,
        ),
        GateResult(
            label="Chronicle failure rate",
            observed=(
                f"{(1.0 - min_chronicle_success_rate):.2%}"
                if had_any_chronicle_attempts
                else "n/a (0 attempts)"
            ),
            threshold=f"<= {thresholds['max_chronicle_failure_rate']:.2%}",
            passed=(
                (1.0 - min_chronicle_success_rate) <= thresholds["max_chronicle_failure_rate"]
                if had_any_chronicle_attempts
                else None
            ),
        ),
        GateResult(
            label="Average chronicle latency",
            observed=f"{max_avg_chronicle_latency_seconds:.2f}s",
            threshold=f"<= {thresholds['max_chronicle_latency_seconds']:.2f}s",
            passed=max_avg_chronicle_latency_seconds <= thresholds["max_chronicle_latency_seconds"],
        ),
        GateResult(
            label="P95 chronicle latency",
            observed=f"{max_p95_chronicle_latency_seconds:.2f}s",
            threshold=f"<= {thresholds['max_chronicle_p95_latency_seconds']:.2f}s",
            passed=max_p95_chronicle_latency_seconds
            <= thresholds["max_chronicle_p95_latency_seconds"],
        ),
        GateResult(
            label="Simulation failures",
            observed=str(max_sim_failures),
            threshold=f"<= {int(thresholds['max_simulation_failures'])}",
            passed=max_sim_failures <= thresholds["max_simulation_failures"],
        ),
        GateResult(
            label="Worker failures",
            observed=str(max_worker_failures),
            threshold=f"<= {int(thresholds['max_worker_failures'])}",
            passed=max_worker_failures <= thresholds["max_worker_failures"],
        ),
        GateResult(
            label="Storyteller failures",
            observed=str(max_storyteller_failures),
            threshold=f"<= {int(thresholds['max_storyteller_failures'])}",
            passed=max_storyteller_failures <= thresholds["max_storyteller_failures"],
        ),
    ]

    return Summary(
        sample_count=len(samples),
        ready_failures=ready_failures,
        max_queue_pending=max_queue_pending,
        max_queue_failed=max_queue_failed,
        max_queue_dead_letter=max_queue_dead_letter,
        max_queue_oldest_pending_age_seconds=max_queue_oldest_pending_age_seconds,
        min_chronicle_attempts=min_chronicle_attempts,
        had_any_chronicle_attempts=had_any_chronicle_attempts,
        min_chronicle_success_rate=min_chronicle_success_rate,
        max_avg_chronicle_latency_seconds=max_avg_chronicle_latency_seconds,
        max_p95_chronicle_latency_seconds=max_p95_chronicle_latency_seconds,
        max_simulation_failures=max_sim_failures,
        max_worker_failure_ticks=max_worker_failure_ticks,
        max_worker_failures=max_worker_failures,
        max_storyteller_fallbacks=max_storyteller_fallbacks,
        max_storyteller_failures=max_storyteller_failures,
        funnel_peaks=funnel_peaks,
        min_funnel_conversion_rates=min_funnel_conversion_rates,
        max_time_to_first_chronicle_seconds=max_time_to_first_chronicle_seconds,
        triggered_alert_counts=triggered_alert_counts,
        thresholds=thresholds,
    ), results


def _render_markdown(
    *,
    environment: str,
    resource_group: str,
    api_app: str,
    worker_app: str,
    target_user_range: str,
    metric_date: str,
    duration_minutes: int,
    summary: Summary,
    results: list[GateResult],
) -> str:
    overall_passed = all(result.passed is not False for result in results)
    lines = [
        f"# Alpha Rehearsal Threshold Report ({environment})",
        "",
        f"- Overall result: {'PASS' if overall_passed else 'FAIL'}",
        "- Scope: sampled thresholds only; not Sprint 13 signoff",
        f"- Target user range: {target_user_range} (declared; not verified by this report)",
        f"- Resource group: {resource_group}",
        f"- API app: {api_app}",
        f"- Worker app: {worker_app}",
        f"- Metric date: {metric_date}",
        f"- Rehearsal duration: {duration_minutes} minutes",
        f"- Samples collected: {summary.sample_count}",
        "",
        "## Gate Results",
        "",
        "| Check | Observed | Threshold | Result |",
        "|---|---:|---:|---|",
    ]
    for result in results:
        status = "N/A" if result.passed is None else "PASS" if result.passed else "FAIL"
        lines.append(
            f"| {result.label} | {result.observed} | {result.threshold} | {status} |"
        )

    lines.extend(
        [
            "",
            "## Observed Peaks",
            "",
            f"- Max queue pending: {summary.max_queue_pending}",
            f"- Max queue failed: {summary.max_queue_failed}",
            f"- Max queue dead-letter: {summary.max_queue_dead_letter}",
            f"- Max oldest pending age: {summary.max_queue_oldest_pending_age_seconds}s",
            (
                f"- Min chronicle success rate: {summary.min_chronicle_success_rate:.2%}"
                if summary.had_any_chronicle_attempts
                else "- Min chronicle success rate: n/a (0 attempts)"
            ),
            f"- Max average chronicle latency: {summary.max_avg_chronicle_latency_seconds:.2f}s",
            f"- Max p95 chronicle latency: {summary.max_p95_chronicle_latency_seconds:.2f}s",
            f"- Max simulation failures: {summary.max_simulation_failures}",
            f"- Max worker failure ticks: {summary.max_worker_failure_ticks}",
            f"- Max worker failures: {summary.max_worker_failures}",
            f"- Max storyteller fallbacks: {summary.max_storyteller_fallbacks}",
            f"- Max storyteller failures: {summary.max_storyteller_failures}",
            "",
            "## Alpha Funnel Peaks",
            "",
            f"- Registrations: {summary.funnel_peaks['registration_players']}",
            f"- Onboarding completions: {summary.funnel_peaks['onboarding_completed_players']}",
            f"- Daily runs enqueued: {summary.funnel_peaks['daily_runs_enqueued_players']}",
            f"- Sect actions submitted: {summary.funnel_peaks['action_submitted_players']}",
            f"- Chronicles opened: {summary.funnel_peaks['chronicle_open_players']}",
            f"- Historical sites viewed: {summary.funnel_peaks['historical_sites_viewed_players']}",
            f"- Expeditions submitted: {summary.funnel_peaks['expeditions_submitted_players']}",
            (
                f"- Expedition results viewed: "
                f"{summary.funnel_peaks['expedition_results_viewed_players']}"
            ),
            (
                f"- Max average registration-to-first-Chronicle time: "
                f"{summary.max_time_to_first_chronicle_seconds:.2f}s"
            ),
            "",
            "## Lowest Same-Day Funnel Conversion Rates",
            "",
            *[
                f"- {label}: {summary.min_funnel_conversion_rates.get(key, 0.0):.2%}"
                for key, label in (
                    ("registration_to_onboarding_rate", "Registration to onboarding"),
                    ("onboarding_to_daily_run_rate", "Onboarding to daily run"),
                    ("action_to_chronicle_open_rate", "Action to Chronicle open"),
                    ("site_to_expedition_rate", "Site view to expedition"),
                    ("expedition_to_result_rate", "Expedition to result view"),
                )
            ],
            "",
            "## Triggered Alerts",
            "",
        ]
    )

    if summary.triggered_alert_counts:
        for code, count in sorted(summary.triggered_alert_counts.items()):
            lines.append(f"- {code}: {count} sample(s)")
    else:
        lines.append("- None")

    lines.extend(
        [
            "",
            "## Recommendation",
            "",
            (
                (
                    "- Sampled thresholds passed. Separately verify the cohort, work completed, "
                    "queue drain, recovery, deployed revision, and approvals before signoff. "
                    "Metric-date attempts may precede the sampling window."
                )
                if overall_passed
                else (
                    "- Sampled thresholds failed. Investigate the failed checks before "
                    "widening alpha exposure."
                )
            ),
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Render an alpha rehearsal threshold report from sampled operational-dashboard output."
        )
    )
    parser.add_argument("--samples", required=True)
    parser.add_argument("--report", required=True)
    parser.add_argument("--environment", required=True)
    parser.add_argument("--resource-group", required=True)
    parser.add_argument("--api-app", required=True)
    parser.add_argument("--worker-app", required=True)
    parser.add_argument("--target-user-range", required=True)
    parser.add_argument("--metric-date", required=True)
    parser.add_argument("--duration-minutes", type=int, required=True)
    parser.add_argument("--p95-threshold-seconds", type=float, default=1200.0)
    parser.add_argument("--max-simulation-failures", type=int, default=0)
    parser.add_argument("--max-worker-failures", type=int, default=0)
    parser.add_argument("--max-storyteller-failures", type=int, default=0)
    args = parser.parse_args()

    samples = _load_samples(Path(args.samples))
    summary, results = _summarize(
        samples,
        p95_threshold_seconds=args.p95_threshold_seconds,
        max_simulation_failures=args.max_simulation_failures,
        max_worker_failures_threshold=args.max_worker_failures,
        max_storyteller_failures_threshold=args.max_storyteller_failures,
    )
    report = _render_markdown(
        environment=args.environment,
        resource_group=args.resource_group,
        api_app=args.api_app,
        worker_app=args.worker_app,
        target_user_range=args.target_user_range,
        metric_date=args.metric_date,
        duration_minutes=args.duration_minutes,
        summary=summary,
        results=results,
    )
    report_path = Path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report, encoding="utf-8")

    return 0 if all(result.passed is not False for result in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
