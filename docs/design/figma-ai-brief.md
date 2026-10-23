# Figma AI Brief: Chronicles of the Unknown (Mobile-First PWA)

Feed this whole file to Figma AI to revise the existing Untitled prototype into **Version 2**. Preserve the visual direction the product owner approved: warm parchment, ink-green surfaces, restrained cinnabar accents, literary story framing, and clear evidence labels. Do not restart with a generic dashboard or replace the prototype's distinctive visual language. Goal: produce an implementation-ready responsive design system and screen set for migration of the current Next.js frontend during **November 2026**.

## 1. Product in one paragraph

*Chronicles of the Unknown* is a living-chronicle, relationship-driven wuxia/cultivation sect simulator. The player is the founder-keeper of a small sect. They read what happened to people they care about, respond to a person, and watch history, traditions, and rivalries emerge. It is not a stat dashboard or class picker. The core question every screen answers: **"What happened to someone I care about, what changed, and what might happen next?"**

## 2. Design pillars

1. **Story first.** Prose and people lead; numbers explain the story, never replace it.
2. **Evidence, not unlocks.** Nothing is "unlocked" or "selected". Identity is *recorded*, *surfaced*, *emerging*, *receding*. Use language like "A forgotten manuscript references a long-lost doctrine", never "You unlocked X".
3. **Honest uncertainty.** Contested readings are shown side by side, never resolved by the UI. Absent data has an explicit state; never fill gaps.
4. **Quiet, ink-and-paper wuxia.** Keep the prototype's warm paper canvas and deep ink-green surfaces. The visual direction is approved; improve its fidelity and completeness rather than changing its personality. Not game-y chrome, no neon, no loot-box energy.
5. **Mobile first.** The viewport is 390 x 844; individual pages may scroll vertically. Do not make a 1416px-tall artboard the only mobile specification. Keep primary actions thumb-reachable; desktop is an expansion, not the base.
6. **Culture-neutral structure.** Layouts and tokens must not depend on one culture's motifs. Motifs are swappable skins (ink-wash default; leave slots for alternate culture packs).

## 3. Platform and technical constraints

- Installable PWA (standalone display). Design for safe-area insets, notch, and home-indicator.
- Breakpoints: 390 (base), 768 (tablet), 1024+ (desktop with persistent sidebar).
- Min touch target 44 x 44. Min body text 16px; chronicle prose 17px, line height ~1.7.
- Offline is **read-only**: show a clear "Offline - showing last saved record" banner and disable every action button with an explanation. Never imply an action was committed while offline.
- **Parchment is the primary theme for this redesign**, matching the approved prototype and replacing the current frontend's dark-first presentation. Dark remains a complete alternate theme. Use the same semantic tokens in both; do not treat the visual preference as permission to change product behavior.
- Must be implementable with Next.js + Tailwind + CSS variables (use the token names in section 4).
- Accessibility: WCAG AA contrast, never color-only meaning (always icon + label), reduced-motion variants.

## 4. Design tokens (use these exact roles and values)

### Parchment (primary, prototype-approved)
| Token | Value | Use |
| --- | --- | --- |
| background | #efe4cc | app background |
| surface | #f8f1df | cards, sheets |
| surface-raised | #fbf6e9 | nested panels |
| surface-selected | #e9ddc2 | selected/hover |
| text-primary | #2d2922 | prose, headings |
| text-secondary | #625b4e | supporting text |
| text-muted | #6f6554 | metadata |
| border-subtle | #d8c9a9 | dividers |
| border-strong | #bba77b | emphasized borders |
| jade | #55634d | stable progress, trust, primary action |
| jade-deep | #4c5a46 | primary button fill |
| cinnabar | #a24d3b | conflict, danger, errors |
| gold | #7c5a0c | discovery, mastery, tradition, dominant identity |
| mist | #7e8b83 | information, history |

