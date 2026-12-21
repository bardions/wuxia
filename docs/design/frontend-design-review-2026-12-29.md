# Chronicles of the Unknown: frontend design and player-experience review

Date: 2026-12-29  
Disposition: **Needs work. Preserve the design direction; repair legibility, factual status, and the mobile action loop.**  
Scope: review and skill installation only. No UI, gameplay, API, dependency-manifest, or framework changes.

## A. Skill installation and activation

Microsoft's `frontend-design-review` was inspected and installed at
`.github/skills/frontend-design-review/`, following the existing repository convention.

- Upstream revision: `a50fc3f32c922763fef923d8ce4623fd5badbf73`.
- Imported unchanged: `SKILL.md`, four referenced review documents, and the upstream MIT license.
- Provenance and limitations: [UPSTREAM.md](../../.github/skills/frontend-design-review/UPSTREAM.md).
- Validated YAML name/description, all four relative reference links, license presence, and SHA-256.
- No new dependencies. Browser inspection used existing Playwright and axe-core.
- The markdown/frontmatter structure is compatible with the repository's Copilot skill convention.
- **Runtime activation failed:** invoking `frontend-design-review` returned `Skill not found`.
  This session's available-skill catalog did not expose the new installation. Refresh discovery
  or open a new session and retry; successful invocation is not claimed.
- Consequently, this audit **manually applied Microsoft's actual Mode 1 instructions and references**,
  not a successfully activated skill and not a generic code review substituted without disclosure.

Installation is verified; Copilot runtime discovery/invocation remains unverified. No existing skill
or configuration was replaced.

**Sprint 33 update (2026-12-30):** A later implementation session successfully
invoked the installed `frontend-design-review` skill. The failed invocation above
describes this original audit session only. This does not retroactively change
its manual-review method or establish Figma, native screen-reader or player
acceptance. See the Sprint 33 local evidence record in the
[sprint plan](../architecture/living-chronicle-next-evolution-sprint-plan.md).

### Evidence and method

Reviewed current product/game documents, historical feedback and prepared study protocols, all
21 implemented frontend routes, component architecture, tokens, and relevant returned-state contracts.
The source review was separate from browser inspection.

Rendered the current Next application on an isolated loopback server, using:

1. The existing demo mode for arrival/founding and early personal/social screens.
2. The repository's `installStableSession` visual-test fixtures with demo mode disabled for
   returning/late-era screens. API requests were intercepted: these are **real UI renders with
   synthetic data, not a live backend/player/staging acceptance test**.
3. Persisted light and dark theme settings, 1440 x 900 desktop and 390 x 844 mobile viewports.
4. Existing axe-core checks for WCAG 2 A/AA and 2.1 AA, screenshots, element geometry, and a
   short keyboard Tab-path sample. Fixture captures requested reduced motion.

There were 84 route/viewport/theme captures, including duplicate states and explicitly recorded
404 probes. They are **not 84 distinct functional screens or passing tests**. Probe paths such as
`/evolution`, `/realm`, `/annals`, and `/lost-discoveries` are not invented screen recommendations.
Correct Evolution is `/sect/evolution`; Annals is `/archive`; realm feed is inside Diplomacy.
No document-wide horizontal overflow was measured in these captures.

Evidence is retained in the task session's `files/frontend-ux-review-evidence/`:
`demo-rendered-audit.json`, `fixture-rendered-audit.json`,
`extra-fixture-rendered-audit.json`, `dark-fixture-rendered-audit.json`, and PNG screenshots.
Selected screenshots are surfaced alongside the review.

**Not verified:** Figma canvas/spec matching, Storybook parity, real player task success, native
screen-reader behavior, 200% browser zoom, forced-colors behavior, every keyboard/modal state,
all loading/error/offline variants, or live backend mutations. Available fixture omissions are
not automatically reported as product defects.

## B. Frontend architecture

### Preserve

