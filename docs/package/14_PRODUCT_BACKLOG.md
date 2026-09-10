# Product Backlog

## Purpose

This backlog contains 140 user stories organized by epic, priority, effort, and value.

## Scale

- Priority: P0, P1, P2, P3
- Effort: S, M, L, XL
- Value: 1 to 5

## Delivery Snapshot (2026-09-07)

Implemented backlog slices in current branch:

- Story 8 (player milestone notifications) is delivered at MVP depth through a sect evolution inbox with unread summary, server-backed paging, and persisted batch acknowledge/dismiss state.
- Stories 105, 108, 110, 111, 113, and 115 are delivered at MVP depth through deterministic hidden-affinity scoring, thresholding, and canonical event materialization.
- Stories 106, 107, 109, 112, and 114 are delivered at MVP depth through evolution read APIs, identity timeline, trend summaries, and chronicle reveal behavior.

Remaining backlog around these slices focuses on UI polish, extended player controls, and broader cross-system balancing rather than first-pass notification consumption or core mechanics.

Long-term product framing:

- Chronicles of the Unknown is an AI-powered sect management simulator.
- It is not a fitness app.
- It is not a pure resource optimization simulator.
- Real-world activity is a progression catalyst only.
- The primary retention question is "What happened today?"
- Sect identity must emerge naturally from people, institutions, and history rather than direct class selection.
- Momentum must remain optional leverage and must never become a hard energy gate.
- Daily meaningful play must remain possible in 10 to 30 minutes without mandatory walking.
- Longer sessions should increase understanding and strategic flexibility, not overwhelming power.

Top remaining closed-alpha execution gap:

- production rollout proof and runbook consumption of worker/outbox/retention dashboards, alert thresholds, and environment-correctness gates
- detailed design: `docs/architecture/worker-execution-plane-closed-alpha.md`

Closed-alpha minimum-scope execution and exact prioritized item set are tracked in:

- `docs/package/18_CLOSED_ALPHA_EXECUTION_PLAN.md`

That plan defines:
- priority matrix by impact/effort/risk reduction
- next sprint and next three sprint sequencing
- exact launch backlog IDs and definition of done
- alpha and production readiness checklists
- postponed features and debt boundaries
- stop-building point for feature freeze

