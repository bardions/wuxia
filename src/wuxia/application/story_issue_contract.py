from __future__ import annotations

import uuid
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, model_validator

from wuxia.domain.story_prioritization import POLICY_VERSION, StoryThreadTransition


class StoryIssueDeclaration(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: StrictInt = Field(ge=1, le=1)
    policy_version: Literal["story-issue-v1"]
    source_family: Literal[
        "relationship_resolution", "relationship_supersession", "expedition_discovery"
    ]
    simulation_date: date
    thread_id: uuid.UUID
    transition: StoryThreadTransition
    target_root_event_id: uuid.UUID | None = None
    unresolved_question: str | None = Field(default=None, min_length=1, max_length=500)
    unresolved_consequence_event_id: uuid.UUID | None = None
    supersedes_thread_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def validate_transition(self) -> StoryIssueDeclaration:
        expected = {
            "relationship_resolution": StoryThreadTransition.RESOLVE,
            "relationship_supersession": StoryThreadTransition.SUPERSEDE,
            "expedition_discovery": StoryThreadTransition.OPEN,
        }
        if self.transition != expected[self.source_family]:
            raise ValueError("Transition does not match the canonical source family.")
        if self.transition == StoryThreadTransition.OPEN:
            if self.target_root_event_id is not None:
                raise ValueError("An opening declaration cannot target another episode root.")
            if not (self.unresolved_question and self.unresolved_question.strip()) and (
                self.unresolved_consequence_event_id is None
            ):
                raise ValueError("Opening declarations require an explicit unresolved fact.")
        elif (
            self.unresolved_question is not None or self.unresolved_consequence_event_id is not None
        ):
            raise ValueError("Terminal declarations cannot introduce unresolved facts.")
        if (
            self.transition in {StoryThreadTransition.RESOLVE, StoryThreadTransition.SUPERSEDE}
            and self.target_root_event_id is None
        ):
            raise ValueError("Terminal declarations must cite the original episode root.")
        if self.transition == StoryThreadTransition.SUPERSEDE:
            if self.supersedes_thread_id is None or self.supersedes_thread_id == self.thread_id:
                raise ValueError("Supersession requires a different replacement thread.")
        elif self.supersedes_thread_id is not None:
            raise ValueError("Only supersession may declare a replacement thread.")
        if self.policy_version != POLICY_VERSION:
            raise ValueError("Unsupported Story Issue policy version.")
        return self