- Next App Router, existing TanStack Query hooks/query keys, schema-validated API adapters.
- Existing shared controls and server-authoritative previews, action lifecycle, and exact retries.
- The token system and approved parchment / ink-green / restrained cinnabar direction.
- Owner-scoped source links, contested interpretation, private online-only site evidence.
- Person-first founding flow rather than replacing it with a universal management dashboard.

### Improve incrementally

| Finding | Evidence | Technical implication |
| --- | --- | --- |
| Semantic tokens are used on incompatible hardcoded surfaces | `app-shell.tsx:395`; `dashboard-screen.tsx:166`; measured contrasts below | Fix the context of existing tokens, not a new palette/system |
| Shared controls have stronger guarantees than ad hoc controls | `components/ui/button.tsx:17`; measured 28/36/40px controls | Adopt existing variants and verify actual hit areas |
| Different components derive progression differently | `lib/early-game.ts:48`; `dashboard-screen.tsx:81` | One shared eligibility rule; durable server milestone state where needed |
| Scene, status, interpretation and lifecycle terms are inconsistent | Dashboard standing, social categories, treaty success, expedition readiness | Small adapter/copy fixes, with canonical-state regression tests |
| Route hierarchy differs from mobile navigation priorities | `app-shell-navigation.ts:76`; `app-shell.tsx:347` | Labeled Decisions access and secondary-navigation disclosure |
| A few large screens combine many goals | Today, Decisions, Sect Evolution, Sites | Progressive disclosure within existing components, not rewrites |

## C. Microsoft skill assessment

User task: understand the current situation, care about a person, choose an available action,
and recognize its committed consequence.

| Microsoft pillar | Assessment | Evidence |
| --- | --- | --- |
| Frictionless insight to action | Needs attention | Decisions is missing from mobile bottom navigation; the route exists through a small percentage pill. First Decisions card begins around y=646 at 390px; Sites submission around y=1307. Scroll depth is measured, not proof of player failure or interaction count |
| Quality is craft | Blocking in a core dark-theme reading state | Today headline contrast 2.14:1; ordinary text 2.14:1; metadata 1.07:1. Light mobile navigation and some primary links also fail AA. The broader visual direction is distinctive and coherent |
| Trustworthy building | Needs attention | Standing fallback can invent reputation; pending/proposed states can be overstated; some interpretation labels exceed canonical facts. Several other screens already expose missing evidence and pending work honestly |

Design-system compliance: existing components/tokens identified; literal Figma/Storybook matching
is **unverified**, not passed. Theme/state coverage is partial. Creative Mode 2 recommendations
such as changing fonts or adding elaborate motion were deliberately not applied.

AI transparency: chronicles distinguish narrative and canonical records in the current reading
architecture. Verify that generated, deterministic-fallback, and unavailable prose receive accurate
labels whenever their mode is supplied; do not label all narrative as AI. No blanket AI-disclaimer
pass is claimed from the inspected fixtures.

## D. Screen-by-screen audit

Legend: **R** = rendered in this review; **S** = source only or an additional state remains unverified.
Complexity is relative: L = localized copy/control work; M = coordinated component/adapter work;
H = lifecycle/projection integration. Estimates are not calendar commitments.

