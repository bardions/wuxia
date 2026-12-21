---
name: frontend-ui-designer
description: "Design and implement mobile-first responsive interfaces, navigation shells, typography hierarchies, and new player guidance in Chronicles of the Unknown."
---

# Frontend UI/UX Designer Skill

Use this skill when designing, reviewing, or evolving frontend screens, navigation components, mobile responsiveness, or new player onboarding.

## When to use
- evolving existing frontend routes or components in `frontend/`
- refining mobile smartphone layouts (bottom nav tabs, tap targets, safe areas)
- adding or polishing new player orientation and interactive tutorial guidance
- reviewing or improving a screen that feels generic, visually flat, or inconsistent
- aligning screen typography, color palette, and visual contrast with the Living Sect design system
- debugging Next.js App Router layout issues, manifest conflicts, or CSRF origin checks
- generating or updating the external design handoff: `docs/design/figma-ai-brief.md` (keep tokens and routes in sync with `frontend/app/globals.css`)
- implementing the owner-approved Figma V2 direction: parchment primary, ink-green surfaces, restrained cinnabar, and dark alternate; migration target is November 30, 2026, staged by route with existing API/auth contracts preserved
- routing Figma tasks to the focused `figma`, `figma-use`, `figma-implement-design`, `figma-generate-design`, `figma-generate-library`, `figma-create-design-system-rules`, or `figma-code-connect-components` skill in `.github/skills/`
- preserving the Figma access boundary: a repository link does not grant canvas access, and no Figma node/file IDs may be inferred
- PWA cache rule: user-scoped data lives only in `wuxia-data-cache-v2` and is purged on logout, session expiry, and player-id change via `frontend/lib/purge-user-cache.ts`; never cache private site evidence
- Historical-site UI may read authenticated `/api/v1/sects/{sect_id}/historical-sites` and submit leader/roster/strategy plus an optional rostered `recovery_agent_id` to `/api/v1/sects/{sect_id}/historical-sites/{site_id}/expeditions`; keep both online-only and uncached. The investigator is an explicit player choice, never inferred from combat power or narrative. A 202 is a pending submission receipt, not an expedition outcome or committed discovery.
- Do not design a completed expedition-investigation screen as live until persisted site difficulty/affinity/artifact/investigation facts and reproducible agent resolver inputs exist. A route traversal may separately reach a committed result, while the enclosing expedition remains pending until its own resolver runs.

## Key Surfaces
- Shared Shell: `frontend/components/layout/app-shell.tsx`
- Onboarding Guide: `frontend/components/onboarding/new-player-guide.tsx`
- Today / Dashboard: `frontend/components/dashboard/dashboard-screen.tsx`
- Chronicle Reader: `frontend/app/chronicles/page.tsx`
- Daily Decisions: `frontend/components/decisions/daily-decisions-screen.tsx`
- Sect & Evolution: `frontend/components/sect/sect-overview-screen.tsx`, `frontend/components/sect-evolution/sect-evolution-screen.tsx`
- Disciples: `frontend/app/agents/page.tsx`, `frontend/components/agents/agent-profile-screen.tsx`
- Story Threads & Gossip: `frontend/components/story-chains/story-chain-screens.tsx`, `frontend/components/social/social-pages.tsx`
- Notifications: `frontend/components/notifications/notifications-screen.tsx`
- Settings & Operations: `frontend/app/settings/page.tsx`, `frontend/components/operations/operations-screen-fixed.tsx`

## Design & Engineering Checklist
1. **Semantic HTML**: Exactly one `<h1>` per page; use semantic `<header>`, `<main>`, `<article>`, and `<nav>` tags.
2. **Mobile Ergonomics**: Bottom navigation bar visible on mobile (`lg:hidden`), desktop sidebar on desktop (`hidden lg:flex`).
3. **Touch Targets**: Minimum 44px hit-target for primary buttons and interactive links.
4. **Typography Hierarchy**: Font pairing with IBM Plex Sans (`--font-interface`), Noto Serif (`--font-narrative`), and IBM Plex Mono (`--font-mono`).
5. **Validation**: Run `npm run typecheck` and `npm run test:e2e:notifications` / `npm run test:e2e` in `frontend/` to confirm zero regressions.
6. **Actor provenance**: Daily Decisions research may use the explicit sect-scoped `acting_agent_id` selector. Keep assignment optional, preserve the selected person on retries, and never infer the actor from an action target or narrative.
   Research timing feedback consumes only the server's optional `research_timing_effect` audit. Distinguish scheduled eligibility from worker-committed completion; show recorded/missing/unassigned Wisdom honestly, preserve legacy records without audit fields, and never recalculate durations or claim a nominal percentage is actual wall-clock savings.
   Keep owner-scoped action-status polling active after transient read failures until a terminal lifecycle state is received; test the initial-failure-to-completion transition.