### Dark (alternate)
| Token | Value | Use |
| --- | --- | --- |
| background | #090d0f | app background |
| surface | #11171a | cards, sheets |
| surface-raised | #182024 | nested panels |
| surface-selected | #202c32 | selected/hover |
| text-primary | #f0f4f2 | prose, headings |
| text-secondary | #cbd5e1 | supporting text |
| text-muted | #94a3b8 | metadata |
| border-subtle | #243236 | dividers |
| border-strong | #384c52 | emphasized borders |
| jade | #2dd4bf | stable progress, trust, primary action |
| jade-deep | #0f766e | primary button fill |
| cinnabar | #f87171 | conflict, danger, errors |
| gold | #fbbf24 | discovery, mastery, tradition, dominant identity |
| mist | #93c5fd | information, history |

### Typography
- Narrative: Noto Serif (chronicle prose, titles of events, character names in prose).
- Interface: IBM Plex Sans (labels, buttons, nav, forms).
- Data/IDs/timers: IBM Plex Mono (Momentum %, countdowns, scores).
- Gold is reserved for discovery moments and the dominant identity. Do not use gold decoratively.

### Shape and motion
- 8px radius cards; 999px for chips/badges. Sheets: 16-24px top radius.
- Motion: short reveals (150-250 ms), sheet slide-ups, subtle ink-bleed on discovery. Provide a no-motion variant.

## 5. Prototype V2: Preserve and Complete

Use the existing Figma file and named frames as the starting point. Keep its parchment-and-ink-green art direction and human, literary copy. Refine hierarchy, responsive behavior, interactions, and factual states; avoid a broad visual rebrand.

### Preserve
- The calm paper background, ink-green card/surface treatment, restrained red seal accents, and character-forward framing.
- The founding-to-returning-player story arc: Arrival Letter -> Today -> response -> consequence -> People/Chronicle.
- Copy that marks interpretation as interpretation (for example, whispers are not facts and a proposal is not a promise).
- Relationship consequence before/after context with the relevant people named.

### Revise for product fidelity
- Treat each 390 x 844 frame as a viewport. Show scrolling within a screen where required; keep the first human situation and its primary response visible without scrolling on Today.
- Label actions according to server state: available, review-only, pending, committed, failed, or unavailable. Never show a simulated consequence as committed before the server returns it.
- Show a canonical source/event reference for recorded consequences and a distinct lower-certainty treatment for rumors, forecasts, and unresolved interpretations.
- Keep sect identity read-only and evidence-derived. Remove any class, foundation, or identity-choice control. Founding responses may shape later evidence, but do not imply a direct identity selection.
- Align the age-gated navigation with the implementation contract: Day 1-2 Today/People; Day 10 Annals; Day 20/after Chapter 6 Decisions/Sect/Realm. Keep unavailable destinations out of the active nav and use a calm milestone gate when directly visited.
- Historical Sites and expeditions are active alpha features behind `ALPHA_HISTORY_LAYER_ENABLED` and `NEXT_PUBLIC_ALPHA_HISTORY_LAYER_ENABLED`; both are enabled for this alpha build. Show the actual `/historical-sites` screen and never label it future.
- A completed player sect expedition action can record a private frontier-ruin site. Site source facts, resolution profile, state, and visibility come from the API. The current API exposes the site kind, origin family, lifecycle state, private visibility, region ID, and `has_resolution_profile`; it does not expose a canonical site name or a human-readable region name. Do not invent either. Use a factual fallback label such as “Archive ruin” from the site kind and a compact region reference.
- Expedition submission accepts an owned leader, roster, and Split/Grouped strategy for an existing visible `declining` or `ruined` site. It returns `submitted / resolution pending`; the worker may resolve it when valid roster/profile data is available. Show pending, blocker, resolved success, and resolved setback states only from the API. Never predict the result client-side.
- `has_resolution_profile` means a stored deterministic profile exists, not that every roster input is valid or resolution is guaranteed. The resolver may return blockers. Surface the returned blocker codes in human-readable language without replacing the canonical state.
- Site profiles and artifacts may be recorded and shown only when the API exposes those facts. The current site list intentionally omits profile contents; do not fabricate names, artifacts, site history, danger explanations, or trade-off bonuses.
- Fragments, rediscovery, scars, contested readings, legendary discoveries, and world-history generation projections remain future concepts with no active player UI. Keep those explicitly labelled future/not available.
- Sect Evolution may expose a versioned partial profile derived from bounded canonical sources. Current v1 supports committed research-completion count, confirmed reciprocal mentorship density, bounded sect-evolution discovery transitions with type/stage breakdown, and canonical fulfilled-treaty events with counterpart provenance. Generic arrival/social discoveries, treaty proposals, exploration, scars, archive usage, and rediscoveries are not counted; other profile domains are unavailable, not zero. If designed, label the evidence window as bounded; never show a full capability/behavior radar until those fields have verified producers.
- Replace generic names, dates, counts, and consequence copy with one internally consistent sample story across frames. The founding frame says six responses only if the flow actually contains six committed responses; otherwise use the real count or omit the number.