| Screen and purpose | Strengths | Problems / missing feedback / visual concerns | Accessibility and mobile | Recommendation, benefit, complexity, owning components |
| --- | --- | --- | --- | --- |
| `/` Today / arrival / founding / returning **R** | Strong world tone, named people, response options, source links and unresolved questions | Founding guide dominates a very long page; returning dispatch has several competing sections. Reputation fallback and evolution eligibility disagree with authoritative state. Dark Chronicle hero is severely illegible | P0 dark contrast; mobile nav contrast; guide controls measured 28px. No horizontal overflow | Fix surface/text context, remove invented standing, unify milestones, shorten milestone-specific orientation. Players can read, locate a choice and trust progress. M/H. `dashboard-screen.tsx`, `today-container.tsx`, `new-player-guide.tsx`, `early-game.ts` |
| `/agents` people roster **R** | Names, role/cast infrastructure and direct dossiers | Ranks/affinity compete with individuality; sparse records do not yet give every person a memorable deed | Light mobile nav fails; short source-link targets need inspection. No overflow | Put one supported latest deed/stake near identity; retain honest absent history. M. `app/agents/page.tsx`, `person-card.tsx`, `lineage-map.tsx` |
| `/agents/[agentId]` dossier/development **R** | History, memory, relationship cause and source access; unavailable data is explicit | Demo profile contains absent personal details and repeated sparse event material. Full lifetime turning-point retrieval is not established by recent feed. Rich-data/development success states need further fixtures | Long mobile scroll; sampled content controls were not universally undersized. Shared nav contrast fails in light | Lead with recorded personal stake/latest change; compact development rows with value/delta/source when returned. Never fill gaps with invented personality. M/H. `agent-profile-screen.tsx`, `character-development-panel.tsx`, `agent-memories.tsx` |
| `/decisions` direct sect attention **R** | Server preview/confirmation, budget, risks, optional acting researcher and lifecycle | Action names imply hall funding/taming while submitting training/expedition families. Large promotional block precedes first action. No labeled mobile Decisions tab | First action y≈646; modal initial focus/trap/Escape/restore not fully verified | Name real actions; prioritize action list and compact budget; preserve preview confirmation. M. `daily-decisions-screen.tsx`, shell navigation |
| `/sect` collective identity/status **R** | Elders, traditions, milestones, reputation and evolution entry | Many empty/repeated identity sections; no-public-record state occupies substantial space | Light Mastery Ladder text 1.96:1; rename uses ad hoc control; nav contrast | Fix primary link contrast; collapse unavailable secondary sections while retaining explicit absence. M. `sect-overview-screen.tsx` |
| `/sect/evolution` identity/evidence **R** | Bounded, contested, source-linked Memory interpretations; no manual class choice | Dense evidence-first view with repeated empty identity/track sections; Sect and Evolution both selected in sidebar | Mobile evidence links and heading hierarchy need full keyboard testing; light shared nav contrast | Keep canonical distinctions, add a concise supported-change lead and expandable evidence. Fix active matching. M. `sect-evolution-screen.tsx`, `evolution-evidence.tsx`, `app-shell-policy.ts` |
| `/historical-sites` sites + expeditions + traversal **R** | Explicit roster, investigator, strategy; pending receipt and separate route/expedition outcomes | Raw region IDs and technical source language; readiness wording can imply complete resolver facts. Route setup, optional detector and expedition form compete | Submission y≈1307; many labels/controls but no horizontal overflow. Light nav fails | Separate required expedition choices from optional approach/detection disclosure; preserve pending/blocked/missing states. Do not promise mitigation. M/H. `historical-sites-screen.tsx`, API readiness projection |
| `/chronicles` recorded prose/history **R** | Distinctive reading surface, named source links and reader controls | Reading/next-action hierarchy can compete with side records; agent-read failure should not look like an empty cast | Some content links below 44px; sampled demo page had no axe violations, not a global compliance pass | Retain prose, add compact supported consequence/change summary and clear source/return actions. M. `app/chronicles/page.tsx`, existing consequence components |
| `/story-chains` materialized threads **R** | Event/source browsing | “Chains” versus “Threads” terminology; not a complete scheduled-future browser | Light nav contrast; detailed interactions unverified | State materialized-history scope, unify naming, preserve source recovery. L/M. `story-chain-screens.tsx` |
| `/story-chains/[eventId]` action result / cause-effect **S** | Exact event and unified Cause and Effect Timeline | Narrative context must not imply unrecorded causes; bounded/absent evidence must remain explicit | Full current detail rendering and modal/link keyboard states not captured | Use this existing result destination consistently; show what/why/change/next only when supported. M. `story-chain-screens.tsx`, `consequence-timeline.tsx` |
| `/relationships` bond history **R** | Filter, actor names, delta, reason and canonical source | Duplicated hook text/source links; bidirectional arrow on directional record; zero delta labeled strengthening | Small muted text, some low contrast; mobile filter/hit areas need focused test | Show “A toward B”, unchanged state, one concise reason and source. M. `social-pages.tsx` |
| `/gossip` social interpretations **R** | Categories and provenance | Negative delta threshold can become “faction conflict” without canonical faction facts | Shared nav/text contrast; category and reading density | Label grouping as interpretation or use supported factual category. Never invent motive/faction. M. `social-pages.tsx` |
| `/archive` seasons/annals/dossier/memorial **R** | Historical atmosphere, seasonal records, export and source links | Huge multi-purpose page; raw “date unknown”/empty historical contexts; clipboard failure lacks visible recovery. Memorial tab is not a live tribute/bonus system | No page h1 in captured initial state; teal archival labels ≈2.16–2.25:1 | Add page landmark heading, improve token contrast, clarify time scope and export failure. L/M. `archive-screen.tsx` |
| `/diplomacy` treaties/rivals/feed/landmarks **R** | Existing tabbed reads and proposal flow | Proposal success says enacted; empty initial state needs truthful next step; default rival target requires contract review | No page h1 in captured initial state; proposal success/dialog state not exercised | Use submitted/proposed/active lifecycle precisely. Keep realm discovery feed here rather than inventing a separate screen. M. `diplomacy-screen.tsx`, `diplomacy-panels.tsx` |
| `/notifications` dispatch/inbox **R** | Paging, unread summary, acknowledge/dismiss and offline restriction | Multiple acknowledgement scopes need clear labels; page-local unread fallback is not global certainty | Timestamp 4.41:1; light nav fails; back link measured 16px height | Fix contrast, explicit bulk scope and reliable source destination. L/M. `notifications-screen.tsx` |
| `/settings` reading/account preferences **R** | Guide restoration and sign-out boundary | Says “Dark mode first” while inspected theme is light; describes mobile settings more than offering controls; not discoverable via mobile More. Sign-out ignores HTTP success status | Nav contrast; account confirmation/error states unverified | Truthful appearance copy, coherent mobile entry, distinguish local cleanup from server-confirmed logout. L/M. `app/settings/page.tsx` |
| `/login` authenticate **R desktop only** | Clear restrained identity, labels, validation and safe return | Mobile/error/focus sequences not captured | Source has stronger error associations than registration; no broad AA pass | Preserve layout; verify error focus and supported return path. L. `login-form.tsx` |
| `/register` account/founding entry **S** | Server-provisioned entry and field validation | Inconsistent error-description associations with login | Mobile and screen-reader flow unverified | Reuse current form feedback conventions. L/M. `register-form.tsx` |
| `/forgot-password` recovery boundary **S** | Honest statement of unsupported email recovery | Genuine recovery dead end, not solved by prettier copy | Rendered/mobile flow unverified | Provide approved support route; do not pretend email was sent. Recovery requires backend scope. L for copy, H for service |
| `/session-expired` reauthenticate **S** | Destination context and reassurance | Deep-link/filter restoration needs verification | Keyboard/mobile return flow unverified | Test restoration rather than redesign. L/M. `session-expired-panel.tsx`, middleware |
| `/operations` operator telemetry **R error entry only** | Admin surface and explicit auth/error handling in source | Ordinary returning players receive an operator destination; fixture capture produced read-error state, not authorized telemetry or verified 403 | No claim about charts, keyboard or operator mobile UX | Hide player-navigation entry without operator eligibility; retain backend authorization. M. `app-shell.tsx`, `operations-screen-fixed.tsx` |

