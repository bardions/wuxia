"""Founding-cast version selection. New sects use V2; V1 remains for sects that already have it."""

from __future__ import annotations

import uuid
from functools import lru_cache
from typing import Any

from wuxia.core.config import settings
from wuxia.domain.agents.models import CultivationStage
from wuxia.domain.culture.builtin import builtin_registry
from wuxia.domain.generation.cast_v2 import FoundingCastComposerV2

CAST_VERSION_V1 = 1
CAST_VERSION_V2 = 2

Roster = tuple[tuple[str, CultivationStage, dict[str, Any]], ...]


@lru_cache(maxsize=8)
def _composer(pack_key: str) -> FoundingCastComposerV2:
    return FoundingCastComposerV2(builtin_registry().latest(pack_key))


def compose_founding_cast_v2(sect_id: uuid.UUID, pack_key: str | None = None) -> Roster:
    return _composer(pack_key or settings.founding_cast_pack_key).compose(sect_id).to_roster()
