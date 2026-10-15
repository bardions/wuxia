"""CharacterIdentity: structured names that never carry role, plus the dual-write migration path."""

from __future__ import annotations

import ast
import dataclasses
import json
import re
import uuid
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from wuxia.application.arrival_presentation import present_arrival
from wuxia.application.arrival_service import persist_arrival
from wuxia.application.auth_service import AuthService
from wuxia.domain.agents.identity import (
    MAX_PART_CHARS,
    CharacterIdentity,
    DisplayForms,
    IdentityError,
    IdentitySource,
    NameOrder,
    resolve_identity,
)
from wuxia.domain.agents.models import Agent, CultivationStage
from wuxia.domain.arrivals import (
    ArrivalContext,
    ArrivalKind,
    ArrivalMaterializer,
    ArrivalPlanner,
    ArrivalPresentation,
)
from wuxia.domain.culture import PackLoader
from wuxia.domain.culture.builtin import builtin_registry
from wuxia.domain.generation import cast_taxonomy as tax
from wuxia.domain.generation.cast_v2 import ROLES, FoundingCastComposerV2
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.repositories import SQLAlchemyAgentRepository

ROOT = Path(__file__).resolve().parents[3]
SRC_ROOT = ROOT / "src" / "wuxia"
PACKS = ("wuxia", "nordic", "scholar", "great_river")
PACKS_DIR = SRC_ROOT / "domain" / "culture" / "packs"
NOW = datetime(2026, 1, 1, tzinfo=UTC)


# --- the value object ------------------------------------------------------------------------


def test_compose_builds_all_forms_from_parts() -> None:
    identity = CharacterIdentity.compose(
        given_name="Bjorn",
        lineage_name="of Stonefjord",
        courtesy_name="Stonehand",
        epithet="the Weathered",
        title="Chieftain",
    )
    assert identity.given_name == "Bjorn"
    assert identity.lineage_name == "of Stonefjord"
    assert identity.courtesy_name == "Stonehand"
    assert identity.epithet == "the Weathered"
    assert identity.display_forms == DisplayForms(
        formal="Bjorn of Stonefjord",
        casual="Stonehand",
        title_form="Chieftain Bjorn of Stonefjord",
    )
    assert identity.source is IdentitySource.COMPOSED


def test_name_order_and_optional_parts() -> None:
    first = CharacterIdentity.compose(given_name="Tao", lineage_name="Shen")
    lineage_first = CharacterIdentity.compose(
        given_name="Tao", lineage_name="Shen", order=NameOrder.LINEAGE_FIRST
    )
    bare = CharacterIdentity.compose(given_name="Tao")
    assert first.formal == "Tao Shen" and lineage_first.formal == "Shen Tao"
    assert bare.formal == "Tao" and bare.display_forms.title_form == "Tao"
    assert bare.display_forms.casual == "Tao"
    assert lineage_first.display_forms.casual == "Tao"


def test_epithet_is_stored_but_never_part_of_a_form() -> None:
    identity = CharacterIdentity.compose(given_name="Erik", epithet="Oath-Keeper", title="Elder")
    assert identity.epithet == "Oath-Keeper"
    assert "Oath-Keeper" not in " ".join(identity.display_forms.to_dict().values())


def test_text_is_normalized() -> None:
    identity = CharacterIdentity.compose(
        given_name="  Zoe\u0301  ", lineage_name="  of\tthe   Lake "
    )
    assert identity.given_name == "Zo\u00e9"
    assert identity.lineage_name == "of the Lake"
    assert CharacterIdentity.compose(given_name="Zo\u00e9") == CharacterIdentity.compose(
        given_name="Zoe\u0301"
    )
    blank = CharacterIdentity.compose(given_name="A", lineage_name="   ", epithet="")
    assert blank.lineage_name is None and blank.epithet is None