## E. Visual design assessment

**The direction works.** Parchment, ink surfaces, serif headings, jade/gold accents and historical
record framing make the interface recognizable. Keep IBM Plex Sans, Noto Serif and IBM Plex Mono;
do not interpret Microsoft's creative-mode font advice as a mandate to replace this system.

Execution is uneven:

- Today/Chronicle can feel like a living record; Sect/Archive/Evolution often become long stacks
  of equally weighted panels. Sites looks closer to a technical form than a field expedition.
- The light/dark surface mismatch is functional damage, not taste. In dark Today, a fixed pale
  Chronicle background receives dark-theme light foregrounds. The main reading task becomes illegible.
- Strong headings and gold treatment are overused on secondary information, reducing primary-action hierarchy.
- Many mono micro-labels are 9–12px. Some are metadata; others convey important progress/action meaning.
- Character initials are restrained and valid, but cannot replace personal stakes and memorable deeds.
  Do not commission speculative portraits or personality prose before the supported information hierarchy works.
- Motion is not the main problem. Preserve reduced-motion behavior and avoid decorative animation work.

## F. Player-feedback alignment

The September closed-alpha post-mortem reports feedback from ten players about density,
disorientation, stalled progress, anonymous people and feature dead ends. This is historical
reported evidence, not current measured failure rates.

