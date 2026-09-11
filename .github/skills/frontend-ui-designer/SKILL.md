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
- aligning screen typography, color palette, and visual contrast with the Living Sect design system
- debugging Next.js App Router layout issues, manifest conflicts, or CSRF origin checks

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