### Required V2 mobile frames and states
- Sign-in, registration, Arrival Letter, Today (new and returning), committed consequence, People roster, one person dossier, relationship history, Chronicle, notices, whispers, Decisions, Sect/Evolution, Annals, Realm, and Settings.
- Add states currently easy to miss: loading, genuinely empty, API error/retry, offline read-only, pending server action, insufficient Momentum, unavailable/review-only decision, contested evidence, no interpretation yet, milestone-gated destination, and sign-out/session expiry.
- For every action, make the transition explicit: click target, resulting screen/state, back/return path, and whether the server has committed the action. No dead-looking button that appears to mutate state.
- Give the offline state a persistent but quiet notice; disable mutations and state that no action was submitted. Do not imply edits will sync later.

### Responsive and accessibility deliverables
- Produce mobile 390 x 844, tablet 768, and desktop 1280 frames. Include desktop adaptations for Today, Decisions, Chronicle, and Sect/Evolution, not only a scaled phone screen.
- Show bottom navigation with safe-area padding on mobile and persistent sidebar on desktop. Verify long labels, scrolling, modal/sheet bounds, and keyboard focus.
- Include visible 44 x 44 minimum action targets, focus states, non-color-only status labels, readable contrast, and reduced-motion notes/variants.
- Include both parchment-primary and dark-alternate screens for Today and Decisions at minimum; document how the remaining components inherit theme tokens.

## 6. Components to generate

Build as Figma components with variants (state, theme, size):

1. **App shell**: mobile top header (sect name, Momentum badge, notification bell) + bottom nav (5 tabs, 44px, safe-area); desktop left sidebar with Momentum gauge.
2. **Primary / secondary / ghost / destructive buttons** (default, pressed, disabled, loading).
3. **Chronicle prose block** with drop cap option, source-event link, "read story chain" link.
4. **Person chip / avatar** (initials + portrait slot, role badge: Master, Elder, Disciple, Visitor, Envoy, Merchant; relationship badge with icon + label + direction).
5. **Event card** (type icon, date, headline, participants, consequence line).
6. **Decision card + confirmation bottom sheet** (server-reported cost and expected return, only when available, outcomes, risks, impacted groups; states: review, pending, committed success, error, insufficient Momentum, unavailable). Never invent a countdown or promise a return time the server did not provide.
7. **Person selector** (labelled `Research led by`; options incl. "No person assigned").
8. **Momentum meter** (progressbar, % label, track/fill).
9. **Timeline / evidence trail** (vertical, with support vs contradiction markers).
10. **Contested interpretation panel** (two or more candidate cards side by side on desktop, stacked on mobile, a "Contested" badge, evidence-type chips, scores, supporting/contradicting event links, contributing people). Never show a winner.
11. **Status states**: loading skeletons, empty ("The archive is waiting for events"), error with retry, offline banner, milestone-gated.
12. **Notification row** (unread dot, acknowledge/dismiss, batch select).
13. **Progression ladder** (Person -> Mastery -> Lineage -> School -> Tradition -> Sect Identity) as a horizontally scrollable path on mobile.
14. **Historical Site row/card (active alpha)**: show the API-provided site kind, origin family, lifecycle state, visibility scope, region ID, and profile-present indicator. Distinguish expedition-ready states (`declining`, `ruined`) from non-ready states. Do not expose private profile contents or invent a site name.
15. **Expedition form and receipt (active alpha)**: choose a ready site, leader, owned roster, and Split/Grouped strategy; submit online with an idempotency key; show submission receipt, pending state, returned blockers, or worker-resolved outcome. No client-side simulation or deterministic preview. A result links to the canonical consequence event.
16. **Fragment card (future)**: partial evidence (broken chronicle, inscription, rumor, testimony, half-burned manuscript) with completeness meter and verification status. Do not show it as active until an API producer and player route exist.

