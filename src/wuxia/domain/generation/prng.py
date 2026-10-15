"""Project-owned deterministic PRNG for content generation.

The algorithm is SplitMix64 with integer-only derivations on top. Output depends on nothing
outside this file: not Python's `random`, not the interpreter version, not floats, not the
platform. Persisted generation results (casts, names, portraits) must stay reproducible
forever, so any change to the algorithm or its seeding requires a new ALGORITHM_ID and a new
golden-vector file; the existing one must keep passing for the old ID.
"""

from __future__ import annotations

import hashlib
import unicodedata
import uuid
from collections.abc import Sequence
from typing import TypeVar

T = TypeVar("T")

ALGORITHM_ID = "splitmix64-v1"

_MASK = (1 << 64) - 1
_GAMMA = 0x9E3779B97F4A7C15
_MIX1 = 0xBF58476D1CE4E5B9
_MIX2 = 0x94D049BB133111EB
_MAX_SPAN = 1 << 64

SeedPart = str | int | bytes | uuid.UUID


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _encode_parts(parts: Sequence[SeedPart]) -> bytes:
    """Type-tagged, length-prefixed encoding so ("ab","c") and ("a","bc") never collide."""
    out = bytearray(ALGORITHM_ID.encode("ascii"))
    for part in parts:
        if isinstance(part, bool):
            raise TypeError("seed parts must not be bool")
        if isinstance(part, str):
            tag, payload = b"s", unicodedata.normalize("NFC", part).encode("utf-8")
        elif isinstance(part, int):
            tag, payload = b"i", str(part).encode("ascii")
        elif isinstance(part, bytes):
            tag, payload = b"b", part
        elif isinstance(part, uuid.UUID):
            tag, payload = b"u", part.bytes
        else:
            raise TypeError(f"unsupported seed part type: {type(part).__name__}")
        out += tag + len(payload).to_bytes(8, "big") + payload
    return bytes(out)


class DeterministicPRNG:
    """Deterministic generator. Not for security. Instances are not thread-safe."""

    __slots__ = ("_root", "_state", "_draws")

    def __init__(self, root: bytes, state: int) -> None:
        self._root = root
        self._state = state & _MASK
        self._draws = 0

    @classmethod
    def from_seed(cls, *parts: SeedPart) -> DeterministicPRNG:
        """Seed from any mix of str, int, bytes and UUID parts, hashed with SHA-256."""
        if not parts:
            raise ValueError("at least one seed part is required")
        root = hashlib.sha256(_encode_parts(parts)).digest()
        return cls(root, int.from_bytes(root[:8], "big"))

    @classmethod
    def from_u64(cls, seed: int) -> DeterministicPRNG:
        """Use a raw 64-bit value as the SplitMix64 state (matches published reference vectors)."""
        if not _is_int(seed) or not 0 <= seed <= _MASK:
            raise ValueError("seed must be an integer in [0, 2**64)")
        return cls(seed.to_bytes(8, "big"), seed)

    def fork(self, *labels: SeedPart) -> DeterministicPRNG:
        """Independent sub-stream keyed by labels; unaffected by how much this stream was used."""
        if not labels:
            raise ValueError("at least one label is required")
        root = hashlib.sha256(_encode_parts((b"fork", self._root, *labels))).digest()
        return type(self)(root, int.from_bytes(root[:8], "big"))

    @property
    def draws(self) -> int:
        """Number of 64-bit words consumed so far."""
        return self._draws

    def next_u64(self) -> int:
        self._state = (self._state + _GAMMA) & _MASK
        z = self._state
        z = ((z ^ (z >> 30)) * _MIX1) & _MASK
        z = ((z ^ (z >> 27)) * _MIX2) & _MASK
        self._draws += 1
        return z ^ (z >> 31)

    def next_int(self, low: int, high: int) -> int:
        """Uniform integer in [low, high], both inclusive, using unbiased rejection sampling."""
        if not _is_int(low) or not _is_int(high):
            raise TypeError("bounds must be integers")
        if low > high:
            raise ValueError("low must be <= high")
        span = high - low + 1
        if span > _MAX_SPAN:
            raise ValueError("range exceeds 2**64 values")
        if span == 1:
            return low
        limit = (_MAX_SPAN // span) * span
        while True:
            value = self.next_u64()
            if value < limit:
                return low + value % span

    def choose(self, items: Sequence[T]) -> T:
        if not items:
            raise ValueError("cannot choose from an empty sequence")
        return items[self.next_int(0, len(items) - 1)]

    def weighted_choose(self, items: Sequence[T], weights: Sequence[int]) -> T:
        """Choose by non-negative integer weights. Floats are rejected to stay platform-exact."""
        if len(items) != len(weights):
            raise ValueError("items and weights must have the same length")
        if not all(_is_int(w) and w >= 0 for w in weights):
            raise ValueError("weights must be non-negative integers")
        total = sum(weights)
        if total <= 0:
            raise ValueError("at least one weight must be positive")
        pick = self.next_int(0, total - 1)
        running = 0
        for item, weight in zip(items, weights, strict=True):
            running += weight
            if pick < running:
                return item
        raise AssertionError("unreachable: pick is always below the total weight")

    def shuffle(self, items: Sequence[T]) -> list[T]:
        """Fisher-Yates from the end. Returns a new list; the input is never modified."""
        result = list(items)
        for i in range(len(result) - 1, 0, -1):
            j = self.next_int(0, i)
            result[i], result[j] = result[j], result[i]
        return result