| ID | Epic | User Story | Priority | Effort | Value |
|---|---|---|---|---|---|
| 1 | Player Foundation | As a player, I want to found a sect with a name and soft tendency so progression can begin without locking identity. | P0 | S | 5 |
| 2 | Player Foundation | As a player, I want my account to persist across sessions so my sect history is durable. | P0 | M | 5 |
| 3 | Player Foundation | As a player, I want to see my current Momentum balance so I understand my options. | P0 | S | 5 |
| 4 | Player Foundation | As a player, I want a daily summary on login so I know what happened while away. | P0 | M | 5 |
| 5 | Player Foundation | As a player, I want to rename my sect so it reflects my fantasy. | P2 | S | 3 |
| 6 | Player Foundation | As a player, I want a starter tutorial so I can understand Momentum and sect growth. | P1 | M | 4 |
| 7 | Player Foundation | As a player, I want a profile page so I can review my progression and milestones. | P2 | M | 3 |
| 8 | Player Foundation | As a player, I want a notification when my sect reaches a major milestone so I return promptly. | P1 | M | 4 |
| 9 | Player Foundation | As a player, I want account recovery support so I do not lose long-term progress. | P1 | M | 4 |
| 10 | Player Foundation | As a player, I want my timezone respected in daily reports so the world feels consistent. | P2 | M | 3 |
| 11 | Activity Ingestion | As a player, I want walking to generate Momentum so daily movement advances my sect. | P0 | S | 5 |
| 12 | Activity Ingestion | As a player, I want running to generate more Momentum than walking so exertion matters. | P1 | S | 4 |
| 13 | Activity Ingestion | As a player, I want cycling to count toward progression so different exercise styles are supported. | P1 | M | 4 |
| 14 | Activity Ingestion | As a player, I want gym workouts to convert into Momentum so strength training has value. | P1 | M | 4 |
| 15 | Activity Ingestion | As a player, I want quest completions to grant Momentum so in-game effort complements real-world activity. | P1 | M | 4 |
| 16 | Activity Ingestion | As a player, I want challenge completions to generate bonus Momentum so special play sessions feel meaningful. | P2 | M | 3 |
| 17 | Activity Ingestion | As a player, I want duplicate activity submissions rejected so progress remains fair. | P0 | M | 5 |
| 18 | Activity Ingestion | As a player, I want my submitted activity history visible so I can trust the system. | P2 | M | 3 |
| 19 | Activity Ingestion | As a player, I want delayed sync handling so offline device activity still counts later. | P2 | L | 4 |
| 20 | Activity Ingestion | As a product owner, I want normalization rules configurable so live tuning is possible. | P1 | M | 4 |
| 21 | Momentum Economy | As a player, I want Momentum allocation choices so I can shape sect priorities. | P0 | M | 5 |
| 22 | Momentum Economy | As a player, I want to invest Momentum into my cultivation so personal growth competes with sect needs. | P1 | M | 4 |
| 23 | Momentum Economy | As a player, I want to invest Momentum into disciples so promising agents can advance faster. | P1 | M | 4 |
| 24 | Momentum Economy | As a player, I want to invest Momentum into buildings so my sect gains long-term leverage. | P0 | M | 5 |
| 25 | Momentum Economy | As a player, I want to fund expeditions so my sect can pursue discovery while I am away. | P2 | L | 4 |
| 26 | Momentum Economy | As a player, I want to fund research so new doctrines, schools, and traditions can take shape over time. | P2 | L | 4 |
| 27 | Momentum Economy | As a player, I want clear insufficient-Momentum messaging so failed actions are understandable. | P0 | S | 5 |
| 28 | Momentum Economy | As a designer, I want a reserve bucket so sect collapse from overspending is less abrupt. | P1 | M | 4 |
| 29 | Momentum Economy | As a product manager, I want Momentum sink telemetry so economy tuning is measurable. | P1 | M | 4 |
| 30 | Momentum Economy | As an engineer, I want Momentum updates evented so economy changes are auditable. | P0 | M | 5 |
| 31 | Sect Growth | As a player, I want sect tiers so progress feels organizational as well as personal. | P1 | M | 4 |
| 32 | Sect Growth | As a player, I want building upgrades so I can specialize my sect strategy. | P0 | M | 5 |
| 33 | Sect Growth | As a player, I want the training hall to improve martial growth so infrastructure changes behavior. | P1 | S | 4 |
| 34 | Sect Growth | As a player, I want the library to unlock knowledge advantages so scholars matter. | P2 | M | 3 |
| 35 | Sect Growth | As a player, I want the treasury to support larger Momentum reserves so risk management matters. | P2 | M | 3 |
| 36 | Sect Growth | As a player, I want sect policies so I can express aggressive or cautious leadership. | P2 | L | 4 |
| 37 | Sect Growth | As a player, I want to review sect-wide strengths and weaknesses so planning is easier. | P1 | M | 4 |
| 38 | Sect Growth | As a player, I want territories to unlock external expansion so the world feels larger. | P3 | XL | 3 |
| 39 | Sect Growth | As an engineer, I want sect snapshots for simulation so agent decisions stay bounded. | P1 | M | 4 |
| 40 | Sect Growth | As a designer, I want sect prestige to affect rival attention so growth has consequences. | P2 | M | 4 |
| 41 | Agent Simulation | As a player, I want disciples to act autonomously so my sect feels alive while I am away. | P0 | L | 5 |
| 42 | Agent Simulation | As a player, I want elders to mentor disciples so hierarchy matters. | P1 | M | 4 |
| 43 | Agent Simulation | As a player, I want guards to investigate threats so defense feels active. | P1 | M | 4 |
| 44 | Agent Simulation | As a player, I want wandering cultivators to appear so the world feels porous and surprising. | P2 | L | 4 |
| 45 | Agent Simulation | As a player, I want agents to train based on goals so growth feels coherent. | P0 | M | 5 |
| 46 | Agent Simulation | As a player, I want agents to explore when opportunities arise so discoveries emerge naturally. | P1 | M | 4 |
| 47 | Agent Simulation | As a player, I want agents to challenge rivals so conflicts are not manually scripted. | P1 | M | 4 |
| 48 | Agent Simulation | As a player, I want agents to betray when conditions justify it so the world has tension. | P2 | L | 4 |
| 49 | Agent Simulation | As an engineer, I want deterministic tie-breaking so simulation remains replayable. | P0 | M | 5 |
| 50 | Agent Simulation | As a designer, I want agent roles to influence legal actions so populations feel differentiated. | P1 | M | 4 |
| 51 | Relationship System | As a player, I want friendships to form through shared action so social bonds feel earned. | P0 | M | 5 |
| 52 | Relationship System | As a player, I want rivalries to deepen over repeated conflict so grudges matter. | P0 | M | 5 |
| 53 | Relationship System | As a player, I want mentorship to accelerate growth so social structure has strategic value. | P1 | M | 4 |
| 54 | Relationship System | As a player, I want loyalty to influence betrayal risk so politics matter. | P1 | M | 4 |
| 55 | Relationship System | As a player, I want trust to shape cooperation so allies feel distinct from mere neutrals. | P1 | M | 4 |
| 56 | Relationship System | As a player, I want relationship transitions called out in reports so drama is visible. | P1 | S | 4 |
| 57 | Relationship System | As a designer, I want explicit mentor and disciple roles so social asymmetry is supported. | P1 | M | 4 |
| 58 | Relationship System | As an engineer, I want directional relationship rows so asymmetric opinions are represented. | P0 | M | 5 |
| 59 | Relationship System | As a narrative designer, I want relationship changes to feed chronicle selection so stories stay personal. | P2 | M | 4 |
| 60 | Relationship System | As a product owner, I want relationship telemetry so churn in social drama can be tuned. | P2 | M | 3 |
| 61 | Memory System | As a player, I want agents to remember betrayals so the world feels historically grounded. | P0 | M | 5 |
| 62 | Memory System | As a player, I want agents to remember triumphs so success affects future confidence. | P1 | M | 4 |
| 63 | Memory System | As a player, I want memories to decay naturally so agents can change over time. | P1 | M | 4 |
| 64 | Memory System | As a player, I want important memories to last longer so dramatic events feel durable. | P1 | M | 4 |
| 65 | Memory System | As a designer, I want memory replay counts so repeated recall changes future behavior. | P1 | M | 4 |
| 66 | Memory System | As an engineer, I want source events linked to memories so decisions can be explained. | P0 | M | 5 |
| 67 | Memory System | As a narrative designer, I want memory summaries for journals so personal stories are coherent. | P2 | M | 4 |
| 68 | Memory System | As a player, I want traumatic memories to affect caution so survival has emotional residue. | P2 | M | 4 |
| 69 | Memory System | As a player, I want bond memories to strengthen rescue behavior so friendships feel meaningful. | P2 | M | 4 |
| 70 | Memory System | As a product owner, I want memory volume capped intelligently so storage and story costs stay controlled. | P1 | M | 4 |
| 71 | Skill System | As a player, I want disciples to gain skill XP so progress is visible and specialized. | P0 | M | 5 |
| 72 | Skill System | As a player, I want Iron Palm available at launch so martial growth has a clear baseline. | P0 | S | 5 |
| 73 | Skill System | As a player, I want Wind Step available at launch so mobility specialization exists early. | P0 | S | 5 |
| 74 | Skill System | As a player, I want Stone Body available at launch so defensive specialization exists early. | P0 | S | 5 |
| 75 | Skill System | As a player, I want skill mutations so advanced disciples feel unique. | P1 | L | 4 |
| 76 | Skill System | As a player, I want mentor relationships to influence skill growth so teaching matters. | P2 | M | 4 |
| 77 | Skill System | As a designer, I want category-based skills so future content expansion stays organized. | P1 | M | 4 |
| 78 | Skill System | As an engineer, I want deterministic XP thresholds so testing and tuning are simple. | P0 | S | 5 |
| 79 | Skill System | As a player, I want skill-based events in reports so disciple identity is legible. | P2 | M | 3 |
| 80 | Skill System | As a product owner, I want top-skill telemetry so balance outliers are discoverable. | P2 | M | 3 |
| 81 | Event Engine | As an engineer, I want append-only world events so simulation history is auditable. | P0 | L | 5 |
| 82 | Event Engine | As an engineer, I want causation and correlation IDs so event chains can be traced. | P1 | M | 4 |
| 83 | Event Engine | As a player, I want training events surfaced in reports so growth feels active. | P1 | S | 4 |
| 84 | Event Engine | As a player, I want breakthrough events celebrated so major progress feels significant. | P1 | S | 4 |
| 85 | Event Engine | As a player, I want exploration events to surface discoveries so expeditions matter. | P2 | M | 4 |
| 86 | Event Engine | As an engineer, I want replayable projections so read models can be rebuilt safely. | P1 | L | 4 |
| 87 | Event Engine | As a product owner, I want event analytics so retention and drama density can be measured. | P2 | M | 3 |
| 88 | Event Engine | As an operator, I want outbox dispatch reliability so no important events disappear downstream. | P0 | L | 5 |
| 89 | Event Engine | As a designer, I want visible event taxonomies so new content can be added consistently. | P2 | S | 3 |
| 90 | Event Engine | As a narrative designer, I want event severity scoring so story selection stays cost-efficient. | P1 | M | 4 |
| 91 | Narrative AI | As a player, I want a daily sect chronicle so I understand what happened while away. | P0 | M | 5 |
| 92 | Narrative AI | As a player, I want multiple writing styles so chronicles can match my preferred tone. | P2 | M | 3 |
| 93 | Narrative AI | As a player, I want localized chronicles so the story is readable in my language. | P2 | L | 4 |
| 94 | Narrative AI | As a player, I want agent journals so important disciples feel personal. | P2 | M | 4 |
| 95 | Narrative AI | As a player, I want short dialogue snippets so inspecting agents feels alive. | P3 | M | 3 |
| 96 | Narrative AI | As an engineer, I want AI prompts isolated from gameplay rules so determinism is protected. | P0 | S | 5 |
| 97 | Narrative AI | As a product owner, I want token budgets by narrative type so costs remain predictable. | P1 | M | 4 |
| 98 | Rival Sects | As a player, I want rival sect diplomacy so external politics affect my planning. | P1 | L | 4 |
| 99 | Rival Sects | As a player, I want rival sect espionage so guards and investigations matter. | P2 | L | 4 |
| 100 | Rival Sects | As a player, I want public competition with rival sects so prestige conflicts create memorable events. | P2 | L | 4 |
| 101 | World Interaction | As a player, I want my sect to interact with other players' simulations and sects so the world feels shared and contested. | P1 | L | 5 |
| 102 | World Interaction | As a player, I want diplomatic and trade exchanges with other sects so my strategy includes diplomacy as well as combat. | P1 | L | 4 |
| 103 | World Interaction | As a player, I want espionage and prestige contests against other sects so rivalry has strategic depth beyond isolated progression. | P2 | L | 4 |
| 104 | Sect Evolution | As a player, I want repeated priorities to reveal emergent masteries so my sect feels shaped by history. | P0 | L | 5 |
| 105 | Sect Evolution | As a player, I want mastery progress to be visible as a discovery path so I can understand what my sect is becoming. | P1 | M | 4 |
| 106 | Sect Evolution | As a player, I want to shift my sect toward a different mastery through new behavior so evolution stays flexible. | P1 | M | 4 |
| 107 | Sect Evolution | As a designer, I want hidden affinity thresholds so mastery unlocks feel earned rather than random. | P0 | M | 5 |
| 108 | Sect Evolution | As a narrative designer, I want mastery discovery moments in chronicles so long-term identity is readable. | P1 | M | 4 |
| 109 | Sect Evolution | As an engineer, I want mastery derivation from existing events so the system stays deterministic. | P0 | M | 5 |
| 110 | Sect Evolution | As a player, I want compatible masteries to combine naturally so my sect can become a hybrid tradition. | P0 | L | 5 |
| 111 | Sect Evolution | As a player, I want the game to reveal composite identities like Blazing Blade Sect or Imperial Advisors so combinations feel earned. | P1 | M | 4 |
| 112 | Sect Evolution | As a designer, I want combo identities to emerge from sustained reinforcement so they do not feel random. | P0 | M | 5 |
| 113 | Sect Evolution | As a narrative designer, I want combination discovery moments in chronicles so hybrid identities are emotionally rewarding. | P1 | M | 4 |
| 114 | Sect Evolution | As an engineer, I want combo identities derived from existing events so the system remains deterministic. | P0 | M | 5 |
| 115 | Sect Evolution | As a player, I want personal insights to spread into lineages and schools so sect identity feels inherited rather than chosen. | P1 | L | 5 |
| 116 | Sect Evolution | As a player, I want traditions to compete for sect influence so funding and promotion choices create tension. | P1 | M | 5 |
| 117 | Narrative AI | As a player, I want gossip to surface hidden tensions so I am curious before I open the full chronicle. | P1 | M | 5 |
| 118 | Sect Growth | As a player, I want schools and institutions to preserve knowledge so buildings feel historically meaningful. | P1 | L | 4 |
| 119 | Mobile Activity Integration | As a player, I want Android Health Connect step imports so my real-world walking can sync without manual entry. | P1 | L | 4 |
| 120 | Mobile Activity Integration | As a player, I want Apple HealthKit step imports so iPhone activity feeds progression through the same trusted backend path. | P1 | L | 4 |
| 121 | Mobile Activity Integration | As a player, I want duplicate and overlapping mobile activity imports reconciled safely so multi-device sync stays fair. | P0 | L | 5 |
| 122 | Mobile Activity Integration | As a player, I want bounded historical step imports so reconnecting a device does not miss recent activity. | P2 | M | 3 |
| 123 | Mobile Activity Integration | As an operator, I want fraud signals and quarantine review for suspicious health imports so Momentum remains trustworthy. | P0 | L | 5 |
| 124 | Mobile Activity Integration | As a player, I want offline sync recovery and device-switch continuity so changing phones does not double-credit or lose activity. | P1 | L | 4 |
| 125 | Momentum Economy | As a player, I want a baseline daily Momentum grant so I can complete core daily play without walking. | P0 | S | 5 |
| 126 | Momentum Economy | As a player, I want activity Momentum to use soft caps so active play helps without creating runaway advantage. | P0 | M | 5 |
| 127 | Momentum Economy | As a player, I want overflow Momentum to convert into side-value flexibility tokens so extra activity stays meaningful without becoming mandatory power. | P1 | M | 4 |
| 128 | Momentum Economy | As a player, I want reserve and active Momentum pools so one bad day does not block my daily loop. | P1 | M | 4 |
| 129 | Session Design | As a casual player, I want a 5 to 15 minute quick session path so I can leave satisfied after core decisions. | P0 | M | 5 |
| 130 | Session Design | As an average player, I want a 20 to 30 minute standard session path so I can engage strategy without overload. | P0 | M | 5 |
| 131 | Session Design | As an engaged player, I want deeper optional actions that improve planning and context rather than direct power spikes. | P1 | M | 4 |
| 132 | Session Design | As a player, I want always-available meaningful actions so I never feel forced to wait to play. | P0 | M | 5 |
| 133 | Retention Analytics | As a product owner, I want D1, D7, D30, and D90 retention sliced by session style so balancing decisions are evidence-driven. | P1 | M | 4 |
| 134 | Retention Analytics | As a liveops owner, I want no-wait telemetry that tracks available meaningful actions after primary spend so session dead-ends are detectable. | P1 | M | 4 |
| 135 | Mobile Activity Integration | As an operator, I want suspicious step spikes quarantined for delayed settlement so anti-cheat review does not punish normal users. | P0 | M | 5 |
| 136 | Mobile Activity Integration | As a player, I want transparent activity trust status so I understand when submitted steps are provisional versus settled. | P1 | M | 4 |
| 137 | Diplomacy and Social | As a player, I want social and diplomatic participation bonuses that improve opportunity breadth without raw power inflation. | P2 | M | 3 |
| 138 | Narrative AI | As a player, I want high-signal daily summaries tailored to session length so short sessions remain satisfying. | P1 | M | 4 |
| 139 | Frontend UX | As a player, I want clear baseline-versus-activity Momentum breakdowns so fairness is visible and trusted. | P1 | S | 4 |
| 140 | World Interaction | As a player, I want discovery and rivalry loops to remain accessible even with low activity days so I stay connected to world history. | P1 | M | 4 |