## 7. Screens to generate (mobile first, then desktop)

| Route | Screen | Must show |
| --- | --- | --- |
| /login, /register, /forgot-password, /session-expired | Auth | one primary action, keeper name + optional sect name, friendly errors, privacy-safe reset confirmation |
| (post-register) | Arrival Letter | ceremonial letter, five founding people, single continue action |
| / | Today | person-centered scene (2-3 characters, their concern), one status, one unresolved question, 2-3 response options, then consequence + relationship before/after + source link |
| /chronicles | Chronicle reader | daily narrative, agent journal entries, source events |
| /decisions | Daily Decisions | Momentum header, decision cards (Fund Sword Hall, Fund Beast Pavilion, Split Expedition, Grouped Cohort, Host Prestige Contest, Support Archive Research), review-only cards for unsupported ones, confirmation sheet |
| /agents, /agents/[id] | People & profile | roster, dossier, memories, relationship history |
| /relationships, /gossip | Social | relationship changes, gossip as lower-certainty signals |
| /story-chains/[id] | Story thread | root event -> steps -> outcome |
| /sect, /sect/evolution | Sect & evolution | identity name/stage/trend, propagation ladder, discovery moments, drift, **Memory Interpretations (contested/single/none/absent)** with evidence trail |
| /archive, /diplomacy | Annals & Realm | seasonal snapshots, epoch summary, treaties, rival sects, realm feed |
| /notifications | Inbox | paged list, unread, acknowledge/dismiss, batch actions |
| /settings | Settings | theme, restore orientation, sign out |
| /historical-sites | Historical Sites | recorded site facts, ready-state distinction, roster/strategy submission, pending/blocker/resolved expedition records, canonical consequence link |
| (future) | Fragments, Rediscovery, Scars, Contested/Legendary history | future concept only; no live route |

Also generate: a **first-time orientation** (3 steps: Read the chronicle -> Meet the people -> Respond and follow the consequence), and an **install-PWA prompt** and **offline** state for Today and Chronicles.

## 8. Era-gated navigation (important)

Navigation reveals with the sect's age so a new player is never overwhelmed:
- Day 1-2: Today, People
- Day 10: + Annals
- Day 20 / after founding chapter 6: + Decisions, Sect (evolution nested), Realm
Design the nav in all three states. Show a graceful "That chapter has not arrived" gated screen with the next required milestone and a single "Return to Today" action.

## 9. Voice, copy rules, and forbidden patterns

Use: recorded, surfaced, emerging, established, receding, drift, contested, "the record leaves the question unresolved".
Never use: unlocked, level up, build, class, loot, streak, grind, "you win".
Never show: client-calculated outcomes, hidden scores, a "winner" for a contested reading, countdowns invented client-side, or a pending action as if it were done.
No chat-style multiplayer UI; shared-world is expressed through events, treaties, rumors, and annals.

## 10. Visual direction for assets

