"""Packs shipped with the application, loaded once into an append-only registry."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from wuxia.domain.culture.loader import PackLoader
from wuxia.domain.culture.registry import PackRegistry

PACKS_DIR = Path(__file__).parent / "packs"


@lru_cache(maxsize=1)
def builtin_registry() -> PackRegistry:
    return PackRegistry(PackLoader().load_directory(PACKS_DIR))