@pytest.mark.parametrize(
    "kwargs",
    [
        {"given_name": ""},
        {"given_name": "   "},
        {"given_name": "A\x00B"},
        {"given_name": "x" * (MAX_PART_CHARS + 1)},
        {"given_name": "A", "lineage_name": "y" * (MAX_PART_CHARS + 1)},
        {"given_name": "A", "epithet": 5},
        {"given_name": "A", "title": "bad\u200btitle"},
    ],
)
def test_invalid_parts_are_rejected(kwargs) -> None:
    with pytest.raises(IdentityError):
        CharacterIdentity.compose(**kwargs)


def test_identity_is_immutable_hashable_and_value_equal() -> None:
    one = CharacterIdentity.compose(given_name="Ari", lineage_name="Vale")
    two = CharacterIdentity.compose(given_name="Ari", lineage_name="Vale")
    assert one == two and hash(one) == hash(two)
    with pytest.raises(dataclasses.FrozenInstanceError):
        one.given_name = "Other"  # type: ignore[misc]
    with pytest.raises(IdentityError):
        CharacterIdentity(
            "Ari", None, None, None, DisplayForms("Ari", "Ari", "Ari"), schema_version=9
        )
    with pytest.raises(IdentityError):
        DisplayForms("Ari", "", "Ari")
    with pytest.raises(IdentityError):
        CharacterIdentity("Ari ", None, None, None, DisplayForms("Ari", "Ari", "Ari"))


def test_record_round_trip_is_lossless_and_strict() -> None:
    identity = CharacterIdentity.compose(
        given_name="Mei", lineage_name="Lan", courtesy_name="Yue", epithet="Quiet", title="Elder"
    )
    record = identity.to_dict()
    assert CharacterIdentity.from_dict(record) == identity
    assert set(record) == {
        "schema_version",
        "source",
        "given_name",
        "lineage_name",
        "courtesy_name",
        "epithet",
        "display_forms",
    }
    assert set(record["display_forms"]) == {"formal", "casual", "title_form"}
    for broken in (
        {**record, "role": "elder"},
        {**record, "display_forms": {"formal": "x"}},
        {**record, "display_forms": None},
        {**record, "schema_version": 2},
        {**record, "source": "mystery"},
        {**record, "given_name": None},
        "not a mapping",
    ):
        with pytest.raises(IdentityError):
            CharacterIdentity.from_dict(broken)  # type: ignore[arg-type]


# --- legacy strings --------------------------------------------------------------------------


def test_a_legacy_name_becomes_one_unsplit_given_name() -> None:
    identity = CharacterIdentity.from_legacy_name("Shen Tao", title="Founding Elder")
    assert identity.source is IdentitySource.LEGACY_NAME
    assert (identity.given_name, identity.lineage_name) == ("Shen Tao", None)
    assert identity.display_forms.formal == identity.display_forms.casual == "Shen Tao"
    assert identity.display_forms.title_form == "Founding Elder Shen Tao"


def test_stored_parts_split_a_legacy_name_only_when_they_reproduce_it() -> None:
    parts = {"given": "Bjorn", "lineage": "of Stonefjord", "epithet": "the Weathered"}
    split = CharacterIdentity.from_legacy_name("Bjorn of Stonefjord", name_parts=parts)
    assert split.source is IdentitySource.COMPOSED
    assert (split.given_name, split.lineage_name, split.epithet) == (
        "Bjorn",
        "of Stonefjord",
        "the Weathered",
    )
    renamed = CharacterIdentity.from_legacy_name("Someone Else", name_parts=parts)
    assert renamed.source is IdentitySource.LEGACY_NAME and renamed.given_name == "Someone Else"
    assert CharacterIdentity.from_legacy_name("X", name_parts={"given": 4}).formal == "X"


def test_resolve_prefers_a_matching_record_and_rebuilds_a_stale_or_broken_one() -> None:
    stored = CharacterIdentity.compose(given_name="Ari", lineage_name="Vale", courtesy_name="Rin")
    assert resolve_identity(stored.to_dict(), name="Ari Vale") == stored
    stale = resolve_identity(stored.to_dict(), name="Ari Renamed")
    assert stale.formal == "Ari Renamed" and stale.source is IdentitySource.LEGACY_NAME
    assert resolve_identity({"junk": 1}, name="Ari Vale").formal == "Ari Vale"
    assert resolve_identity(None, name="Ari   Vale").formal == "Ari Vale"
    traits = [{"title": "Chieftain", "name_parts": {"given": "Ari", "lineage": "Vale"}}]
    rebuilt = resolve_identity(None, name="Ari Vale", traits=traits)
    assert rebuilt.source is IdentitySource.COMPOSED
    assert rebuilt.display_forms.title_form == "Chieftain Ari Vale"