- Ink-wash and paper texture, mist gradients, mountain silhouettes, lantern light, bamboo, seal-stamp (red cinnabar) accents. Jade for trust/progress, cinnabar for conflict, gold for discovery.
- Provide: app icon (maskable, 512/192), splash, empty-state illustrations (quiet archive, no events, no notifications), 21 small affinity glyphs (7 weapons: sword, spear, bow, blade, hammer, staff, dagger; 8 elements: fire, water, earth, wind, lightning, ice, wood, metal; 6 disciplines: beast, shadow, scholar, alchemy, formation, spirit), event-type icons (conflict, alliance, breakthrough, betrayal, discovery, ritual, training, death, diplomacy, trade, espionage, competition), site-state icons, seal/stamp motifs, portrait-placeholder system for characters (no fixed faces; modular so culture packs can reskin).
- Keep every asset culture-pack-swappable: provide a neutral base plus an ink-wash default skin.

## 11. November 2026 Frontend Migration Target

Target: migrate the current Next.js frontend progressively to the approved prototype direction and complete the agreed core-route redesign by **November 30, 2026**. Keep the existing App Router, API/BFF contracts, authentication, server-authoritative outcomes, and PWA behavior. This is a visual and interaction migration, not permission to replace working backend contracts or invent unsupported gameplay.

### Delivery sequence
- **Nov 2-6: foundation.** Approve V2 screens and component states; map Figma variables to CSS variables; implement parchment-primary/dark-alternate theme, typography, buttons, cards, safe-area layout, mobile bottom navigation, desktop sidebar, and one representative responsive shell.
- **Nov 9-13: first-session path.** Migrate sign-in/register presentation, Arrival Letter, Today, response/pending/committed/error states, and the consequence-to-person/chronicle path. Preserve existing auth and API behavior.
- **Nov 16-20: people and record.** Migrate People roster/profile, relationships, whispers, story threads, Chronicle, and Notices using existing data and provenance links.
- **Nov 23-27: management and history.** Migrate Decisions, Sect/Evolution, Annals/Archive, Realm/Diplomacy, and Settings. Keep age-gated navigation and unsupported actions honest.
- **Nov 30: release gate.** Complete responsive/accessibility review, route-by-route behavior parity, PWA offline and session checks, focused Playwright coverage, and rollback readiness. Resolve any blocker rather than presenting an unimplemented surface as live.

### Migration acceptance gates
- Every existing route remains reachable and preserves its current authentication, ownership, CSRF, idempotency, and error semantics.
- No visual control claims a mutation succeeded until a successful server response confirms it; offline mutations remain disabled.
- All primary routes work at 390, 768, and 1280 widths with no clipped text/actions, safe-area overlap, or inaccessible navigation.
- Parchment and dark themes meet contrast checks; keyboard focus, reduced motion, labels, and status meanings are explicit.
- No private site evidence is cached. Keep the active `/historical-sites` route owner-scoped and online-only, and preserve the API's pending/blocker/resolved states. Do not add private profile contents to shared or offline caches.
- Staged rollout: compare each migrated route with current behavior, run its targeted tests, then enable it. Keep the previous route/component available for rollback until the redesigned route passes its gate.

## 12. Deliverables requested from Figma AI

1. Updated V2 prototype in the existing file, retaining the approved parchment/ink-green art direction.
2. Design system page: semantic variables, type scale, spacing, components and states, with parchment primary and dark alternate.
3. Mobile viewport frames (390 x 844) for the screens and states in section 7; make scroll behavior clear rather than extending the only phone frame vertically.
4. Tablet (768) and desktop (1280) adaptations of Today, Decisions, Sect/Evolution, and Chronicle.
5. Clickable, inspectable core flow: Arrival Letter -> Today -> response -> pending -> server-confirmed consequence -> People -> Chronicle, including back paths and failure/offline states.
6. Asset sheet from section 10 with export names, formats, and sizes; provide CSS/Tailwind-friendly exports where possible.
7. Route/component handoff map to existing Next.js routes and existing API-backed behaviors; explicitly label unsupported/future concepts.
8. A short list of components or motion effects that cannot be built with CSS variables + Tailwind, so engineering can scope alternatives before November implementation.
