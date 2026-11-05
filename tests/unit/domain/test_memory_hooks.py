from __future__ import annotations

import uuid
from datetime import UTC, datetime

from wuxia.domain.agents.memory_hooks import (
    MemoryCategory,
    build_record_review_memory_hooks,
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


def test_record_review_memory_hooks_are_procedural_and_emotionally_neutral() -> None:
    event_id = uuid.uuid4()
    claimant_id = uuid.uuid4()
    elder_id = uuid.uuid4()
    now = datetime.now(tz=UTC)

    hooks = build_record_review_memory_hooks(
        event_id=event_id,
        claimant_agent_id=claimant_id,
        elder_agent_id=elder_id,
        occurred_at=now,
    )

    assert {hook.agent_id for hook in hooks} == {claimant_id, elder_id}
    assert all(hook.category == MemoryCategory.PROCEDURAL for hook in hooks)
    assert all(hook.memory_type.value == "procedural" for hook in hooks)
    assert all(hook.emotional_weight == 0.0 for hook in hooks)
    assert all(hook.source_event_id == event_id for hook in hooks)
    assert len({hook.summary for hook in hooks}) == 2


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


def test_relationship_memory_summary_names_the_counterpart_when_known() -> None:
    source, target = uuid.uuid4(), uuid.uuid4()
    hooks = build_relationship_memory_hooks(
        event_id=uuid.uuid4(),
        interaction_kind="public_praise",
        opportunities=[
            {
                "source_agent_id": str(source),
                "target_agent_id": str(target),
                "delta": 9,
                "story_hook": "status shift through public recognition",
            },
            {
                "source_agent_id": str(target),
                "target_agent_id": str(source),
                "delta": 6,
                "story_hook": "trust strengthened",
            },
        ],
        occurred_at=datetime.now(tz=UTC),
        agent_names={source: "Lei Jun", target: "Mu Chen"},
    )

    assert [hook.summary for hook in hooks] == [
        "With Mu Chen: status shift through public recognition",
        "With Lei Jun: trust strengthened",
    ]
    assert all(hook.category == MemoryCategory.PROMOTION for hook in hooks)


def test_build_relationship_memory_hooks_responds_to_specialization_bias() -> None:
    now = datetime.now(tz=UTC)
    event_id = uuid.uuid4()

    martial = build_relationship_memory_hooks(
        event_id=event_id,
        interaction_kind="shared_victory",
        opportunities=[
            {
                "source_agent_id": str(uuid.uuid4()),
                "delta": 10,
                "story_hook": "a hard-won alliance stands fast",
            }
        ],
        occurred_at=now,
        specialization="martial",
    )
    balanced = build_relationship_memory_hooks(
        event_id=event_id,
        interaction_kind="shared_victory",
        opportunities=[
            {
                "source_agent_id": str(uuid.uuid4()),
                "delta": 10,
                "story_hook": "a hard-won alliance stands fast",
            }
        ],
        occurred_at=now,
    )

    assert martial[0].importance > balanced[0].importance
    assert martial[0].emotional_weight >= balanced[0].emotional_weight


def test_build_relationship_memory_hooks_amps_shadow_memory_for_humiliation() -> None:
    now = datetime.now(tz=UTC)
    event_id = uuid.uuid4()

    shadow = build_relationship_memory_hooks(
        event_id=event_id,
        interaction_kind="humiliation",
        opportunities=[
            {
                "source_agent_id": str(uuid.uuid4()),
                "delta": -10,
                "story_hook": "the public disgrace was a blade in the dark",
            }
        ],
        occurred_at=now,
        specialization="shadow",
    )
    balanced = build_relationship_memory_hooks(
        event_id=event_id,
        interaction_kind="humiliation",
        opportunities=[
            {
                "source_agent_id": str(uuid.uuid4()),
                "delta": -10,
                "story_hook": "the public disgrace was a blade in the dark",
            }
        ],
        occurred_at=now,
    )

    assert shadow[0].importance > balanced[0].importance
    assert shadow[0].emotional_weight < balanced[0].emotional_weight