Sources:
[root-cause analysis](../package/26_CLOSED_ALPHA_ROOT_CAUSE_ANALYSIS_2026-09-21.md),
[attachment audit](../architecture/character-attachment-audit.md),
[consequence audit](../architecture/consequence-visibility-audit.md),
[prepared participant protocol](../architecture/people-before-sect-playtest-protocol.md),
[readiness record](../architecture/living-chronicle-sprint-0-readiness-record.md).

| Original concern | Current evidence | Honest conclusion |
| --- | --- | --- |
| Excessive text | Mobile Today, Evolution, Sect and Archive remain lengthy; orientation competes with choices | Density remains a design concern; player overload is a hypothesis until retested |
| Anonymous characters | Names, roles, dossiers, memories, social causes now exist | Source improvement is real; attachment/individual recall has not been demonstrated |
| Unclear consequences | Exact source destinations, unified timeline and lifecycle now exist | Strong foundation; everyday action/result language still inconsistently communicates state |
| Invisible growth | Supported attribute records exist; founding/mature gates differ; some views remain sparse | Progression needs a concise consistent presentation and durable eligibility, not more invented stats |
| Dead ends | Milestone policy and exact event access improved; recovery still unavailable; operator destination inappropriate for players | Some historical complaints were addressed in code; not all friction is removed |
| Weak next-day recall | Prepared study, no completed participant results found in reviewed evidence | No retention/engagement/comprehension improvement claim is justified |

Respect the current sequencing decision: participant studies and staging provisioning remain
deferred until implementation/UI milestones are complete. Prepare validation now; do not claim
those gates passed or launch an unauthorized study/deployment.

## G. Story versus status and mechanic truth

**Today feels closer to a game than to a dashboard, especially during founding.** The returning
experience is a hybrid: attractive dispatch/chronicle fiction above management panels and a weakly
signposted action loop. It is not yet consistently a living world with immediately legible consequences.

Use an existing-component hierarchy: **situation -> person -> choice -> committed change -> source**.
Keep prose available, but lead with a few supported facts and one next action. Avoid forcing every
record into an extra card or replacing story with attribute tables.