7. **History evidence**: Sect Evolution renders Memory interpretations only from the authenticated evolution response; keep candidate provenance and contested/absent states explicit, with links restricted to returned canonical IDs.
8. **PWA boundaries**: Offline behavior is read-only; never queue site/expedition mutations or cache private evidence. The current service worker caches some user-scoped reads origin-wide, so account partitioning and logout purge must be hardened before claiming private-data isolation or adding site caches.
9. **Prototype migration**: Preserve the approved parchment/ink-green visual language. Use 390 x 844 as the mobile viewport (scroll within the frame), add honest loading/pending/committed/error/offline/gated states, and label future site/expedition flows as unavailable. Figma is a visual reference; canonical behavior comes from `docs/architecture/frontend-living-chronicle-implementation-plan.md` and existing APIs.
10. **Authored route traversal**: Respect the default-off `NEXT_PUBLIC_EXPLORATION_ROUTE_TRAVERSAL_ENABLED` gate. Keep route reads and results owner-scoped, online-only, uncached, and hidden offline. Render the server's committed route snapshot and traversal outcome; do not calculate eligibility, familiarity, novelty, or Exploration growth in the client. A pending receipt is not a completed traversal or expedition result.
11. **Perception detection**: Respect default-off `NEXT_PUBLIC_PERCEPTION_DETECTION_ENABLED`. Offer optional `clue|hazard` source choice without threshold inputs; only server-validated `site_origin_record` and explicitly active `unstable_passage` facts qualify. Missing/inactive/mismatched canonical sources or difficulty return `DETECTION_RULE_UNAVAILABLE`; valid sources permit new attempts. Show an optional rostered detector only for a server-returned route with a fact. Never infer hazards from damage/prose, choose source difficulty, calculate outcomes/growth, or imply Survival mitigation. Render content/source links only from confirmed/known committed results; misses expose no content/identity/kind. Preserve accepted snapshots and content-free legacy markers. Private results stay online-only, uncached and hidden offline; database/rollout acceptance remains separate.

## Visual Quality Pass

Sprint 33 keeps Operations navigation separate from permission: the authenticated
private/no-store eligibility read checks server-only `OPERATIONS_PLAYER_IDS` and
configured `ADMIN_API_KEY`; empty/failed/offline/reset states hide it. Existing
admin guards remain authoritative. Sign-out failure purges private local data
without claiming server revocation or redirecting as success; preserve retry
cookies in the BFF. Annals copy/download-start failures expose visible recovery
and selectable recorded text; announce copy only after the write resolves.
Use Story Threads and Annals labels, preserve URLs, and keep Evolution active
without also activating Sect or unrelated prefixes. Settings refers to the
actual header theme toggle; password recovery remains unavailable. Test the
`Sprint 33` browser/BFF cases and adjacent auth/cache/navigation contracts.
Record actual Microsoft skill invocation separately from historical discovery
failures and keep native screen-reader, Figma, hardware and player gates open.

Sprint 29 keeps Chronicle and mobile navigation on theme-matched semantic
surfaces and uses the existing button variants with `--text-on-accent` on
deep-jade backgrounds. Preserve semantic Archive season colors, 44px essential
controls, registration error/hint associations and native Decisions modal
focus behavior with pending-mutation close protection. Run the `Sprint 29`
selector in `tests/e2e/routes.spec.ts` for both themes, measured contrast,
320px reflow, form errors and keyboard containment/Escape/restoration. Keep
reconstructed old-style screenshots distinct from actual pre-edit captures;
manual screen-reader, actual browser zoom and player acceptance are separate
checks. Do not expand into Sprint 30 standing or Sprint 31 navigation hierarchy.

Sprint 26 physical challenges extend Daily Decisions. New attempts are
default-off under `NEXT_PUBLIC_PHYSICAL_CHALLENGES_ENABLED`; render committed
history and uncertain retries even after rollback. Requirements, Momentum cost,
measured force, performer, result and Strength growth are server-authored.
Explain that each challenge can be attempted once per performer/simulation date;
after a success, more same-date attempts are unavailable without charge.
Failed distinct challenges still cost Momentum. Render committed failed/capped/
earned feedback and the recorded simulation date; render historical v2
daily-limit outcomes honestly, require v3 qualification/status facts, and keep
legacy v1/v2 history readable without inventing missing facts.
Never calculate the force formula in React, award skill XP/Endurance, or present
pending as completed. Preserve paid retry identity across reload, isolate it by
player/sect, purge on session reset, and never queue or display private results
offline.