# --- roles never derive from names -----------------------------------------------------------

_ROLE_WORDS = (
    "master",
    "elder",
    "disciple",
    "founder",
    "envoy",
    "merchant",
    "traveler",
    "guest",
    "chieftain",
    "magister",
)


def test_identity_has_no_role_or_rank_fields() -> None:
    fields = {f.name for cls in (CharacterIdentity, DisplayForms) for f in dataclasses.fields(cls)}
    assert not [f for f in fields if any(w in f for w in (*_ROLE_WORDS, "role", "rank", "stage"))]


def _chain_ends_in_name(node: ast.AST) -> bool:
    while isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        node = node.func.value
    return isinstance(node, ast.Attribute) and node.attr in {"name", "display_name"}


def _mentions_role_word(node: ast.AST) -> bool:
    return any(
        isinstance(n, ast.Constant)
        and isinstance(n.value, str)
        and any(word in n.value.lower() for word in _ROLE_WORDS)
        for n in ast.walk(node)
    )


def name_derived_role_checks(source: str) -> list[int]:
    """Lines that test a role word against an object's name (`"elder" in x.name.lower()` etc.)."""
    hits = []
    for node in ast.walk(ast.parse(source)):
        if (
            isinstance(node, ast.Compare)
            and any(isinstance(o, (ast.In, ast.NotIn)) for o in node.ops)
            and _chain_ends_in_name(node.comparators[0])
            and _mentions_role_word(node.left)
        ):
            hits.append(node.lineno)
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr in {"startswith", "endswith", "find", "index", "count", "split"}
            and _chain_ends_in_name(node.func.value)
            and any(_mentions_role_word(arg) for arg in node.args)
        ):
            hits.append(node.lineno)
    return hits


def test_the_scanner_catches_the_old_name_based_pattern() -> None:
    assert name_derived_role_checks('x = "elder" in row.name.lower()\n') == [1]
    assert name_derived_role_checks('x = agent.name.startswith("Master")\n') == [1]
    assert name_derived_role_checks('x = "elder" in row.role\n') == []
    assert name_derived_role_checks('x = building.name == "Hall"\n') == []


def test_no_source_file_derives_a_role_from_a_name() -> None:
    offenders = {
        str(path.relative_to(SRC_ROOT)): hits
        for path in SRC_ROOT.rglob("*.py")
        if (hits := name_derived_role_checks(path.read_text(encoding="utf-8")))
    }
    assert offenders == {}


def _row(name: str, **meta) -> AgentORM:
    return AgentORM(
        id=uuid.uuid4(),
        sect_id=uuid.UUID(int=1),
        name=name,
        cultivation_stage=CultivationStage.FOUNDATION,
        traits=[meta] if meta else [],
        created_at=NOW,
    )


class _ExecuteResult:
    def __init__(self, rows) -> None:
        self._rows = rows

    def scalars(self):
        return self

    def all(self):
        return self._rows


class _RepoSession:
    def __init__(self, rows) -> None:
        self._rows = rows
        self.statements: list[str] = []

    async def execute(self, stmt):
        self.statements.append(str(stmt.compile(compile_kwargs={"literal_binds": True})))
        return _ExecuteResult(self._rows)


@pytest.mark.asyncio
async def test_the_elder_is_found_by_role_not_by_what_the_name_says() -> None:
    decoy = _row("Elder Rowan", role="disciple", founding_order=0)
    real = _row("Mei", role="founding_elder", founding_order=1)
    found = await SQLAlchemyAgentRepository(_RepoSession([decoy, real])).get_first_elder_in_sect(  # type: ignore[arg-type]
        sect_id=uuid.UUID(int=1)
    )
    assert found is real
    only_decoy = SQLAlchemyAgentRepository(_RepoSession([decoy]))  # type: ignore[arg-type]
    assert await only_decoy.get_first_elder_in_sect(sect_id=uuid.UUID(int=1)) is None


