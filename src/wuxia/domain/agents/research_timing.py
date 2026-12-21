"""Committed, deterministic research eligibility facts; never completion rewards."""

import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, model_validator


def research_duration_seconds(base_seconds: int, wisdom: int) -> int:
    if type(base_seconds) is not int or not 900 <= base_seconds <= 43200:
        raise ValueError("Research duration must be an integer in 900..43200 seconds.")
    if type(wisdom) is not int or not 0 <= wisdom <= 100:
        raise ValueError("Wisdom must be an integer in 0..100.")
    return (base_seconds * (2000 - wisdom) + 1999) // 2000


class ResearchTimingEffect(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    ruleset_version: Literal["wisdom_research_duration_v1"]
    effect_enabled: StrictBool
    effect_applied: StrictBool
    researcher_id: uuid.UUID | None
    wisdom_snapshot: StrictInt | None = Field(ge=0, le=100)
    wisdom_state: Literal["recorded", "missing", "unassigned"]
    base_duration_seconds: StrictInt = Field(ge=900, le=43200)
    effective_duration_seconds: StrictInt = Field(ge=855, le=43200)
    saved_duration_seconds: StrictInt = Field(ge=0, le=2160)
    reduction_basis_points: StrictInt = Field(ge=0, le=500)

    @model_validator(mode="after")
    def consistent_facts(self) -> "ResearchTimingEffect":
        if self.wisdom_state == "unassigned":
            valid_state = self.researcher_id is None and self.wisdom_snapshot is None
        elif self.wisdom_state == "missing":
            valid_state = self.researcher_id is not None and self.wisdom_snapshot is None
        else:
            valid_state = self.researcher_id is not None and self.wisdom_snapshot is not None
        if not valid_state:
            raise ValueError("Research timing snapshot and assignment are inconsistent.")
        wisdom = self.wisdom_snapshot or 0
        effective = (
            research_duration_seconds(self.base_duration_seconds, wisdom)
            if self.effect_enabled
            else self.base_duration_seconds
        )
        saved = self.base_duration_seconds - effective
        if (
            self.effective_duration_seconds != effective
            or self.saved_duration_seconds != saved
            or self.effect_applied != (saved > 0)
            or self.reduction_basis_points != (wisdom * 5 if self.effect_enabled else 0)
        ):
            raise ValueError("Research timing calculation facts are inconsistent.")
        return self


def build_research_timing_effect(
    *, base_seconds: int, researcher_id: uuid.UUID | None, wisdom: int | None, enabled: bool
) -> ResearchTimingEffect:
    effective = research_duration_seconds(base_seconds, wisdom if wisdom is not None else 0)
    if not enabled:
        effective = base_seconds
    saved = base_seconds - effective
    return ResearchTimingEffect(
        ruleset_version="wisdom_research_duration_v1",
        effect_enabled=enabled,
        effect_applied=saved > 0,
        researcher_id=researcher_id,
        wisdom_snapshot=wisdom,
        wisdom_state=(
            "unassigned" if researcher_id is None else "missing" if wisdom is None else "recorded"
        ),
        base_duration_seconds=base_seconds,
        effective_duration_seconds=effective,
        saved_duration_seconds=saved,
        reduction_basis_points=wisdom * 5 if enabled and wisdom is not None else 0,
    )
