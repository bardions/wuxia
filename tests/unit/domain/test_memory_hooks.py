from __future__ import annotations

import uuid
from datetime import UTC, datetime

from wuxia.domain.agents.memory_hooks import (
    MemoryCategory,
    build_relationship_memory_hooks,
)


def test_build_relationship_memory_hooks_creates_friendship_memories_for_positive_delta() -> None:
    now = datetime.now(tz=UTC)
    event_id = uuid.uuid4()
    source_a = uuid.uuid4()
    source_b = uuid.uuid4()

    hooks = build_relationship_memory_hooks(
        event_id=event_id,
        interaction_kind="shared_victory",
        opportunities=[
            {
                "source_agent_id": str(source_a),
                "target_agent_id": str(source_b),
                "delta": 8,
                "story_hook": "bond shifted from neutral to friend",
            },
            {
                "source_agent_id": str(source_b),
                "target_agent_id": str(source_a),
                "delta": 8,
                "story_hook": "mutual growth under pressure",
            },
        ],
        occurred_at=now,
    )

    assert len(hooks) == 2
    assert all(h.category == MemoryCategory.FRIENDSHIP for h in hooks)
    assert all(h.source_event_id == event_id for h in hooks)
    assert all(h.timestamp == now for h in hooks)


def test_build_relationship_memory_hooks_maps_broken_promise_to_betrayal() -> None:
    now = datetime.now(tz=UTC)
    event_id = uuid.uuid4()

    hooks = build_relationship_memory_hooks(
        event_id=event_id,
        interaction_kind="broken_promise",
        opportunities=[
            {
                "source_agent_id": str(uuid.uuid4()),
                "delta": -18,
                "story_hook": "trust fracture after failed oath",
            }
        ],
        occurred_at=now,
    )

    assert len(hooks) == 1
    assert hooks[0].category == MemoryCategory.BETRAYAL
    assert hooks[0].emotional_weight < 0


def test_build_relationship_memory_hooks_maps_public_praise_to_promotion() -> None:
    now = datetime.now(tz=UTC)

    hooks = build_relationship_memory_hooks(
        event_id=uuid.uuid4(),
        interaction_kind="public_praise",
        opportunities=[
            {
                "source_agent_id": str(uuid.uuid4()),
                "delta": 9,
                "story_hook": "status shift through public recognition",
            }
        ],
        occurred_at=now,
    )

    assert len(hooks) == 1
    assert hooks[0].category == MemoryCategory.PROMOTION
    assert hooks[0].summary.startswith("Promotion memory")
