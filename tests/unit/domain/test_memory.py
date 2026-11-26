"""
Unit tests for the memory system.

Covers:
  - Importance scoring from event attributes
  - Ebbinghaus strength computation
  - Forgetting threshold and is_forgotten
  - Replay (spaced repetition) extending stability
  - prioritize_memories filtering and ordering
  - Context boost
  - Agent.forget_weak integration
  - Agent.active_memories ordering
"""

import uuid
from datetime import UTC, datetime, timedelta

from wuxia.domain.agents.memory_hooks import build_relationship_memory_hooks
from wuxia.domain.agents.memory_rules import (
    REPLAY_BONUS_DAYS,
    compute_stability,
    compute_strength,
    forgetting_sweep,
    is_forgotten,
    prioritize_memories,
    score_importance,
)
from wuxia.domain.agents.models import (
    Agent,
    CultivationStage,
    Memory,
    MemoryType,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _mem(
    memory_type: MemoryType = MemoryType.TRIUMPH,
    importance: float = 0.5,
    emotional_weight: float = 0.5,
    created_at: datetime | None = None,
    replay_count: int = 0,
    last_recalled_at: datetime | None = None,
    expires_at: datetime | None = None,
) -> Memory:
    return Memory(
        id=uuid.uuid4(),
        memory_type=memory_type,
        summary="Test memory.",
        importance=importance,
        emotional_weight=emotional_weight,
        created_at=created_at or datetime.now(UTC),
        replay_count=replay_count,
        last_recalled_at=last_recalled_at,
        expires_at=expires_at,
    )


def _agent_with(*memories: Memory) -> Agent:
    a = Agent(
        id=uuid.uuid4(),
        sect_id=uuid.uuid4(),
        name="Test Agent",
        cultivation_stage=CultivationStage.QI_CONDENSATION,
    )
    for m in memories:
        a.remember(m)
    return a


# ---------------------------------------------------------------------------
# score_importance
# ---------------------------------------------------------------------------


class TestScoreImportance:
    def test_trauma_has_highest_base(self):
        trauma = score_importance(MemoryType.TRAUMA, 0.5, 0.0)
        triumph = score_importance(MemoryType.TRIUMPH, 0.5, 0.0)
        assert trauma > triumph

    def test_high_severity_increases_importance(self):
        low = score_importance(MemoryType.BOND, event_severity=0.0)
        high = score_importance(MemoryType.BOND, event_severity=1.0)
        assert high > low

    def test_high_emotional_intensity_increases_importance(self):
        neutral = score_importance(MemoryType.BOND, emotional_weight=0.0)
        intense = score_importance(MemoryType.BOND, emotional_weight=-1.0)
        assert intense > neutral

    def test_importance_clamped_at_one(self):
        result = score_importance(MemoryType.TRAUMA, event_severity=1.0, emotional_weight=1.0)
        assert result <= 1.0

    def test_importance_is_non_negative(self):
        result = score_importance(MemoryType.REVELATION, event_severity=0.0, emotional_weight=0.0)
        assert result >= 0.0


# ---------------------------------------------------------------------------
# compute_stability
# ---------------------------------------------------------------------------


class TestComputeStability:
    def test_higher_importance_means_higher_stability(self):
        low = _mem(importance=0.1)
        high = _mem(importance=0.9)
        assert compute_stability(high) > compute_stability(low)

    def test_replay_extends_stability(self):
        no_replay = _mem(importance=0.5, replay_count=0)
        with_replay = _mem(importance=0.5, replay_count=3)
        assert (
            compute_stability(with_replay) == compute_stability(no_replay) + 3 * REPLAY_BONUS_DAYS
        )


# ---------------------------------------------------------------------------
# compute_strength
# ---------------------------------------------------------------------------


class TestComputeStrength:
    def test_fresh_memory_has_strength_close_to_importance(self):
        now = datetime.now(UTC)
        mem = _mem(importance=0.8, created_at=now)
        strength = compute_strength(mem, now)
        # Elapsed ≈ 0, so retention ≈ 1.0
        assert abs(strength - 0.8) < 0.01

    def test_old_memory_is_weaker(self):
        now = datetime.now(UTC)
        fresh = _mem(importance=0.5, created_at=now)
        old = _mem(importance=0.5, created_at=now - timedelta(days=365))
        assert compute_strength(old, now) < compute_strength(fresh, now)

    def test_strength_never_exceeds_importance(self):
        now = datetime.now(UTC)
        mem = _mem(importance=0.7, created_at=now)
        assert compute_strength(mem, now) <= 0.7 + 1e-6

    def test_high_importance_outlasts_low_importance(self):
        now = datetime.now(UTC)
        past = now - timedelta(days=30)
        low = _mem(importance=0.1, created_at=past)
        high = _mem(importance=0.9, created_at=past)
        assert compute_strength(high, now) > compute_strength(low, now)

    def test_replay_slows_decay(self):
        """A replayed memory should be stronger than a same-age unreplayed one."""
        now = datetime.now(UTC)
        past = now - timedelta(days=20)
        unreplayed = _mem(importance=0.5, created_at=past, replay_count=0)
        replayed = _mem(
            importance=0.5,
            created_at=past,
            replay_count=5,
            last_recalled_at=past + timedelta(days=10),
        )
        # replayed uses last_recalled_at as anchor, so t is only 10 days
        assert compute_strength(replayed, now) > compute_strength(unreplayed, now)

    def test_last_recalled_at_used_as_anchor(self):
        now = datetime.now(UTC)
        created_long_ago = now - timedelta(days=100)
        recalled_recently = now - timedelta(days=1)
        mem = _mem(
            importance=0.5,
            created_at=created_long_ago,
            last_recalled_at=recalled_recently,
            replay_count=1,
        )
        strength_with_recall = compute_strength(mem, now)
        # Without recall anchor, strength would be very low after 100 days
        mem_no_recall = _mem(importance=0.5, created_at=created_long_ago)
        strength_no_recall = compute_strength(mem_no_recall, now)
        assert strength_with_recall > strength_no_recall


# ---------------------------------------------------------------------------
# is_forgotten
# ---------------------------------------------------------------------------


class TestIsForgotten:
    def test_fresh_important_memory_not_forgotten(self):
        now = datetime.now(UTC)
        mem = _mem(importance=0.8, created_at=now)
        assert is_forgotten(mem, now) is False

    def test_trivial_memory_forgotten_after_long_time(self):
        now = datetime.now(UTC)
        past = now - timedelta(days=500)
        mem = _mem(importance=0.05, created_at=past)
        assert is_forgotten(mem, now) is True

    def test_hard_expiry_memory_not_forgotten_by_decay(self):
        """Memories with expires_at are NOT managed by the forgetting curve."""
        now = datetime.now(UTC)
        past = now - timedelta(days=500)
        mem = _mem(importance=0.05, created_at=past, expires_at=now + timedelta(days=30))
        assert is_forgotten(mem, now) is False  # hard expiry; purge_expired handles it

    def test_important_memory_survives_a_year(self):
        now = datetime.now(UTC)
        past = now - timedelta(days=364)
        mem = _mem(importance=1.0, created_at=past)
        assert is_forgotten(mem, now) is False

    def test_low_importance_memory_forgets_quickly_without_replay(self):
        now = datetime.now(UTC)
        past = now - timedelta(days=3)
        mem = _mem(importance=0.1, created_at=past, replay_count=0)
        assert is_forgotten(mem, now) is True


# ---------------------------------------------------------------------------
# record_recall
# ---------------------------------------------------------------------------


class TestRecordRecall:
    def test_record_recall_increments_count(self):
        now = datetime.now(UTC)
        mem = _mem(importance=0.5, created_at=now)
        assert mem.replay_count == 0
        mem.record_recall(now)
        assert mem.replay_count == 1
        mem.record_recall(now)
        assert mem.replay_count == 2

    def test_record_recall_sets_last_recalled_at(self):
        now = datetime.now(UTC)
        mem = _mem(importance=0.5)
        assert mem.last_recalled_at is None
        mem.record_recall(now)
        assert mem.last_recalled_at == now


# ---------------------------------------------------------------------------
# prioritize_memories
# ---------------------------------------------------------------------------


class TestPrioritizeMemories:
    def test_returns_top_n_by_strength(self):
        now = datetime.now(UTC)
        memories = [_mem(importance=i / 10.0, created_at=now) for i in range(1, 8)]
        results = prioritize_memories(memories, now, limit=3)
        assert len(results) == 3
        # Most important first
        strengths = [s for _, s in results]
        assert strengths == sorted(strengths, reverse=True)

    def test_forgotten_memories_excluded(self):
        now = datetime.now(UTC)
        gone = now - timedelta(days=500)
        alive = _mem(importance=0.8, created_at=now)
        dead = _mem(importance=0.05, created_at=gone)
        results = prioritize_memories([alive, dead], now)
        ids = [m.id for m, _ in results]
        assert alive.id in ids
        assert dead.id not in ids

    def test_context_boost_elevates_relevant_memories(self):
        now = datetime.now(UTC)
        grudge = _mem(memory_type=MemoryType.GRUDGE, importance=0.5, created_at=now)
        triumph = _mem(memory_type=MemoryType.TRIUMPH, importance=0.5, created_at=now)
        # Without context boost, same strength → triumph could come first by uuid order
        # With GRUDGE context, grudge should come first
        results = prioritize_memories(
            [triumph, grudge],
            now,
            context_types={MemoryType.GRUDGE},
        )
        assert results[0][0].id == grudge.id

    def test_empty_memories_returns_empty(self):
        assert prioritize_memories([], datetime.now(UTC)) == []


# ---------------------------------------------------------------------------
# forgetting_sweep
# ---------------------------------------------------------------------------


class TestForgettingSweep:
    def test_splits_surviving_and_forgotten(self):
        now = datetime.now(UTC)
        past = now - timedelta(days=500)
        alive = _mem(importance=0.9, created_at=now)
        dead = _mem(importance=0.05, created_at=past)
        surviving, forgotten = forgetting_sweep([alive, dead], now)
        assert alive in surviving
        assert dead in forgotten

    def test_does_not_mutate_input(self):
        now = datetime.now(UTC)
        memories = [_mem(importance=0.5, created_at=now)]
        original = list(memories)
        forgetting_sweep(memories, now)
        assert memories == original


# ---------------------------------------------------------------------------
# Agent.forget_weak integration
# ---------------------------------------------------------------------------


class TestAgentForgetWeak:
    def test_removes_decayed_memories(self):
        now = datetime.now(UTC)
        past = now - timedelta(days=500)
        agent = _agent_with(
            _mem(importance=0.9, created_at=now),  # survives
            _mem(importance=0.05, created_at=past),  # forgotten
        )
        removed = agent.forget_weak(now)
        assert removed == 1
        assert len(agent.memories) == 1
        assert agent.memories[0].importance == 0.9

    def test_does_not_remove_hard_expiry_memories(self):
        now = datetime.now(UTC)
        past = now - timedelta(days=500)
        hard_expiry = _mem(
            importance=0.05,
            created_at=past,
            expires_at=now + timedelta(days=10),
        )
        agent = _agent_with(hard_expiry)
        removed = agent.forget_weak(now)
        assert removed == 0


# ---------------------------------------------------------------------------
# Agent.active_memories ordering
# ---------------------------------------------------------------------------


class TestAgentActiveMemories:
    def test_returns_memories_sorted_by_strength(self):
        now = datetime.now(UTC)
        high = _mem(importance=0.9, created_at=now)
        low = _mem(importance=0.2, created_at=now)
        agent = _agent_with(low, high)
        results = agent.active_memories(now, limit=5)
        assert results[0][0].id == high.id

    def test_limit_respected(self):
        now = datetime.now(UTC)
        agent = _agent_with(
            _mem(importance=0.9, created_at=now),
            _mem(importance=0.2, created_at=now),
        )
        assert len(agent.active_memories(now, limit=1)) == 1


class TestMemoryHookClassification:
    def test_relationship_training_hook_uses_training_memory_type(self):
        now = datetime.now(UTC)
        hooks = build_relationship_memory_hooks(
            event_id=uuid.uuid4(),
            interaction_kind="shared_training",
            opportunities=[
                {
                    "source_agent_id": uuid.uuid4(),
                    "delta": 8,
                    "story_hook": "bond shifted from neutral to friend",
                }
            ],
            occurred_at=now,
        )
        assert len(hooks) == 1
        assert hooks[0].memory_type == MemoryType.TRAINING
        assert hooks[0].category.value == "training"

    def test_relationship_negative_hook_is_treated_as_defeat(self):
        now = datetime.now(UTC)
        hooks = build_relationship_memory_hooks(
            event_id=uuid.uuid4(),
            interaction_kind="resource_dispute",
            opportunities=[
                {
                    "source_agent_id": uuid.uuid4(),
                    "delta": -12,
                    "story_hook": "scarcity pressure and competing priorities",
                }
            ],
            occurred_at=now,
        )
        assert len(hooks) == 1
        assert hooks[0].memory_type == MemoryType.DEFEAT
        assert hooks[0].category.value == "defeat"

    def test_relationship_positive_praise_hook_is_promotion(self):
        now = datetime.now(UTC)
        hooks = build_relationship_memory_hooks(
            event_id=uuid.uuid4(),
            interaction_kind="public_praise",
            opportunities=[
                {
                    "source_agent_id": uuid.uuid4(),
                    "delta": 10,
                    "story_hook": "status shift through public recognition",
                }
            ],
            occurred_at=now,
        )
        assert len(hooks) == 1
        assert hooks[0].memory_type == MemoryType.PROMOTION
        assert hooks[0].category.value == "promotion"
        agent = _agent_with(*[_mem(importance=0.8, created_at=now) for _ in range(10)])
        results = agent.active_memories(now, limit=3)
        assert len(results) == 3

    def test_forgotten_memories_excluded(self):
        now = datetime.now(UTC)
        past = now - timedelta(days=500)
        agent = _agent_with(
            _mem(importance=0.8, created_at=now),
            _mem(importance=0.05, created_at=past),
        )
        results = agent.active_memories(now)
        assert len(results) == 1