@pytest.mark.asyncio
async def test_the_elder_falls_back_to_founding_order_for_rows_without_a_role() -> None:
    first = _row("Master Wen", founding_order=0)
    second = _row("Yu", founding_order=1)
    repo = SQLAlchemyAgentRepository(_RepoSession([first, second]))  # type: ignore[arg-type]
    assert await repo.get_first_elder_in_sect(sect_id=uuid.UUID(int=1)) is second


def _generic_realizations() -> dict[str, dict[str, list[str]]]:
    table: dict[str, dict[str, list[str]]] = {}
    for category, ids in tax.required_realizations().items():
        if category == "tension_scene":
            text = "{elder} faces {lead} while {witness} and {peer} watch (%s)."
        elif category.startswith("tension_"):
            text = "{lead} and {elder} disagree (%s)."
        else:
            text = category + " %s variant"
        table[category] = {i: [text % i, text % i + " two"] for i in ids}
    return table


def _castable(key: str):
    """The real pack's names and titles, with generic fragments so a cast can be composed."""
    path = sorted(PACKS_DIR.glob(f"{key}_*.json"))[-1]
    data = json.loads(path.read_text(encoding="utf-8"))
    data.pop("content_hash", None)
    data["realizations"] = _generic_realizations()
    data["voice_card"]["banned"] = [b for b in data["voice_card"]["banned"] if b == "okay"]
    return PackLoader().load_mapping(data)


@pytest.mark.parametrize("seed", range(25))
def test_cast_roles_are_the_same_whatever_the_culture_names_them(seed: int) -> None:
    sect_id = uuid.UUID(int=seed + 1)
    casts = {key: FoundingCastComposerV2(_castable(key)).compose(sect_id) for key in PACKS}
    for cast in casts.values():
        assert tuple(m.role for m in cast.members) == ROLES
        assert [m.traits["founding_order"] for m in cast.members] == [0, 1, 2, 3, 4]
    names = [tuple(m.name for m in cast.members) for cast in casts.values()]
    assert len(set(names)) == 4


# --- identities for the casts we already generate --------------------------------------------


@pytest.mark.parametrize("key", PACKS)
def test_every_cast_member_has_an_identity_that_reproduces_its_name(key: str) -> None:
    composer = FoundingCastComposerV2(_castable(key))
    for seed in range(20):
        cast = composer.compose(uuid.UUID(int=seed + 50))
        for member in cast.members:
            parts = member.traits["name_parts"]
            identity = CharacterIdentity.from_legacy_name(
                member.name, title=member.traits["title"], name_parts=parts
            )
            assert identity.source is IdentitySource.COMPOSED
            assert identity.formal == member.name
            assert identity.given_name == parts["given"]
            assert identity.lineage_name == parts.get("lineage")
            assert identity.epithet == parts.get("epithet")
            title = member.traits["title"]
            assert identity.display_forms.title_form == f"{title} {member.name}"


class _Scalars:
    def __init__(self, values: list) -> None:
        self._values = values

    def all(self) -> list:
        return self._values


class _ProvisionSession:
    def __init__(self, existing_traits: list | None = None) -> None:
        self.traits = list(existing_traits or [])
        self.added: list[AgentORM] = []

    async def scalars(self, _query):
        return _Scalars(self.traits)

    def add_all(self, agents) -> None:
        self.added.extend(agents)
        self.traits.extend(agent.traits for agent in agents)

    async def flush(self) -> None:
        return None


