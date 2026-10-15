"""Golden-vector and behavior tests for the project-owned deterministic PRNG.

If a golden test fails, the generator's output changed. Do not edit the golden file to make it
pass: persisted casts, names and portraits depend on these exact sequences. Introduce a new
ALGORITHM_ID and a new golden file instead.
"""

from __future__ import annotations

import ast
import hashlib
import json
import uuid
from pathlib import Path

import pytest

import wuxia.domain.generation.prng as prng_module
from wuxia.domain.generation import ALGORITHM_ID, DeterministicPRNG

GOLDEN_FILE = Path(__file__).parent / "golden" / "prng_splitmix64_v1.json"
GOLDEN_SHA256 = "421c44c10584a40a3b5a01cacd71c21d3f4e5ead3452af4dfe3168198d4b4a1b"
PRNG_SOURCE = Path(prng_module.__file__)
OUTPUTS_PER_CATEGORY = 1000

# Published SplitMix64 reference outputs (independent of this implementation).
REFERENCE_SEED_0 = [
    0xE220A8397B1DCDAF,
    0x6E789E6AA1B965F4,
    0x06C45D188009454F,
    0xF88BB8A8724C81EC,
]
REFERENCE_SEED_1234567 = [
    6457827717110365317,
    3203168211198807973,
    9817491932198370423,
    4593380528125082431,
    16408922859458223821,
]

CHOICES = list("abcdefg")
WEIGHTED_ITEMS = ["common", "rare", "never", "epic", "uncommon"]
WEIGHTS = [50, 5, 0, 1, 20]


