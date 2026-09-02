from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from wuxia.domain.events.story_chain_rules import (
    StoryChainStepKind,
    build_story_chain_steps,
)


def test_build_story_chain_steps_for_negative_delta_creates_resentment_challenge_sabotage() -> None:
    now = datetime.now(tz=UTC)
    root_event_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    loser = uuid.uuid4()
    winner = uuid.uuid4()

    steps = build_story_chain_steps(
        root_event_id=root_event_id,
        sect_id=sect_id,
        interaction_kind="humiliation",
        opportunities=[
            {
                "source_agent_id": str(loser),
                "target_agent_id": str(winner),
                "delta": -12,
            }
        ],
        occurred_at=now,
    )

    assert len(steps) == 3
    assert [s.step_kind for s in steps] == [
        StoryChainStepKind.RESENTMENT,
        StoryChainStepKind.CHALLENGE,
        StoryChainStepKind.SABOTAGE,
    ]
    assert steps[0].scheduled_for == now + timedelta(days=1)
    assert steps[1].scheduled_for == now + timedelta(days=5)
    assert steps[2].scheduled_for == now + timedelta(days=15)


def test_build_story_chain_steps_ignores_non_negative_outcomes() -> None:
    steps = build_story_chain_steps(
        root_event_id=uuid.uuid4(),
        sect_id=uuid.uuid4(),
        interaction_kind="shared_training",
        opportunities=[
            {
                "source_agent_id": str(uuid.uuid4()),
                "target_agent_id": str(uuid.uuid4()),
                "delta": 8,
            }
        ],
        occurred_at=datetime.now(tz=UTC),
    )

    assert steps == []