@pytest.mark.asyncio
@pytest.mark.parametrize("version", [1, 2])
async def test_provisioning_dual_writes_name_and_identity(version: int) -> None:
    session = _ProvisionSession()
    await AuthService(session)._provision_founder_roster(  # type: ignore[arg-type]
        sect_id=uuid.UUID(int=77), created_at=NOW, generation_version=version
    )
    assert len(session.added) == 5
    for row in session.added:
        identity = CharacterIdentity.from_dict(row.identity)
        assert identity.formal == row.name
        assert identity.display_forms.title_form.endswith(row.name)
        assert row.traits[0]["role"] in {"sect_master", "founding_elder", "disciple"}
    if version == 2:
        assert all(
            CharacterIdentity.from_dict(r.identity).source is IdentitySource.COMPOSED
            for r in session.added
        )


@pytest.mark.asyncio
async def test_provisioning_is_idempotent_by_founding_order_not_by_name() -> None:
    renamed = [
        [{"role": "disciple", "founding_order": n, "cast_generation_version": 2}] for n in range(5)
    ]
    session = _ProvisionSession(existing_traits=renamed)
    await AuthService(session)._provision_founder_roster(  # type: ignore[arg-type]
        sect_id=uuid.UUID(int=78), created_at=NOW
    )
    assert session.added == []


@pytest.mark.asyncio
async def test_provisioning_fills_only_missing_founding_orders() -> None:
    have = [[{"role": "sect_master", "founding_order": 0, "cast_generation_version": 2}]]
    session = _ProvisionSession(existing_traits=have)
    await AuthService(session)._provision_founder_roster(  # type: ignore[arg-type]
        sect_id=uuid.UUID(int=79), created_at=NOW
    )
    assert sorted(r.traits[0]["founding_order"] for r in session.added) == [1, 2, 3, 4]


# --- arrivals use identity -------------------------------------------------------------------


def _arrival(kind: ArrivalKind = ArrivalKind.TRAVELER):
    ctx = ArrivalContext(sect_id=uuid.UUID(int=1), host_agent_ids=(uuid.UUID(int=2),))
    return next(a for a in ArrivalPlanner().schedule(ctx, 1, 400) if a.kind is kind)


@pytest.mark.parametrize("key", PACKS)
def test_arrival_presentation_carries_a_consistent_identity(key: str) -> None:
    pack = builtin_registry().latest(key)
    arrival = _arrival()
    shown = present_arrival(arrival, pack)
    assert shown.identity is not None
    assert shown.name == shown.identity.formal
    assert shown.identity.display_forms.title_form.startswith(shown.title or "")
    assert shown == present_arrival(arrival, pack)


def test_arrival_names_avoid_names_already_taken_in_the_sect() -> None:
    pack = builtin_registry().latest("nordic")
    arrival = _arrival()
    first = present_arrival(arrival, pack)
    second = present_arrival(arrival, pack, taken_names={first.name})
    assert second.name != first.name
    everything = {
        f"{given} {lineage}" for given in pack.names.given for lineage in pack.names.lineage
    }
    assert len(everything) == 120
    left = present_arrival(arrival, pack, taken_names=everything - {"Ivar of Ashvik"})
    assert left.name == "Ivar of Ashvik"
    with pytest.raises(ValueError, match="no unused name"):
        present_arrival(arrival, pack, taken_names=everything)


def test_the_materialized_agent_is_named_by_its_identity() -> None:
    arrival = _arrival()
    identity = CharacterIdentity.compose(given_name="Ari", lineage_name="Vale", title="Guest")
    host = Agent(
        id=arrival.host_agent_id,
        sect_id=arrival.sect_id,
        name="Host",
        cultivation_stage=CultivationStage.FOUNDATION,
        created_at=NOW,
    )
    arrived = ArrivalMaterializer().materialize(
        arrival, ArrivalPresentation("ignored", identity=identity), host, now=NOW
    )
    assert arrived.agent.identity == identity and arrived.agent.name == "Ari Vale"
    legacy = ArrivalMaterializer().materialize(
        arrival, ArrivalPresentation("Plain Name"), dataclasses.replace(host), now=NOW
    )
    assert legacy.agent.identity.source is IdentitySource.LEGACY_NAME  # type: ignore[union-attr]
    assert legacy.agent.name == "Plain Name"