def build_vectors() -> dict[str, list]:
    """Every category yields exactly 1000 outputs."""
    root = DeterministicPRNG.from_seed("golden", 20261008, uuid.UUID(int=7), b"\x00\xff")
    raw = [f"{root.next_u64():016x}" for _ in range(OUTPUTS_PER_CATEGORY)]

    def stream(label: str) -> DeterministicPRNG:
        return DeterministicPRNG.from_seed("golden", label)

    rng = stream("int_small")
    int_small = [rng.next_int(0, 5) for _ in range(OUTPUTS_PER_CATEGORY)]
    rng = stream("int_wide")
    int_wide = [rng.next_int(-1_000_000, 1_000_000) for _ in range(OUTPUTS_PER_CATEGORY)]
    # Span 2**63 + 1 rejects about half the draws, so this pins the rejection-sampling loop.
    rng = stream("int_rejecting")
    int_rejecting = [str(rng.next_int(0, 2**63)) for _ in range(OUTPUTS_PER_CATEGORY)]
    rng = stream("choose")
    choose = [rng.choose(CHOICES) for _ in range(OUTPUTS_PER_CATEGORY)]
    rng = stream("weighted")
    weighted = [rng.weighted_choose(WEIGHTED_ITEMS, WEIGHTS) for _ in range(OUTPUTS_PER_CATEGORY)]
    rng = stream("shuffle")
    shuffle: list[int] = []
    for _ in range(OUTPUTS_PER_CATEGORY // 10):
        shuffle.extend(rng.shuffle(list(range(10))))
    parent = stream("fork")
    names, portraits = parent.fork("names"), parent.fork("portraits")
    fork = [f"{names.next_u64():016x}" for _ in range(500)]
    fork += [f"{portraits.next_u64():016x}" for _ in range(500)]
    return {
        "raw_u64": raw,
        "int_small": int_small,
        "int_wide": int_wide,
        "int_rejecting": int_rejecting,
        "choose": choose,
        "weighted": weighted,
        "shuffle": shuffle,
        "fork": fork,
    }


def digest_of(vectors: dict[str, list]) -> str:
    canonical = json.dumps(vectors, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def load_golden() -> dict:
    return json.loads(GOLDEN_FILE.read_text(encoding="utf-8"))


# --- anchors ------------------------------------------------------------------


def test_matches_published_splitmix64_reference_vectors() -> None:
    rng = DeterministicPRNG.from_u64(0)
    assert [rng.next_u64() for _ in REFERENCE_SEED_0] == REFERENCE_SEED_0
    rng = DeterministicPRNG.from_u64(1234567)
    assert [rng.next_u64() for _ in REFERENCE_SEED_1234567] == REFERENCE_SEED_1234567


def test_algorithm_id_is_pinned() -> None:
    assert ALGORITHM_ID == "splitmix64-v1"


# --- golden vectors -----------------------------------------------------------


def test_golden_file_is_intact() -> None:
    golden = load_golden()
    assert golden["algorithm"] == ALGORITHM_ID
    assert digest_of(golden["vectors"]) == golden["sha256"] == GOLDEN_SHA256


def test_each_golden_category_has_1000_outputs() -> None:
    vectors = load_golden()["vectors"]
    assert set(vectors) == set(build_vectors())
    assert all(len(values) == OUTPUTS_PER_CATEGORY for values in vectors.values())


@pytest.mark.parametrize("category", sorted(build_vectors()))
def test_implementation_reproduces_golden_vectors(category: str) -> None:
    assert build_vectors()[category] == load_golden()["vectors"][category]


@pytest.mark.parametrize(
    "target, replacement",
    [
        ("_GAMMA", 0x9E3779B97F4A7C16),
        ("_MIX1", 0xBF58476D1CE4E5BA),
        ("_MIX2", 0x94D049BB133111EC),
        ("ALGORITHM_ID", "splitmix64-v2"),
    ],
)
def test_changing_algorithm_constants_breaks_golden_vectors(
    monkeypatch, target, replacement
) -> None:
    monkeypatch.setattr(prng_module, target, replacement)
    changed = build_vectors()
    golden = load_golden()["vectors"]
    assert changed["raw_u64"] != golden["raw_u64"]
    assert digest_of(changed) != GOLDEN_SHA256


def test_biased_range_reduction_breaks_golden_vectors(monkeypatch) -> None:
    def biased(self, low, high):
        return low + self.next_u64() % (high - low + 1)

    monkeypatch.setattr(DeterministicPRNG, "next_int", biased)
    assert build_vectors()["int_rejecting"] != load_golden()["vectors"]["int_rejecting"]


def test_changed_shuffle_direction_breaks_golden_vectors(monkeypatch) -> None:
    def forward(self, items):
        result = list(items)
        for i in range(len(result) - 1):
            j = self.next_int(i, len(result) - 1)
            result[i], result[j] = result[j], result[i]
        return result

    monkeypatch.setattr(DeterministicPRNG, "shuffle", forward)
    assert build_vectors()["shuffle"] != load_golden()["vectors"]["shuffle"]


def test_source_uses_no_python_random_floats_or_division() -> None:
    tree = ast.parse(PRNG_SOURCE.read_text(encoding="utf-8"))
    imported = {
        name.split(".")[0]
        for node in ast.walk(tree)
        for name in (
            [alias.name for alias in node.names]
            if isinstance(node, ast.Import)
            else [node.module]
            if isinstance(node, ast.ImportFrom) and node.module
            else []
        )
    }
    assert imported <= {"__future__", "hashlib", "unicodedata", "uuid", "collections", "typing"}
    assert not any(isinstance(n, ast.Div) for n in ast.walk(tree))
    assert not any(
        isinstance(n, ast.Constant) and isinstance(n.value, float) for n in ast.walk(tree)
    )


# --- behavior -----------------------------------------------------------------


def test_next_int_is_inclusive_and_handles_degenerate_ranges() -> None:
    rng = DeterministicPRNG.from_seed("t")
    values = {rng.next_int(3, 5) for _ in range(500)}
    assert values == {3, 4, 5}
    assert rng.next_int(7, 7) == 7
    before = rng.draws
    rng.next_int(9, 9)
    assert rng.draws == before  # a single-value range consumes nothing


@pytest.mark.parametrize(
    "low, high, error",
    [(5, 4, ValueError), (0.0, 3, TypeError), (True, 3, TypeError), (0, 1 << 64, ValueError)],
)
def test_next_int_rejects_invalid_ranges(low, high, error) -> None:
    with pytest.raises(error):
        DeterministicPRNG.from_seed("t").next_int(low, high)


def test_next_int_distribution_is_roughly_uniform() -> None:
    rng = DeterministicPRNG.from_seed("distribution")
    counts = [0] * 6
    for _ in range(60_000):
        counts[rng.next_int(0, 5)] += 1
    assert all(9_500 <= c <= 10_500 for c in counts)


def test_choose() -> None:
    rng = DeterministicPRNG.from_seed("t")
    assert {rng.choose(("x", "y", "z")) for _ in range(200)} == {"x", "y", "z"}
    assert rng.choose("q") == "q"
    with pytest.raises(ValueError):
        rng.choose([])


def test_weighted_choose_respects_zero_weights_and_validates() -> None:
    rng = DeterministicPRNG.from_seed("t")
    picks = {rng.weighted_choose(["a", "b", "c"], [1, 0, 3]) for _ in range(500)}
    assert picks == {"a", "c"}
    assert rng.weighted_choose(["only"], [4]) == "only"
    for items, weights in [
        (["a"], [0]),
        (["a", "b"], [1]),
        (["a"], [-1]),
        (["a"], [1.5]),
        (["a"], [True]),
    ]:
        with pytest.raises(ValueError):
            rng.weighted_choose(items, weights)


def test_weighted_choose_matches_weights_statistically() -> None:
    rng = DeterministicPRNG.from_seed("weights")
    counts = {"a": 0, "b": 0}
    for _ in range(40_000):
        counts[rng.weighted_choose(["a", "b"], [1, 3])] += 1
    assert 9_500 <= counts["a"] <= 10_500


def test_shuffle_returns_permutation_without_mutating_input() -> None:
    source = tuple(range(20))
    shuffled = DeterministicPRNG.from_seed("s").shuffle(source)
    assert (
        source == tuple(range(20)) and sorted(shuffled) == list(source) and shuffled != list(source)
    )
    assert DeterministicPRNG.from_seed("s").shuffle(source) == shuffled
    assert DeterministicPRNG.from_seed("s").shuffle([]) == []
    assert DeterministicPRNG.from_seed("s").shuffle([1]) == [1]


def test_seed_encoding_is_unambiguous() -> None:
    def first(*parts):
        return DeterministicPRNG.from_seed(*parts).next_u64()

    distinct = [first("1"), first(1), first(b"1"), first("a", "bc"), first("ab", "c"), first("abc")]
    assert len(set(distinct)) == len(distinct)
    assert first("e\u0301") == first("\u00e9")  # NFC-normalized strings
    assert first(uuid.UUID(int=1)) != first(uuid.UUID(int=2))
    for bad in (True, 1.5, None):
        with pytest.raises(TypeError):
            DeterministicPRNG.from_seed(bad)
    with pytest.raises(ValueError):
        DeterministicPRNG.from_seed()


def test_fork_is_independent_of_parent_consumption() -> None:
    fresh = DeterministicPRNG.from_seed("p")
    used = DeterministicPRNG.from_seed("p")
    for _ in range(37):
        used.next_u64()
    assert fresh.fork("names").next_u64() == used.fork("names").next_u64()
    assert fresh.fork("names").next_u64() != fresh.fork("portraits").next_u64()
    with pytest.raises(ValueError):
        fresh.fork()


def test_from_u64_validates_seed() -> None:
    for bad in (-1, 1 << 64, 1.0, True):
        with pytest.raises(ValueError):
            DeterministicPRNG.from_u64(bad)