| Mechanic/surface | Classification | Do not imply |
| --- | --- | --- |
| Arrival, founding responses, recap | IMPLEMENTED; progression consistency needs correction | A recent event window is a lifetime milestone |
| People, roles, relationship history, persisted memories, exact consequences | IMPLEMENTED but bounded | Complete lifetime knowledge or proven emotional attachment |
| Daily action preview/submission/lifecycle | IMPLEMENTED | Funding an institution or instant completion merely from a title/receipt |
| Wisdom, Discovery, Exploration, Perception development | PARTIALLY IMPLEMENTED across supported producers and gated consumers | All attributes have live consumers or every participant receives growth |
| Strength, Endurance, Survival consumers / Sprint 24 response | PLANNED / NOT IMPLEMENTED for the discussed slices | Detection proves mitigation, training proves Strength, or attendance proves Endurance |
| Sect identity, mastery and Memory interpretation | IMPLEMENTED bounded projections | Manual class selection, an uncontested winner, or gameplay effects inferred from prose |
| Historical sites and expedition submissions | IMPLEMENTED, feature-gated; resolution depends on canonical facts | Non-null profile guarantees completion |
| Route traversal and hazard/clue detection | IMPLEMENTED, separately default-off | Route completion is expedition resolution; detection is Survival response |
| Committed artifact recovery/results | PARTIALLY IMPLEMENTED in expedition outcomes and current result surface | A full inventory/equipment/loadout game or Lens bonus exists |
| Diplomacy/feed/landmarks | IMPLEMENTED bounded surfaces | Full shared-world diplomacy or enacted treaty from a proposal receipt |
| Archive/memorial presentation | PARTIALLY IMPLEMENTED | Live tribute, ancestor bonuses or canonical memorial mechanics |
| Rediscovery/scars/contests/legendary discoveries | Backend/domain scope exceeds available frontend; PARTIALLY IMPLEMENTED overall / PLANNED player workflows | New functional screens absent from route inventory |
| Password email recovery | NOT IMPLEMENTED | An email was sent |

## H. Accessibility and mobile findings

### Confirmed rendered failures

| Context | Measurement | Consequence |
| --- | --- | --- |
| Dark Today Chronicle headline | 2.14:1; large text needs 3:1 | Core reading task fails AA |
| Dark Today Chronicle ordinary text | 2.14:1; normal text needs 4.5:1 | Narrative difficult to read |
| Dark Today metadata | As low as 1.07:1 | Date/status context effectively disappears |
| Light mobile bottom navigation | Approximately 2.48–3.06:1 | Labels hard to distinguish |
| Light Sect Mastery Ladder link | 1.96:1 | Primary destination loses legibility |
| Light Archive teal badges | Approximately 2.16–2.25:1 | Historical status poorly legible |
| Light notification metadata | 4.41:1 | Narrow AA miss, fix without palette replacement |
| Guide controls | 28px height | Below project's 44px control target; measure surrounding hit area |

Axe findings are evidence of specific failures, **not a WCAG certificate**. Conversely, missing
axe violations do not prove keyboard/screen-reader compliance. Missing h1 in Archive/Diplomacy
is a hierarchy/navigation recommendation; it is not automatically a WCAG failure.

At 390px no document-wide horizontal overflow was measured. Long scroll, small labels, a crowded
six-item nav and missing labeled Decisions/More entry remain concerns. Screenshots show the fixed
bottom bar within a full-page capture; that alone is not proof of permanent content obstruction.
Test end-of-scroll padding and focused elements above the bar before reporting an occlusion defect.

## I. Prioritized improvements