## Sprint Slice: Stories 125-140 (Momentum 2.0, no-wait session design, and trust controls)

This slice is sized for a single two-week implementation sprint. It closes the gap between the current resource model and the no-wait, optional-Momentum, living-realm retention target.

### Delivery goal

- guarantee a complete daily loop without requiring walking or a long session
- preserve fairness by separating baseline Momentum from activity-derived leverage
- keep active players rewarded with flexibility and strategic depth rather than raw power spikes
- make trust, anti-cheat, and retention telemetry visible to product and ops

### Implementation slice plan

| Story IDs | Scope | Owner | Estimate | Notes |
|---|---|---|---|---|
| 125, 128, 139 | Baseline grant, reserve/active buckets, and UI clarity | PM + Backend + Frontend | 5d | The contract for daily baseline Momentum and user-facing split between activity and safety margins is defined here. |
| 126, 127 | Soft-cap activity yields and overflow conversion tokens | Backend + Product | 4d | Keeps activity leverage optional and avoids runaway power normalization. |
| 129, 130, 131, 132 | Casual, standard, and deep-session flows | Product + Frontend + Backend | 6d | Defines the no-wait action surfaces and session-length-aware experience. |
| 133, 134 | D1/D7/D30/D90 retention and no-wait telemetry | Product + Analytics + Backend | 3d | Enables evidence-based tuning of daily loop quality and dead-end detection. |
| 123, 135, 136 | Trust signals, quarantine, and settled/provisional states | Mobile Integration + Ops + Backend | 4d | Prevents suspicious spikes and improves player transparency. |
| 137 | Social and diplomatic participation bonus | Product + Backend | 2d | Keeps social interaction meaningful without inflating direct power. |
| 138 | Session-length-aware daily summary | Narrative AI + Frontend | 3d | Makes short sessions satisfying while preserving the same canonical truth. |
| 140 | Low-activity discovery and rivalry access | World Systems + Backend + Frontend | 3d | Ensures realm continuity remains visible even on quiet days. |

