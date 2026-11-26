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
- Historical-site UI may read authenticated `/api/v1/sects/{sect_id}/historical-sites` and submit leader/roster/strategy to `/api/v1/sects/{sect_id}/historical-sites/{site_id}/expeditions`; keep both online-only and uncached. A 202 is a pending submission receipt, not an expedition outcome or committed discovery.
- Do not design a completed expedition screen as live until persisted site difficulty/affinity/artifact/investigation facts and reproducible agent resolver inputs exist; current submissions stay pending.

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
7. **History evidence**: Sect Evolution renders Memory interpretations only from the authenticated evolution response; keep candidate provenance and contested/absent states explicit, with links restricted to returned canonical IDs.
8. **PWA boundaries**: Offline behavior is read-only; never queue site/expedition mutations or cache private evidence. The current service worker caches some user-scoped reads origin-wide, so account partitioning and logout purge must be hardened before claiming private-data isolation or adding site caches.
9. **Prototype migration**: Preserve the approved parchment/ink-green visual language. Use 390 x 844 as the mobile viewport (scroll within the frame), add honest loading/pending/committed/error/offline/gated states, and label future site/expedition flows as unavailable. Figma is a visual reference; canonical behavior comes from `docs/architecture/frontend-living-chronicle-implementation-plan.md` and existing APIs.

## Visual Quality Pass

- Start from the screen's player goal, real content, and primary action. Give the layout a clear hierarchy and a deliberate point of emphasis instead of defaulting to a stack of interchangeable cards.
- Keep one coherent visual system: use the approved palette, type scale, spacing, and shared components. Add distinctive treatment only where it supports the screen's content or Wuxia's established visual direction.
- Prefer real, supplied product assets when they clarify the feature. Do not invent screenshots, quotations, metrics, character facts, or other evidence; avoid decorative imagery that competes with the task.
- Keep motion subtle and useful. Do not add scroll-jacking, autoplay loops, or motion that hides content; honor `prefers-reduced-motion` and preserve visible focus states.
- Inspect the rendered page in a real browser at the 390 x 844 mobile viewport and a relevant desktop viewport. Check hierarchy, spacing, clipping/overflow, touch targets, responsive states, and whether the visual emphasis matches the actual task. Use the existing Playwright visual or behavior tests where they cover the changed surface.
- Visual polish never overrides accessibility, product truth, or the server-authoritative state contract. If a desired visual treatment obscures a state or source, change the treatment.

These are selective, project-specific adaptations informed by [taste-skill](https://github.com/leonxlnx/taste-skill). Its landing-page-specific prescriptions and bundled scripts/assets are not part of this project workflow.
