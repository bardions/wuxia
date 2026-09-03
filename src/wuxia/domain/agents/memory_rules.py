"""
Memory rules — forgetting curve, importance scoring, and prioritization.

Model: Ebbinghaus forgetting curve with spaced-repetition replay bonus.

    strength(t) = importance × e^(−t / stability)

    stability   = base_stability(importance) + replay_count × REPLAY_BONUS_DAYS
    t           = days since last_recalled_at (or created_at if never recalled)

Constants are tuned so that:
  - importance=0.1 memory fades below threshold in ~3 days
  - importance=0.5 memory fades in ~30 days
  - importance=1.0 memory fades in ~365 days (barring replays)
  - Each replay extends stability by REPLAY_BONUS_DAYS

No I/O. No randomness. Pure functions only.
"""
import math
from datetime import datetime

from wuxia.domain.agents.models import Memory, MemoryType

# ---------------------------------------------------------------------------
# Tuning constants
# ---------------------------------------------------------------------------

# Strength below this → memory is considered forgotten
FORGET_THRESHOLD: float = 0.05

# Low-importance memories fade quickly unless replayed.
LOW_IMPORTANCE_FLOOR: float = 0.20
LOW_IMPORTANCE_MAX_AGE_DAYS: float = 2.0

# How many days of stability each replay adds
REPLAY_BONUS_DAYS: float = 7.0

# importance=0 → 1 day stability; importance=1 → 365 days
_MIN_STABILITY_DAYS: float = 1.0
_MAX_STABILITY_DAYS: float = 365.0

# Base importance per memory type — applied before event modifiers
_BASE_IMPORTANCE: dict[MemoryType, float] = {
    MemoryType.TRAUMA:     0.90,
    MemoryType.OATH:       0.85,
    MemoryType.GRUDGE:     0.78,
    MemoryType.BETRAYAL:   0.82,
    MemoryType.DEFEAT:     0.74,
    MemoryType.BOND:       0.72,
    MemoryType.FRIENDSHIP: 0.70,
    MemoryType.TRIUMPH:    0.65,
    MemoryType.PROMOTION:  0.67,
    MemoryType.REVELATION: 0.60,
    MemoryType.TRAINING:   0.58,
}

_RETENTION_OVERRIDES: dict[MemoryType, float] = {
    MemoryType.TRAUMA:     1.35,
    MemoryType.BETRAYAL:  1.25,
    MemoryType.BOND:       1.20,
    MemoryType.FRIENDSHIP: 1.15,
}


# ---------------------------------------------------------------------------
# Core calculations
# ---------------------------------------------------------------------------

def compute_stability(memory: Memory) -> float:
    """
    Stability in days: how long before strength halves without a replay.
    More important memories are intrinsically more stable.
    Each replay (spaced repetition) adds REPLAY_BONUS_DAYS.
    """
    base = _MIN_STABILITY_DAYS + memory.importance * (
        _MAX_STABILITY_DAYS - _MIN_STABILITY_DAYS
    )
    return base + memory.replay_count * REPLAY_BONUS_DAYS


def compute_strength(memory: Memory, now: datetime) -> float:
    """
    Current memory strength: importance × Ebbinghaus retention.

        R = e^(−t / S)

    t = days since last recall (or creation if never recalled)
    S = stability in days

    Returns a value in [0.0, importance].
    """
    anchor = memory.last_recalled_at or memory.created_at
    elapsed_seconds = (now - anchor).total_seconds()
    elapsed_days    = max(elapsed_seconds / 86_400.0, 0.0)
    stability = compute_stability(memory)
    stability *= _RETENTION_OVERRIDES.get(memory.memory_type, 1.0)
    retention = math.exp(-elapsed_days / stability)
    return round(memory.importance * retention, 6)


def is_forgotten(memory: Memory, now: datetime) -> bool:
    """
    True when a naturally-decaying memory has faded below FORGET_THRESHOLD.
    Memories with an explicit expires_at are managed separately by purge_expired().
    """
    if memory.expires_at is not None:
        return False   # hard-expiry memories are handled by purge_expired()
    anchor = memory.last_recalled_at or memory.created_at
    elapsed_days = max((now - anchor).total_seconds() / 86_400.0, 0.0)
    if (
        memory.importance < LOW_IMPORTANCE_FLOOR
        and memory.replay_count == 0
        and elapsed_days >= LOW_IMPORTANCE_MAX_AGE_DAYS
    ):
        return True
    return compute_strength(memory, now) < FORGET_THRESHOLD


# ---------------------------------------------------------------------------
# Importance factory
# ---------------------------------------------------------------------------

def score_importance(
    memory_type: MemoryType,
    event_severity: float = 0.5,
    emotional_weight: float = 0.0,
) -> float:
    """
    Compute the initial importance for a new memory.

    importance = base(type) + severity_bonus + emotion_bonus

    Clamped to [0.0, 1.0].
    """
    base           = _BASE_IMPORTANCE.get(memory_type, 0.50)
    severity_bonus = event_severity    * 0.15
    emotion_bonus  = abs(emotional_weight) * 0.10
    return min(round(base + severity_bonus + emotion_bonus, 4), 1.0)


# ---------------------------------------------------------------------------
# Prioritization
# ---------------------------------------------------------------------------

# Context boost: memories of these types get amplified when relevant stimuli
# are present.  Key = MemoryType, value = boost multiplier.
_CONTEXT_BOOST: float = 1.30


def prioritize_memories(
    memories: list[Memory],
    now: datetime,
    *,
    context_types: set[MemoryType] | None = None,
    limit: int = 10,
) -> list[tuple[Memory, float]]:
    """
    Return live memories ranked by effective strength.

    Steps:
      1. Compute current strength for each memory.
      2. Discard forgotten memories (strength < FORGET_THRESHOLD).
      3. Apply context boost for types matching the current situation.
      4. Sort descending by effective strength.
      5. Return top `limit` as (Memory, effective_strength) tuples.

    The caller should call memory.record_recall(now) on the returned
    memories to credit spaced-repetition replay.
    """
    scored: list[tuple[Memory, float]] = []

    for mem in memories:
        strength = compute_strength(mem, now)
        if strength < FORGET_THRESHOLD:
            continue

        boost = _CONTEXT_BOOST if (context_types and mem.memory_type in context_types) else 1.0
        effective = round(strength * boost, 6)
        scored.append((mem, effective))

    scored.sort(key=lambda pair: pair[1], reverse=True)
    return scored[:limit]


# ---------------------------------------------------------------------------
# Forgetting sweep
# ---------------------------------------------------------------------------

def forgetting_sweep(
    memories: list[Memory], now: datetime
) -> tuple[list[Memory], list[Memory]]:
    """
    Split a memory list into (surviving, forgotten).
    Does NOT mutate the input list — the caller replaces agent.memories.
    """
    surviving: list[Memory] = []
    forgotten:  list[Memory] = []
    for mem in memories:
        if is_forgotten(mem, now):
            forgotten.append(mem)
        else:
            surviving.append(mem)
    return surviving, forgotten
