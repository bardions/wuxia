---
name: project-health-review
description: "Use when the user asks for a principal-level current-state review of the project, including technical debt, security, reliability, scalability, deployment, data consistency, narrative, product, retention, and monetization risk."
---

# Project Health Review Skill

Use this skill when the task is to assess the current state of an existing Chronicles of the Unknown project from a principal-level review perspective.

## When to use
- review the current project state
- identify alpha or beta blockers
- assess technical debt and delivery risk
- evaluate security, reliability, scalability, deployment, and data consistency
- review narrative system safety and determinism
- surface product, retention, and monetization blockers

## Required behavior
1. Assume the project already exists; do not redesign from scratch.
2. Read the repository evidence before making conclusions.
3. Prioritize the highest-risk next steps first.
4. Separate severity from priority and from estimated effort.
5. Include business impact and technical impact for each issue.
6. Keep the review actionable for immediate execution.
7. Use a token-budget workflow: search first, then read only evidence-bearing files.
8. Expand evidence in rounds of at most 3 additional files unless escalation is justified.
9. If uncertainty remains, report unknowns with exact commands instead of speculative claims.

## Validation checklist
- Does the review identify the highest-risk issues first?
- Does it distinguish Alpha blockers from Beta blockers?
- Does it provide severity, impact, fix, effort, and priority order for every issue?
- Does it stay grounded in the current repository state?
- Does it avoid proposing a redesign from scratch?

## Current repo status snapshot (2026-09-09)
- The backend core safety model remains green for the target path: idempotent sect actions, request-hash conflict checks, and Postgres-backed replay protection are in place and validated by focused tests.
- The frontend type and mutation contract checks are green in the project Node environment, and the main security hardening work for logout and same-origin CSRF handling is complete.
- The production build still requires correct environment wiring, especially `FASTAPI_INTERNAL_URL`, so the release gate remains an environment correctness issue rather than a code defect.
- The project is now in a controlled alpha-stabilization phase: the risk is operational readiness, daily-loop clarity, and launch-proof metrics, not core backend logic.
- This sprint’s theme is "Make the world feel alive, then prove it." The scope stays narrow: story-first dashboard work, onboarding, rehearsal reporting, operational reliability tuning, retention telemetry, and admin/security boundary validation.

## Output expectations
1. Executive Summary
2. Strengths
3. Weaknesses
4. Blockers for Alpha
5. Blockers for Beta
6. Recommended Roadmap
7. Go / No-Go Recommendation

## Priority defaults
- P0: auth, replay safety, deployment gating, environment correctness, and any issue preventing a reliable closed-alpha path
- P1: UX, telemetry, broad route coverage, and quality improvements that raise confidence without blocking launch
- P2: cleanup, deprecation removal, and maintenance work after the launch gate is stable

For each issue, provide:
- Severity
- Business impact
- Technical impact
- Recommended fix
- Estimated effort
- Priority order

## Guardrails
- No speculative architecture overhaul.
- No gameplay authorship.
- No unsupported claims about the current codebase.
- No omission of risk ranking.
- No whole-repo context dumps in final output; provide concise, evidence-linked findings.