| ID / priority | Problem and evidence | Proposed smallest solution / player benefit | Technical impact / complexity | Validation |
| --- | --- | --- | --- | --- |
| UX-01 **P0** | Dark Today core reading contrast 1.07–2.14:1 | Correct Chronicle surface/foreground token context; player can read the main experience | Existing hero + tokens; M | Same fixture before/after in both themes; >=4.5:1 normal, >=3:1 large text |
| UX-02 **P1** | Light nav, Sect link and Archive status contrast | Reuse semantic ink/surface contexts and existing control variants | Shell + local variants; M | Measured AA contrast across active/inactive/hover/focus; no new palette |
| UX-03 **P1** | Social Standing uses `momentum_lifetime_total || prestige || 45` | Authoritative standing or explicit unavailable; no fictitious reputation | Adapter/standing projection; M/H | Zero/absent prestige and nonzero lifetime Momentum never substitute reputation |
| UX-04 **P1** | Six-response completion versus day-20 evolution read and bounded events | One shared durable milestone/eligibility contract | Shared helper plus server projection if needed; H | Early completion, old-event window, failed read and all gated destinations agree |
| UX-05 **P1** | Mobile Decisions unlabeled/absent; no More/Settings; action starts y≈646 | Labeled thumb-accessible Decisions, secondary More, compact promotional material | Existing shell and Decisions layout; M | First-time task can find next action without hint; measure paths, not assumed <=3 clicks |
| UX-06 **P1** | Readiness/proposed/interpretation wording exceeds facts | Standardize eligible/pending/completed/unavailable; name supported actions | Existing adapters/copy/result views; M | Incomplete site profile, proposed treaty, detection miss, zero directional delta correctly described |
| UX-07 **P1** | Person/growth information exists but is buried or fragmented | One supported latest deed/change with source near profile identity and Today result | Existing person/development/consequence components; M | Locate who changed, actual delta and source; no unsupported attributes/personality |
| UX-08 **P2** | Modal/registration focus associations not proven consistent | Reuse shared accessible dialog/form pattern; preserve focus and clear errors | Forms/dialog components; M | Keyboard initial focus/trap/Escape/restore; screen reader field error associations |
| UX-09 **P2** | Equal-weight empty history panels, repeated hooks and dense field form | Progressive disclosure, deduplicate reason/source, milestone-specific guide | Existing components only; M | 390px and 200% zoom; information remains reachable and canonical |
| UX-10 **P2** | Operators exposed to players; logout/export failures unclear | Eligibility-based operator nav and explicit recovery states | Shell/account/export paths; M | Player vs operator; failed logout/clipboard never implies server success |
| UX-11 **P3** | Chains/Threads, Annals/Archive, duplicate active routes and stale appearance copy | Consistent vocabulary and active matching | Local copy/policy; L | Deep-link labels and selected route agree |

These are proposed changes only. Priorities reflect player task impact, not decorative preference.

## J. Incremental implementation roadmap

**Backlog assignment (2026-12-29):** These increments are now planned as Sprints **29-33**
in the [canonical sprint plan](../architecture/living-chronicle-next-evolution-sprint-plan.md).
Sprint 29 is recommended next; Sprint 28 retains its existing final-acceptance identifier and
executes after the new remediation and other implementation scope are dispositioned.

1. **Accessibility repair:** UX-01/02, existing button/hit-area adoption, page headings.
2. **Truth and progression:** UX-03/04/06; agree server/client state contract before UI compression.
3. **Mobile insight-to-action:** UX-05; preserve founding gates and direct source navigation.
4. **People and consequences:** UX-07/09; compact supported change summaries, not invented bios/stats.
5. **Boundary and polish:** UX-08/10/11; focused keyboard, error, recovery and vocabulary work.

Each increment should use existing components, ship separately, and retain regression coverage.
No full frontend rewrite, new UI framework, duplicate design system, artifact-loadout screen,
or decorative motion sprint is warranted.

### Validation contract for every increment

- **Before/after:** same fixture, viewport, theme and milestone; compare task hierarchy and computed contrast.
- **Visual:** no horizontal overflow; text never truncated where it changes a decision; clear primary action;
  supported empty/pending/error states remain honest; approved art direction preserved.
- **Functional:** current auth, feature gates, previews, retry hashes and worker lifecycle preserved.
  A receipt is not a consequence; misses/private records disclose no hidden facts.
- **Accessibility:** axe plus manual keyboard, focus restoration, field associations, screen-reader landmark/
  status checks, 200% zoom, forced colors, reduced motion and effective 44px primary targets.