class _PersistSession:
    def __init__(self) -> None:
        self.added: list = []

    async def get(self, *_args):
        return None

    def add(self, row) -> None:
        self.added.append(row)

    async def flush(self) -> None:
        return None


@pytest.mark.asyncio
async def test_persisted_arrival_carries_the_identity_record() -> None:
    arrival = _arrival()
    shown = present_arrival(arrival, builtin_registry().latest("scholar"))
    host = Agent(
        id=arrival.host_agent_id,
        sect_id=arrival.sect_id,
        name="Host",
        cultivation_stage=CultivationStage.FOUNDATION,
        created_at=NOW,
    )
    arrived = ArrivalMaterializer().materialize(arrival, shown, host, now=NOW)
    session = _PersistSession()
    await persist_arrival(session, arrived)  # type: ignore[arg-type]
    row = next(r for r in session.added if isinstance(r, AgentORM))
    assert CharacterIdentity.from_dict(row.identity) == shown.identity
    assert row.name == shown.identity.formal  # type: ignore[union-attr]
    assert "role" in row.traits[0] and row.traits[0]["role"] == arrival.kind.value


# --- migration strategy ----------------------------------------------------------------------

MIGRATIONS = ROOT / "alembic" / "versions"
MIGRATION = MIGRATIONS / "2026_10_09_0031_agent_identity.py"


def _revisions() -> dict[str, str | None]:
    found = {}
    for path in MIGRATIONS.glob("2026_*.py"):
        text = path.read_text(encoding="utf-8")
        revision = re.search(r'^revision[^=]*=\s*"([^"]+)"', text, re.M)
        down = re.search(r'^down_revision[^=]*=\s*(None|"([^"]+)")', text, re.M)
        assert revision and down, path.name
        found[revision.group(1)] = down.group(2)
    return found


def test_the_migration_extends_the_single_head() -> None:
    revisions = _revisions()
    assert revisions["2026_10_09_0031"] == "2026_09_29_0030"
    heads = set(revisions) - {d for d in revisions.values() if d}
    assert revisions["2026_10_13_0032"] == "2026_10_09_0031"
    assert revisions["2026_10_13_0033"] == "2026_10_13_0032"
    assert revisions["2026_10_14_0034"] == "2026_10_13_0033"
    assert heads == {"2026_10_14_0034"}


def test_the_migration_is_forward_only_idempotent_and_non_destructive() -> None:
    module = SimpleNamespace()
    exec(compile(MIGRATION.read_text(encoding="utf-8"), str(MIGRATION), "exec"), module.__dict__)
    assert module.FORWARD_ONLY is True
    with pytest.raises(NotImplementedError):
        module.downgrade()
    sql = module.BACKFILL_SQL
    assert "WHERE a.identity IS NULL" in sql
    text = MIGRATION.read_text(encoding="utf-8")
    assert "ADD COLUMN IF NOT EXISTS identity JSONB" in text
    body = text.split("def upgrade", 1)[1].split("def downgrade", 1)[0]
    assert not re.search(r"\b(DROP|DELETE|TRUNCATE|RENAME)\b", body + sql, re.I)
    assert "SET name" not in sql and "uq_agents_sect_id_name" not in body


def test_schema_and_orm_expose_a_nullable_identity_column() -> None:
    column = AgentORM.__table__.c.identity
    assert column.nullable is True
    assert re.search(r"identity\s+JSONB,", (ROOT / "docs" / "schema" / "schema.sql").read_text())
    assert "UNIQUE (sect_id, name)" in (ROOT / "docs" / "schema" / "schema.sql").read_text()


@pytest.mark.asyncio
async def test_the_elder_lookup_does_not_depend_on_which_founders_sort_first() -> None:
    founders = [_row(f"Person {i}", role="disciple", founding_order=i + 2) for i in range(3)]
    elder = _row("Mei", role="founding_elder", founding_order=1)
    session = _RepoSession([*founders, elder])
    found = await SQLAlchemyAgentRepository(session).get_first_elder_in_sect(  # type: ignore[arg-type]
        sect_id=uuid.UUID(int=1)
    )
    assert found is elder
    assert "LIMIT 2" not in session.statements[0]
