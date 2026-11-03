"""Evidence-backed, replay-stable lifecycle for discoveries that may be lost."""

from __future__ import annotations

import hashlib
import json
import re
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Any


class DiscoveryLifecycleState(StrEnum):
    UNKNOWN = "unknown"
    HYPOTHESIS = "hypothesis"
    DISCOVERY = "discovery"
    TRADITION = "tradition"
    LEGACY = "legacy"
    LOST = "lost"
    FRAGMENTED = "fragmented"
    REDISCOVERED = "rediscovered"


class RecoveryEvidenceKind(StrEnum):
    VERIFIED_FRAGMENT = "verified_fragment"
    INDEPENDENT_RECORD = "independent_record"
    WITNESS_TESTIMONY = "witness_testimony"


class DiscoveryLifecycleRejection(StrEnum):
    INVALID_TRANSITION = "invalid_transition"
    SOURCE_EVENT_REQUIRED = "source_event_required"
    FRAGMENT_REQUIRED = "fragment_required"
    RECOVERY_EVIDENCE_REQUIRED = "recovery_evidence_required"
    RECOVERY_EVIDENCE_INVALID = "recovery_evidence_invalid"


_DIGEST_PATTERN = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class LostDiscovery:
    id: uuid.UUID
    sect_id: uuid.UUID
    discovery_key: str
    source_event_id: uuid.UUID
    lifecycle_state: DiscoveryLifecycleState
    version: int

    def transition(
        self,
        *,
        source_event_id: uuid.UUID,
        to_state: DiscoveryLifecycleState,
        fragments: tuple[DiscoveryFragment, ...] = (),
        recovery_evidence: tuple[RecoveryEvidence, ...] = (),
    ) -> DiscoveryTransition | DiscoveryLifecycleRejection:
        return DiscoveryLifecycle.transition(
            discovery_id=self.id,
            from_state=self.lifecycle_state,
            to_state=to_state,
            source_event_id=source_event_id,
            current_version=self.version,
            fragments=fragments,
            recovery_evidence=recovery_evidence,
        )


@dataclass(frozen=True)
class DiscoveryFragment:
    id: uuid.UUID
    discovery_id: uuid.UUID
    source_event_id: uuid.UUID
    fragment_key: str
    fragment_kind: str
    content_digest: str

    def __post_init__(self) -> None:
        if not self.fragment_key.strip() or not self.fragment_kind.strip():
            raise ValueError("fragment key and kind must be non-empty")
        if _DIGEST_PATTERN.fullmatch(self.content_digest) is None:
            raise ValueError("fragment digest must be a lowercase SHA-256 hex digest")


@dataclass(frozen=True)
class RecoveryEvidence:
    id: uuid.UUID
    discovery_id: uuid.UUID
    source_event_id: uuid.UUID
    evidence_kind: RecoveryEvidenceKind
    fragment_id: uuid.UUID


@dataclass(frozen=True)
class DiscoveryTransition:
    id: uuid.UUID
    discovery_id: uuid.UUID
    source_event_id: uuid.UUID
    from_state: DiscoveryLifecycleState
    to_state: DiscoveryLifecycleState
    version: int
    fragment_ids: tuple[uuid.UUID, ...] = ()
    recovery_evidence_ids: tuple[uuid.UUID, ...] = ()


_ALLOWED_TRANSITIONS = {
    DiscoveryLifecycleState.UNKNOWN: {DiscoveryLifecycleState.HYPOTHESIS},
    DiscoveryLifecycleState.HYPOTHESIS: {DiscoveryLifecycleState.DISCOVERY},
    DiscoveryLifecycleState.DISCOVERY: {
        DiscoveryLifecycleState.TRADITION,
        DiscoveryLifecycleState.LOST,
    },
    DiscoveryLifecycleState.TRADITION: {
        DiscoveryLifecycleState.LEGACY,
        DiscoveryLifecycleState.LOST,
    },
    DiscoveryLifecycleState.LEGACY: {DiscoveryLifecycleState.LOST},
    DiscoveryLifecycleState.LOST: {DiscoveryLifecycleState.FRAGMENTED},
    DiscoveryLifecycleState.FRAGMENTED: {DiscoveryLifecycleState.REDISCOVERED},
    DiscoveryLifecycleState.REDISCOVERED: {DiscoveryLifecycleState.LOST},
}


class DiscoveryLifecycle:
    @staticmethod
    def discovery_id(*, source_event_id: uuid.UUID, discovery_key: str) -> uuid.UUID:
        normalized = discovery_key.strip().lower()
        if not normalized:
            raise ValueError("discovery_key must be non-empty")
        return uuid.uuid5(source_event_id, f"lost-discovery-v1:{normalized}")

    @staticmethod
    def transition(
        *,
        discovery_id: uuid.UUID,
        from_state: DiscoveryLifecycleState,
        to_state: DiscoveryLifecycleState,
        source_event_id: uuid.UUID | None,
        current_version: int = 0,
        fragments: tuple[DiscoveryFragment, ...] = (),
        recovery_evidence: tuple[RecoveryEvidence, ...] = (),
    ) -> DiscoveryTransition | DiscoveryLifecycleRejection:
        if source_event_id is None:
            return DiscoveryLifecycleRejection.SOURCE_EVENT_REQUIRED
        if to_state not in _ALLOWED_TRANSITIONS[from_state]:
            return DiscoveryLifecycleRejection.INVALID_TRANSITION
        if to_state is DiscoveryLifecycleState.FRAGMENTED:
            if not fragments or any(
                fragment.discovery_id != discovery_id for fragment in fragments
            ):
                return DiscoveryLifecycleRejection.FRAGMENT_REQUIRED
        if to_state is DiscoveryLifecycleState.REDISCOVERED:
            if not recovery_evidence:
                return DiscoveryLifecycleRejection.RECOVERY_EVIDENCE_REQUIRED
            fragment_ids = {fragment.id for fragment in fragments}
            if any(
                evidence.discovery_id != discovery_id or evidence.fragment_id not in fragment_ids
                for evidence in recovery_evidence
            ):
                return DiscoveryLifecycleRejection.RECOVERY_EVIDENCE_INVALID
            if any(evidence.source_event_id == source_event_id for evidence in recovery_evidence):
                return DiscoveryLifecycleRejection.RECOVERY_EVIDENCE_INVALID

        return DiscoveryTransition(
            id=uuid.uuid5(
                source_event_id,
                f"discovery-transition-v1:{discovery_id}:{to_state.value}",
            ),
            discovery_id=discovery_id,
            source_event_id=source_event_id,
            from_state=from_state,
            to_state=to_state,
            version=current_version + 1,
            fragment_ids=tuple(sorted((fragment.id for fragment in fragments), key=str)),
            recovery_evidence_ids=tuple(
                sorted((evidence.id for evidence in recovery_evidence), key=str)
            ),
        )


def fragment_digest(structured_content: Mapping[str, Any]) -> str:
    """Hash structured source facts; free-form prose is not a recovery proof."""
    if not isinstance(structured_content, Mapping) or not structured_content:
        raise ValueError("fragment content must be a non-empty structured mapping")
    canonical = json.dumps(
        structured_content,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()