- **Mobile:** 390 x 844 and a narrower viewport; test keyboard opening, scroll end, safe area, long names.
- **Regression:** smallest existing selectors covering the affected screen, schema/contract tests and
  targeted visual snapshots; do not count screenshot creation as passing behavioral tests.
- **Player hypothesis:** preregister a concrete observation (find action, identify person, explain change,
  distinguish pending/result), compare to baseline, and report actual observations. No engagement/
  retention uplift claim without appropriate later study.

## K. Recommended first sprint

**Sprint 29: core reading, theme contrast and accessibility**, not a redesign or a claim that Sprint 24 is implemented.

Scope:

1. Fix dark Today Chronicle context and light mobile navigation / Sect / Archive contrast.
2. Improve essential hit areas using existing controls and add meaningful page headings.
3. Prepare the labeled mobile Decisions/More hierarchy for Sprint 31; implementation of navigation changes belongs there.
4. Add before/after theme snapshots, contrast checks and focused navigation/keyboard regressions.

Exit: main text readable in both themes; priority controls and existing mobile destinations legible;
existing routes, gates and gameplay unchanged. Decisions/More discoverability is Sprint 31's exit.
Participant validation remains a later
separate gate. Coordinate this bounded UX slice with the existing implementation/UI sequencing plan.

## L. Risks and open decisions

- Microsoft skill runtime activation still needs a catalog refresh/new-session invocation.
- Figma/Storybook parity and complete accessibility cannot be certified from this review.
- Demo and synthetic late-era fixtures do not prove production backend readiness.
- Decide the authoritative milestone and standing projection before changing their presentation.
- Decide which secondary destinations belong in mobile More; do not expose operator telemetry to all players.
- Current development has a broad dirty Sprint 20–23 worktree. Keep review/install changes isolated.
- Historical feedback documents and product-status summaries are dated; current code supersedes stale
  “not implemented” descriptions where verified.
- Sparse records should stay sparse. Extra flavor or statistics cannot compensate for missing facts.
- New player studies, staging/hosted rehearsal and release approval remain deferred/open, not passed.

## M. Brutally honest assessment / ten answers

1. **Game or dashboard?** Founding is recognizably a story game. Returning Today is a hybrid;
   status/history screens lean toward ornate dashboards. The connection to the next meaningful choice is weak.
2. **Understand characters?** Players can inspect names, roles, histories and bonds. The presentation
   does not yet consistently make each person memorable; attachment is not established by source features.
3. **Progress visible?** Partly. Records exist, but values, supported changes, milestone eligibility
   and collective identity are fragmented. Do not solve this with seven fabricated progress bars.
4. **Decisions meaningful/understandable?** Server preview is a sound foundation. Labels and mobile
   discoverability undercut it; real player understanding has not been retested here.
5. **Consequences clear?** The exact-event timeline and lifecycle are strong. Everyday copy still
   overstates some interpretation, readiness and proposal states.
6. **Visual identity reinforces the world?** Yes. Typography, parchment and ink atmosphere should remain.
   Theme contrast failures currently undermine that craft.
7. **Most friction?** Mobile Today/Decisions navigation, long Sites setup, fragmented dossier growth,
   dense Sect/Evolution/Archive, account recovery and inappropriate operator entry.
8. **Three highest-value improvements?** (a) Fix core reading/navigation contrast;
   (b) unify truthful progression/change feedback; (c) make mobile next-action access obvious.
9. **Leave unchanged?** Architecture, existing components/tokens/fonts, person-first founding,
   canonical source links, server-authoritative lifecycle and privacy/contested-evidence rules.
10. **Implement next?** The bounded accessibility/core-loop sprint above, followed by factual
    progression/consequence consistency. Do not redesign the game wholesale.

**Bottom line:** The project has a distinctive visual foundation and unusually careful factual
boundaries, but it still makes players work too hard to find a readable, trustworthy
“what changed, who matters, what can I do next?” The remedy is hierarchy and consistency,
not more lore, more dashboard tiles, or a new design system.
