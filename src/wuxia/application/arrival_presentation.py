"""Names and titles for arrivals, drawn from the sect's culture pack. Presentation only."""

from __future__ import annotations

from collections.abc import Collection

from wuxia.domain.agents.identity import CharacterIdentity
from wuxia.domain.arrivals import Arrival, ArrivalKind, ArrivalPresentation
from wuxia.domain.culture.manifest import PackManifest
from wuxia.domain.culture.version import PackPin
from wuxia.domain.generation.prng import DeterministicPRNG

PRESENTATION_VERSION = 1
TITLE_ROLE: dict[ArrivalKind, str] = {
    ArrivalKind.VISITOR: "guest",
    ArrivalKind.TRAVELER: "traveler",
    ArrivalKind.MERCHANT: "merchant",
    ArrivalKind.ENVOY: "envoy",
    ArrivalKind.FOREIGN_DISCIPLE: "disciple",
}


def present_arrival(
    arrival: Arrival, pack: PackManifest, taken_names: Collection[str] = ()
) -> ArrivalPresentation:
    """Names already used in the sect are skipped; the draw order stays deterministic."""
    taken = {" ".join(name.split()) for name in taken_names}
    rng = DeterministicPRNG.from_seed(
        "arrival_name", PRESENTATION_VERSION, arrival.id, pack.key, str(pack.version)
    )
    lineages: tuple[str | None, ...] = (
        pack.names.lineage if pack.names.lineage_rule != "none" and pack.names.lineage else (None,)
    )
    title = pack.title_for(TITLE_ROLE[arrival.kind])
    for given, lineage in rng.shuffle([(g, ln) for g in pack.names.given for ln in lineages]):
        identity = CharacterIdentity.compose(given_name=given, lineage_name=lineage, title=title)
        if identity.formal not in taken:
            return ArrivalPresentation(
                name=identity.formal,
                title=title,
                culture_pack=PackPin(pack.key, pack.version, pack.content_hash).to_dict(),
                identity=identity,
            )
    raise ValueError(f"no unused name left in pack {pack.key}@{pack.version}")
