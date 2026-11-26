"""Founding cast composer V2.

The simulation owns structure (archetypes, trait ids, tension kernels, compatibility rules).
A culture pack owns wording (names, value priors, realization fragments). All randomness comes
from DeterministicPRNG streams seeded by (sect id, pack key, pack version), so a cast is
reproducible for as long as its pack version exists. Results are persisted at creation and
never regenerated.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

from wuxia.domain.agents.models import CultivationStage
from wuxia.domain.culture.errors import PackError
from wuxia.domain.culture.manifest import PackManifest
from wuxia.domain.culture.version import PackPin
from wuxia.domain.generation import cast_taxonomy as tax
from wuxia.domain.generation.prng import ALGORITHM_ID, DeterministicPRNG

GENERATION_VERSION = 2

ROLES = ("sect_master", "founding_elder", "disciple", "disciple", "disciple")
TITLE_ROLE = {"sect_master": "founder", "founding_elder": "elder", "disciple": "disciple"}
STAGES = (
    CultivationStage.FOUNDATION,
    CultivationStage.FOUNDATION,
    CultivationStage.QI_CONDENSATION,
    CultivationStage.QI_CONDENSATION,
    CultivationStage.QI_CONDENSATION,
)
LEAD, WITNESS, PEER = 2, 3, 4


class CastPackCoverageError(PackError):
    """The pack lacks wording the composer needs for some simulation-owned ids."""


def missing_realizations(pack: PackManifest) -> tuple[str, ...]:
    missing: list[str] = []
    for category, ids in tax.required_realizations().items():
        missing.extend(f"{category}.{i}" for i in ids if not pack.realization(category, i))
    return tuple(missing)


@dataclass(frozen=True)
class CastTension:
    id: str
    kind: str
    a: int
    b: int


@dataclass(frozen=True)
class CastMember:
    order: int
    role: str
    stage: CultivationStage
    name: str
    traits: dict[str, Any]


@dataclass(frozen=True)
class FoundingCast:
    sect_id: uuid.UUID
    pack: PackPin
    kernel_id: str
    members: tuple[CastMember, ...]
    tensions: tuple[CastTension, ...]

    def to_roster(self) -> tuple[tuple[str, CultivationStage, dict[str, Any]], ...]:
        """Same shape V1 produced, so provisioning code is version-agnostic."""
        return tuple((m.name, m.stage, m.traits) for m in self.members)


class FoundingCastComposerV2:
    def __init__(self, pack: PackManifest) -> None:
        missing = missing_realizations(pack)
        if missing:
            preview = ", ".join(missing[:8])
            raise CastPackCoverageError(
                f"Pack {pack.key}@{pack.version} lacks {len(missing)} realization(s): {preview}"
            )
        self._pack = pack

    @property
    def pin(self) -> PackPin:
        return PackPin(self._pack.key, self._pack.version, self._pack.content_hash)

    def compose(self, sect_id: uuid.UUID) -> FoundingCast:
        pack = self._pack
        root = DeterministicPRNG.from_seed(
            "founding_cast", GENERATION_VERSION, sect_id, pack.key, str(pack.version)
        )

        kernel = root.fork("kernel").choose(tax.TENSION_KERNELS)
        archetypes = self._draw_archetypes(root.fork("archetypes"), kernel)
        names = self._draw_names(root.fork("names"))
        trait_ids = self._draw_trait_ids(root.fork("traits"), archetypes)
        values = [self._draw_values(root.fork("values", i), a) for i, a in enumerate(archetypes)]
        text_rng = root.fork("text")
        display = {
            "elder": names[1]["display"],
            "lead": names[LEAD]["display"],
            "witness": names[WITNESS]["display"],
            "peer": names[PEER]["display"],
        }
        tensions = self._build_tensions(kernel, archetypes)

        members = []
        for order, archetype in enumerate(archetypes):
            role = ROLES[order]
            member_name = names[order]["display"]
            if member_name is None:
                raise CastPackCoverageError(
                    f"Pack {pack.key}@{pack.version} produced no display name "
                    f"for cast member {order}"
                )
            canonical = {cat: trait_ids[cat][order] for cat, _ in tax.TRAIT_CATEGORIES}
            realized = {
                "label": text_rng.choose(pack.realization("archetype_label", archetype.id)),
                "opening_line": text_rng.choose(pack.realization("archetype_line", archetype.id)),
                "relationship_stake": text_rng.choose(
                    pack.realization("archetype_stake", archetype.id)
                ),
                **{
                    cat: text_rng.choose(pack.realization(cat, canonical[cat]))
                    for cat, _ in tax.TRAIT_CATEGORIES
                },
            }
            traits: dict[str, Any] = {
                "role": role,
                "founding_order": order,
                "title": pack.title_for(TITLE_ROLE[role]),
                "cast_generation_version": GENERATION_VERSION,
                "cast_seed": str(sect_id),
                "cast_prng": ALGORITHM_ID,
                "culture_pack": self.pin.to_dict(),
                "name_parts": {k: v for k, v in names[order].items() if v is not None},
                "archetype": archetype.id,
                "stance": archetype.stance,
                "temperament": realized["label"],
                "canonical": canonical,
                "ambition": realized["desire"],
                "fear": realized["fear"],
                "behavior_cue": realized["habit"],
                "dilemma": realized["flaw"],
                "opening_line": realized["opening_line"],
                "relationship_stake": realized["relationship_stake"],
                "value_profile": values[order],
                "tensions": [
                    {"id": t.id, "kind": t.kind, "with": t.b if t.a == order else t.a}
                    for t in tensions
                    if order in (t.a, t.b)
                ],
            }
            members.append(
                CastMember(
                    order=order,
                    role=role,
                    stage=STAGES[order],
                    name=member_name,
                    traits=traits,
                )
            )

        lead_traits = members[LEAD].traits
        lead_traits["opening_kernel"] = kernel.id
        if kernel.id == "overlooked_detail":
            lead_traits["opening_situation_key"] = "founding.courtyard_record.v1"
        for field, category in (
            ("opening_scene", "tension_scene"),
            ("opening_tension", "tension_tension"),
            ("opening_question", "tension_question"),
        ):
            template = text_rng.choose(pack.realization(category, kernel.id))
            lead_traits[field] = template.format_map(display)

        return FoundingCast(
            sect_id=sect_id,
            pack=self.pin,
            kernel_id=kernel.id,
            members=tuple(members),
            tensions=tensions,
        )

    @staticmethod
    def _draw_archetypes(rng: DeterministicPRNG, kernel: tax.TensionKernel) -> list[tax.Archetype]:
        lead = rng.choose(kernel.leads)
        elder = rng.choose(kernel.elders)
        master = rng.choose(tax.MASTER_ARCHETYPES)
        others = rng.shuffle([d for d in tax.DISCIPLE_ARCHETYPES if d != lead])
        ids = [master, elder, lead, others[0], others[1]]
        return [tax.ARCHETYPES_BY_ID[i] for i in ids]

    def _draw_names(self, rng: DeterministicPRNG) -> list[dict[str, str | None]]:
        spec = self._pack.names
        picks = rng.shuffle(range(len(spec.given)))[: len(ROLES)]
        result: list[dict[str, str | None]] = []
        for order, index in enumerate(picks):
            given = spec.given[index]
            lineage = rng.choose(spec.lineage) if spec.lineage_rule != "none" else None
            epithet = rng.choose(spec.epithets) if order < 2 and spec.epithets else None
            result.append(
                {
                    "given": given,
                    "lineage": lineage,
                    "epithet": epithet,
                    "display": given if lineage is None else f"{given} {lineage}",
                }
            )
        return result

    @staticmethod
    def _draw_trait_ids(
        rng: DeterministicPRNG, archetypes: list[tax.Archetype]
    ) -> dict[str, list[str]]:
        """Distinct ids per category across the cast; always solvable (see taxonomy)."""
        attribute = {"desire": "desires", "fear": "fears", "habit": "habits", "flaw": "flaws"}
        assigned: dict[str, list[str]] = {}
        for category, _ in tax.TRAIT_CATEGORIES:
            options = [rng.shuffle(getattr(a, attribute[category])) for a in archetypes]
            chosen: list[str] = []

            def place(
                i: int, options: list[list[str]] = options, chosen: list[str] = chosen
            ) -> bool:
                if i == len(options):
                    return True
                for candidate in options[i]:
                    if candidate not in chosen:
                        chosen.append(candidate)
                        if place(i + 1):
                            return True
                        chosen.pop()
                return False

            if not place(0):
                raise AssertionError("taxonomy guarantees a distinct assignment")
            assigned[category] = chosen
        return assigned

    def _draw_values(self, rng: DeterministicPRNG, archetype: tax.Archetype) -> dict[str, int]:
        leans = dict(archetype.leans)
        profile = {}
        for axis in tax.VALUE_AXES:
            prior = self._pack.value_range(axis)
            base = rng.next_int(prior.low, prior.high)
            profile[axis] = max(0, min(100, base + leans.get(axis, 0)))
        return profile

    @staticmethod
    def _build_tensions(
        kernel: tax.TensionKernel, archetypes: list[tax.Archetype]
    ) -> tuple[CastTension, ...]:
        master, elder, lead, witness, peer = archetypes
        return (
            CastTension("opening", kernel.id, 1, LEAD),
            CastTension("master_elder", tax.friction_kind(master, elder), 0, 1),
            CastTension("lead_witness", tax.friction_kind(lead, witness), LEAD, WITNESS),
            CastTension("lead_peer", tax.friction_kind(lead, peer), LEAD, PEER),
        )