Sprint 27 integrates Wisdom, Discovery, Exploration, Perception, Survival and
Strength into the existing dossier as optional development detail after recorded
deeds. Render each returned attribute independently, with permanent value/cap,
eligible activity and bounded canonical source history. Omit unsupported or
absent fields, including deferred Endurance; never substitute zero. Contextual
explanations are conditional rules, not evidence of a currently enabled consumer
or applied effect. Numeric effects must come from committed action records, not
client formulas. Development reads are private/no-store and online-only,
excluded from service-worker persistence, keyed by player and agent, and hidden
on session reset even if a query observer retains stale data. Preserve v1/v2/v3
Strength history. Verify loading/error/stale/offline/truncated states, account
transitions and 390x844/desktop keyboard/reflow checks separately from player
comprehension or release acceptance.

SafeRetreat extends historical-site expedition results only, behind default-off
`NEXT_PUBLIC_SURVIVAL_RETREAT_ENABLED`. Render server-returned awaiting-response
and permanently withdrawn passage states, an optional eligible roster responder
choice, in-flight pending, committed success/failure, earned Survival growth and
source links. The API resolves synchronously; preserve a choice's idempotency key
on network retries. Never calculate the formula, supply preparation, infer the
detector as responder or claim expedition completion. Hide private response
content offline; do not cache or queue it. Existing development reads may expose
canonical Survival growth, but do not add global unsupported attribute bars.

Sprint 30 uses the shared milestone evaluator and owner-returned
`founding_responses_completed` for Today, navigation and evolution eligibility.
Zero is authoritative; recent-event fallback applies only to missing legacy
counts, preserving existing day-20 compatibility. Never convert lifetime
Momentum or tier into standing; absent prestige is unavailable, not zero.
Treaty submission feedback must use returned status: proposed is not enactment,
but the deterministic producer can return active. Missing status is an explicit
retryable error; preserve payload/idempotency identity. Site profiles do not
guarantee readiness or success, and committed traversal is not expedition
completion. Relationship rows are directional, zero delta is unchanged, and
Social Records group by canonical source type only; do not infer Admiration,
Tension, Suspicion or Rumors from relationship type, delta, event type, severity
or free-form context. No category establishes factions, motives or shared feelings.
These local contracts do not waive PostgreSQL, player or release acceptance.

Sprint 31 puts eligible Decisions in the mobile primary row; native More holds
secondary destinations and Settings without changing route authorization.
Preserve Escape/focus recovery, active destination, 44px controls, and padding
that includes the safe-area inset. Keep the compact Momentum budget and action
list ahead of supplemental promotions/challenges. Both Today variants pass the
same milestone state to orientation; returning keepers use Decisions rather than
a missing founding-response anchor. Required expedition choices stay outside
optional approach/detection and investigator disclosures. Collapsing them never
clears a selection. The submission caller retains a payload-scoped idempotency
key across uncertain retries; the hook must not generate a fresh key per call.
Reset that attempt on confirmed success or player/sect change, never queue
offline, and keep real device/soft-keyboard/player acceptance separate.

Sprint 32 leads person cards/dossiers with a participant-linked event from the
bounded sect feed, explicitly not lifetime history. Preserve source IDs and
participant roles; prose, free-form context and absent records never establish
causality or personality. Keep missing deeds explicit, put secondary event
context and older chronology behind native disclosures, and retain every
authorized source path. Summarize only owner-returned development values/caps,
growth changes and source events. Omit unsupported attributes, preserve
private online-only loading/stale/error/offline/session-reset behavior, and do
not claim player attachment or comprehension without later human evidence.

- Start from the screen's player goal, real content, and primary action. Give the layout a clear hierarchy and a deliberate point of emphasis instead of defaulting to a stack of interchangeable cards.
- Keep one coherent visual system: use the approved palette, type scale, spacing, and shared components. Add distinctive treatment only where it supports the screen's content or Wuxia's established visual direction.
- Prefer real, supplied product assets when they clarify the feature. Do not invent screenshots, quotations, metrics, character facts, or other evidence; avoid decorative imagery that competes with the task.
- Keep motion subtle and useful. Do not add scroll-jacking, autoplay loops, or motion that hides content; honor `prefers-reduced-motion` and preserve visible focus states.
- Inspect the rendered page in a real browser at the 390 x 844 mobile viewport and a relevant desktop viewport. Check hierarchy, spacing, clipping/overflow, touch targets, responsive states, and whether the visual emphasis matches the actual task. Use the existing Playwright visual or behavior tests where they cover the changed surface.
- Visual polish never overrides accessibility, product truth, or the server-authoritative state contract. If a desired visual treatment obscures a state or source, change the treatment.

These are selective, project-specific adaptations informed by [taste-skill](https://github.com/leonxlnx/taste-skill). Its landing-page-specific prescriptions and bundled scripts/assets are not part of this project workflow.
