# Emergent Sect Identity

This design extends the existing sect evolution system instead of adding a separate identity subsystem. Identity is never selected manually. It emerges from the same deterministic signals already used by sect evolution: disciple behavior, elder ambitions, traditions reinforced by memory and story chains, player-facing decisions expressed through goals and actions, and canonical event history.

## 1. Tradition Scores

- Tradition scores are derived from existing mastery state, not stored in a new progression loop.
- Each mastery receives a visible derived tradition score built from:
  - current mastery score
  - recency of reinforcement
  - stage bonus
  - short-term reinforcement bonus
  - opposition penalty from rival traditions
- Composite identities derive a composite tradition score from:
  - lower of the two supporting tradition scores
  - balance bonus when both are close
  - pair reinforcement bonus
  - pair stage bonus

## 2. Growth Formulas

- Growth continues to come from existing sect evolution signals:
  - disciple and elder goals
  - memory hooks
  - story-chain steps
  - canonical conflict, promotion, friendship, betrayal, and challenge history
- Alpha formulas:
  - mastery tradition score = mastery score + recency bonus + stage bonus + reinforcement bonus - opposition penalty
  - composite tradition score = min(supporting traditions) + balance bonus + pair reinforcement bonus + pair stage bonus
- Existing decay remains the base decay system. Identity changes through mastery decay and counter-pressure, not a second decay loop.

## 3. Discovery Events

- Existing discovery events remain:
  - `mastery`
  - `mastery_drift`
  - `composite`
  - `composite_drift`
- New identity-level events added:
  - `identity`
  - `identity_drift`
- Identity events materialize only on meaningful transitions:
  - discovered threshold reached
  - established threshold reached
  - public identity changed
  - prior discovered identity drifted below public recognition

## 4. Sect Evolution Rules

- Dominant traditions are ranked from derived tradition scores.
- Composite identity can become active only when the top two traditions are both at least strong.
- Composite identity wins only when it meaningfully exceeds the best single-tradition identity.
- While the composite remains active, it reinforces the supporting school signal so the identity feels historically sticky rather than purely cosmetic.
- If the support pattern fades or a newer identity emerges, the system emits canonical `composite_drift` events and the public label recedes without creating a separate progression loop.
- Long-term public recognition now reinforces school and tradition persistence through repeated recognition-oriented events, while routine simulation passes apply a slow historical drift that erodes the same signal when attention fades.
- Mastery identity remains reversible and can be displaced by later history.
- Public naming requires discovered or established stage.

## 5. Identity Naming Rules

- Composite names stay curated and deterministic.
- Single-tradition names use stable generic labels:
  - Sword Tradition
  - Fire Tradition
  - Beast Tradition
  - Shadow Tradition
  - Scholarly Tradition
  - Diplomatic Tradition
  - Alchemical Tradition
  - Defensive Tradition
- Alpha does not synthesize custom proper nouns.

## 6. Chronicle Integration

- Chronicle overlays now prefer the active identity name when the identity is publicly discovered.
- Canonical identity events remain the strongest chronicle anchor.
- Before discovery, chronicles describe identity as an emerging pattern rather than a fixed name.

## 7. Database Changes

Alpha implementation uses the existing `sects.evolution_identity_summary` JSON field.

New JSON fields:

- `identity_key`
- `identity_kind`
- `identity_name`
- `tradition_score`
- `support_masteries`
- `tradition_scores`

No new table or migration is required for alpha because the persistence model already supports additive JSON payload evolution.

## 8. Alpha Version

- Implemented on top of current sect evolution scoring and discovery event flow.
- Uses existing deterministic inputs only.
- Persists one active identity plus supporting tradition scores.
- Surfaces identity fields through existing API and chronicle layers.
- Keeps specialization, evolution, and narrative boundaries intact.

## 9. Beta Version

- Add richer public-recognition pressure from rival sects and region reputation.
- Persist ranked identity candidates for deeper analytics and UI.
- Add culture-pack presentation variants for identity naming without affecting simulation rules.
- Consider dedicated identity history projections only if JSON summary and canonical event timeline become insufficient.