### Owner map

- Product owner: product and design leads define fairness and no-wait policy
- Backend owner: simulation and momentum economy service owners own canonical accounting, soft caps, trust state, and event emission
- Frontend owner: dashboard and session UX owners deliver baseline-vs-activity clarity and no-wait actions
- Mobile ops owner: health import trust and quarantine path for suspicious activity
- Narrative AI owner: short-form, session-length-aware daily summary and signal prioritization

### Execution sequence

1. Land the canonical momentum contracts and baseline grant logic first, because everything else depends on trustable active/reserve semantics.
2. Ship the session path and UI clarity second so players can see the fairness story and complete a daily loop without waiting.
3. Deliver telemetry and trust corrections third so the sprint closes with measurable retention and safe anti-fraud coverage.
4. Finish with narrative and world discovery polish to keep low-activity players emotionally connected to the realm and to their sect history.

### Definition of done for the slice

- baseline daily Momentum is granted even when no walking activity is recorded
- soft caps and overflow conversion are deterministic and replay-safe
- 5-to-15-minute, 20-to-30-minute, and 30-to-90-minute session paths all feel meaningful
- D1/D7/D30/D90 retention metrics are captured by session style and no-wait signal quality
- suspicious activity is quarantined and shown as provisional to players
- discoverability and rivalry loops remain available on low-activity days without bypassing fairness