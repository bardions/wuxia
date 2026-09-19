"""Application services powering the public FastAPI backend."""
import hashlib
import json
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

from wuxia.application.ports import (
    ActivityRepository,
    AgentRepository,
    ChronicleRepository,
    EventRepository,
    PlayerRepository,
    QiAllocationRepository,
    SectActionIdempotencyRepository,
    SectRepository,
)
from wuxia.core.exceptions import (
    DomainError,
    InsufficientMomentumError,
    PlayerNotFoundError,
    RequestIdempotencyConflictError,
    SectNotFoundError,
)
from wuxia.domain.events.models import EventParticipantRole
from wuxia.domain.momentum.models import MomentumAction, calculate_daily_momentum, calculate_momentum_cost
from wuxia.domain.agents.relationship_interactions import RelationshipInteractionKind
from wuxia.domain.sect.models import (
    MasteryEvolutionTier,
    Sect,
    SectEvolutionStage,
    SectIdentitySummary,
    SectMasteryKind,
    SectMasteryState,
    SectIdentityKind,
)
from wuxia.infrastructure.database.orm.activities import ActivityORM
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.qi_allocations import QiAllocationORM
from wuxia.infrastructure.database.orm.stories import StoryORM


class PlayerQueryService:
    def __init__(self, repository: PlayerRepository) -> None:
        self._repository = repository

    async def get_player(
        self,
        *,
        player_id: uuid.UUID | None,
        username: str | None,
    ) -> PlayerORM:
        if player_id is None and username is None:
            raise DomainError("Provide either player_id or username.")
        player = await self._repository.get(player_id=player_id, username=username)
        if player is None:
            raise PlayerNotFoundError("Player not found.")
        return player


class AgentQueryService:
    def __init__(self, repository: AgentRepository) -> None:
        self._repository = repository

    async def list_agents(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID | None,
        limit: int,
        offset: int,
    ) -> Sequence[AgentORM]:
        return await self._repository.list(
            player_id=player_id,
            sect_id=sect_id,
            limit=limit,
            offset=offset,
        )


class EventQueryService:
    def __init__(self, repository: EventRepository) -> None:
        self._repository = repository

    async def list_events(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID | None,
        limit: int,
        offset: int,
    ) -> Sequence[EventORM]:
        return await self._repository.list(
            player_id=player_id,
            sect_id=sect_id,
            limit=limit,
            offset=offset,
        )


class ChronicleQueryService:
    def __init__(self, repository: ChronicleRepository) -> None:
        self._repository = repository

    async def list_chronicle(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID | None,
        limit: int,
        offset: int,
    ) -> Sequence[StoryORM]:
        return await self._repository.list(
            player_id=player_id,
            sect_id=sect_id,
            limit=limit,
            offset=offset,
        )


class StepsService:
    def __init__(
        self,
        *,
        player_repository: PlayerRepository,
        activity_repository: ActivityRepository,
        sect_repository: SectRepository,
        qi_per_thousand_steps: float,
    ) -> None:
        self._player_repository = player_repository
        self._activity_repository = activity_repository
        self._sect_repository = sect_repository
        self._qi_per_thousand_steps = qi_per_thousand_steps

    async def record_steps(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID,
        steps: int,
        recorded_at: datetime,
    ) -> tuple[ActivityORM, float, float, float, float]:
        if steps <= 0:
            raise DomainError("steps must be greater than zero.")

        player = await self._player_repository.get(player_id=player_id, username=None)
        if player is None:
            raise PlayerNotFoundError(f"Player {player_id} does not exist.")

        sect = await self._sect_repository.get(sect_id, for_update=True)
        if sect is None:
            raise SectNotFoundError(f"Sect {sect_id} does not exist.")
        if sect.player_id != player_id:
            raise DomainError("steps must be recorded against the player-owned sect.")

        raw_qi = round((steps / 1000.0) * self._qi_per_thousand_steps, 4)
        normalized_activity = min(float(steps) / 10.0, 100.0)
        momentum_gain = calculate_daily_momentum(
            activity_value=normalized_activity,
            activity_weight=1.0,
            sect_efficiency=0.0,
        )

        sect_model = _sect_from_orm(sect)
        sect_model.add_qi(raw_qi)
        sect_model.add_momentum(momentum_gain)
        _apply_sect_to_orm(sect_model, sect)

        activity = await self._activity_repository.create_steps(
            player_id=player_id,
            sect_id=sect_id,
            magnitude=float(steps),
            raw_qi=raw_qi,
            recorded_at=recorded_at,
        )
        await self._sect_repository.flush()
        return activity, raw_qi, sect.qi_current, sect.momentum_current, sect.momentum_cap


class SectActionService:
    def __init__(
        self,
        *,
        sect_repository: SectRepository,
        agent_repository: AgentRepository | None = None,
        event_repository: EventRepository | None = None,
        relationship_service: object | None = None,
        idempotency_repository: SectActionIdempotencyRepository | None = None,
    ) -> None:
        self._sect_repository = sect_repository
        self._agent_repository = agent_repository
        self._event_repository = event_repository
        self._relationship_service = relationship_service
        self._idempotency_repository = idempotency_repository

    async def execute_action(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID,
        action: MomentumAction | str,
        idempotency_key: str | None = None,
        sect_size: int = 1,
        efficiency_bonus: float = 0.0,
        target_agent_id: uuid.UUID | None = None,
        response_kind: str | None = None,
        occurred_at: datetime | None = None,
    ) -> dict[str, object]:
        action_value = str(action.value if isinstance(action, MomentumAction) else action)
        request_hash = self._request_hash(
            sect_id=sect_id,
            action=action_value,
            sect_size=sect_size,
            efficiency_bonus=efficiency_bonus,
            target_agent_id=target_agent_id,
            response_kind=response_kind,
        )

        if idempotency_key and self._idempotency_repository is not None:
            existing = await self._idempotency_repository.get(
                player_id=player_id,
                idempotency_key=idempotency_key,
            )
            if existing is not None:
                if existing.request_hash != request_hash:
                    raise RequestIdempotencyConflictError(
                        "Idempotency key was reused with a different daily decision payload."
                    )
                return dict(existing.response_payload)

        sect = await self._sect_repository.get(sect_id, for_update=True)
        if sect is None:
            raise SectNotFoundError(f"Sect {sect_id} does not exist.")
        if sect.player_id != player_id:
            raise DomainError("action must be executed against the player-owned sect.")

        target_agent = None
        if target_agent_id is not None:
            if self._agent_repository is None:
                raise DomainError("Targeted sect actions are not configured.")
            target_agent = await self._agent_repository.get_in_sect(agent_id=target_agent_id, sect_id=sect_id)
            if target_agent is None:
                raise DomainError("The selected person does not belong to this sect.")
        if target_agent_id is not None and response_kind not in {"stay_with_them", "ask_what_they_saw", "invite_them_to_speak"}:
            raise DomainError("A founding response must describe how you meet the selected person.")

        cost = calculate_momentum_cost(
            action=action,
            sect_size=sect_size,
            efficiency_bonus=efficiency_bonus,
        )
        momentum_before = float(getattr(sect, "momentum_current", 0.0))
        if momentum_before < cost:
            raise InsufficientMomentumError(
                f"Sect '{sect.name}' has {momentum_before:.2f}% momentum but {cost:.2f}% is required for {action}."
            )

        sect_model = _sect_from_orm(sect)
        sect_model.spend_momentum(cost)
        _apply_sect_to_orm(sect_model, sect)
        await self._sect_repository.flush()

        occurred_at_value = occurred_at or datetime.now(tz=UTC)
        timing_era, duration = self._timing_for_action(sect=sect, occurred_at=occurred_at_value, action=action_value, immediate=target_agent is not None)
        expected_return_at = occurred_at_value + duration
        status = "resolved" if target_agent is not None else "committed"
        resolution_event_id = None if status == "resolved" else uuid.uuid4()
        result: dict[str, object] = {
            "sect_id": sect_id,
            "player_id": player_id,
            "action": action_value,
            "cost": round(cost, 4),
            "momentum_before": round(momentum_before, 4),
            "momentum_after": round(float(sect.momentum_current), 4),
            "qi_current": round(float(sect.qi_current), 4),
            "momentum_current": round(float(sect.momentum_current), 4),
            "occurred_at": occurred_at_value,
            "target_agent_id": target_agent_id,
            "response_kind": response_kind,
            "status": status,
            "timing_era": timing_era,
            "expected_return_at": expected_return_at,
            "completed_at": occurred_at_value if status == "resolved" else None,
            "event_id": resolution_event_id,
        }

        if target_agent is not None and self._event_repository is not None:
            consequence_by_response = {
                "stay_with_them": f"You stayed with {target_agent.name} after the others left. They tried the form again, this time without looking toward the gate.",
                "ask_what_they_saw": f"You asked {target_agent.name} what they saw from the edge of practice. Their answer revealed a tension the elder had missed.",
                "invite_them_to_speak": f"You invited {target_agent.name} to speak before the others. The room became quiet enough for their first honest opinion to be heard.",
            }
            consequence = consequence_by_response[response_kind or "stay_with_them"]
            next_question_by_response = {
                "stay_with_them": f"Will {target_agent.name} return to practice tomorrow without being asked?",
                "ask_what_they_saw": f"Will the elder accept what {target_agent.name} noticed?",
                "invite_them_to_speak": f"Who will answer {target_agent.name} first?",
            }
            event = await self._event_repository.create_training_event(
                sect_id=sect_id,
                agent_id=target_agent.id,
                severity=0.25,
                occurred_at=occurred_at_value,
                context={
                    "system": "founding_era",
                    "action": action_value,
                    "target_agent_id": str(target_agent.id),
                    "target_agent_name": target_agent.name,
                    "response_kind": response_kind,
                    "consequence": consequence,
                    "next_question": next_question_by_response[response_kind or "stay_with_them"],
                    "resolution_mode": "immediate",
                },
            )
            result["event_id"] = event.id
            resolution_event_id = event.id
            result["consequence"] = consequence

            if self._relationship_service is not None and self._agent_repository is not None:
                elder = await self._agent_repository.get_first_elder_in_sect(sect_id=sect_id)
                if elder is not None and elder.id != target_agent.id:
                    interaction_by_response = {
                        "stay_with_them": RelationshipInteractionKind.SHARED_TRAINING,
                        "ask_what_they_saw": RelationshipInteractionKind.PUBLIC_PRAISE,
                        "invite_them_to_speak": RelationshipInteractionKind.PUBLIC_PRAISE,
                    }
                    relationship_result = await self._relationship_service.apply_interaction(
                        sect_id=sect_id,
                        source_agent_id=target_agent.id,
                        target_agent_id=elder.id,
                        interaction_kind=interaction_by_response[response_kind or "stay_with_them"],
                        occurred_at=occurred_at_value,
                    )
                    result["relationship_event_id"] = relationship_result.event_id
                    result["relationship_consequence"] = f"{target_agent.name} and {elder.name} now carry this moment between them."

                    await self._event_repository.create_founding_scene(
                        sect_id=sect_id,
                        participants=[
                            (target_agent.id, EventParticipantRole.TARGET),
                            (elder.id, EventParticipantRole.WITNESS),
                        ],
                        severity=0.3,
                        occurred_at=occurred_at_value + timedelta(microseconds=1),
                        context={
                            "system": "founding_era",
                            "chapter": 2,
                            "resolution_mode": "founding_scene",
                            "scene": f"After practice, {target_agent.name} returned to the gate with the elder's question still between them. The two waited for you to decide whether the lesson should be repeated, examined, or spoken aloud.",
                            "tension": f"{target_agent.name} wants the elder to hear what changed, but the elder is watching to see whether the disciple will speak first.",
                            "next_question": f"Will you ask {target_agent.name} to repeat the form, ask the elder what they noticed, or let the silence stand?",
                            "response_options": [
                                {"kind": "stay_with_them", "label": "Stay with them", "description": "Give the unfinished lesson another quiet moment."},
                                {"kind": "ask_what_they_saw", "label": "Ask what they saw", "description": "Invite the elder to name what changed."},
                                {"kind": "invite_them_to_speak", "label": "Invite them to speak", "description": "Let the disciple decide what the room should hear."},
                            ],
                        },
                    )

        if idempotency_key and self._idempotency_repository is not None:
            response_payload = self._serialize_result(result)
            try:
                await self._idempotency_repository.create(
                    player_id=player_id,
                    sect_id=sect_id,
                    idempotency_key=idempotency_key,
                    request_hash=request_hash,
                    response_payload=response_payload,
                    status=status,
                    timing_era=timing_era,
                    expected_return_at=expected_return_at,
                    completed_at=occurred_at_value if status == "resolved" else None,
                    resolution_event_id=resolution_event_id,
                )
            except TypeError as exc:
                if "unexpected keyword argument" not in str(exc):
                    raise
                await self._idempotency_repository.create(
                    player_id=player_id,
                    sect_id=sect_id,
                    idempotency_key=idempotency_key,
                    request_hash=request_hash,
                    response_payload=response_payload,
                )

        return result

    @staticmethod
    def _timing_for_action(*, sect: object, occurred_at: datetime, action: str, immediate: bool) -> tuple[str, timedelta]:
        if immediate:
            return "founding_era", timedelta(0)
        created_at = getattr(sect, "created_at", occurred_at)
        if not isinstance(created_at, datetime):
            return "founding_era", timedelta(minutes=1)
        age_days = max(1, (occurred_at.date() - created_at.date()).days + 1)
        if age_days <= 7:
            minutes = 30 if action in {"expedition", "split_expedition", "grouped_expedition", "major_expedition"} else 15
            return "early_sect", timedelta(minutes=minutes)
        if age_days < 14:
            return "developing_sect", timedelta(hours=4)
        return "mature_sect", timedelta(hours=12)

    @staticmethod
    def _request_hash(
        *,
        sect_id: uuid.UUID,
        action: str,
        sect_size: int,
        efficiency_bonus: float,
        target_agent_id: uuid.UUID | None,
        response_kind: str | None,
    ) -> str:
        canonical = json.dumps(
            {
                "sect_id": str(sect_id),
                "action": action,
                "sect_size": int(sect_size),
                "efficiency_bonus": round(float(efficiency_bonus), 6),
                "target_agent_id": str(target_agent_id) if target_agent_id else None,
                "response_kind": response_kind,
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    @staticmethod
    def _serialize_result(result: dict[str, object]) -> dict:
        payload: dict[str, object] = {}
        for key, value in result.items():
            if isinstance(value, uuid.UUID):
                payload[key] = str(value)
            elif isinstance(value, datetime):
                payload[key] = value.isoformat()
            else:
                payload[key] = value
        return payload

    async def preview_action(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID,
        action: MomentumAction | str,
        sect_size: int = 1,
        efficiency_bonus: float = 0.0,
    ) -> dict[str, object]:
        sect = await self._sect_repository.get(sect_id, for_update=False)
        if sect is None:
            raise SectNotFoundError(f"Sect {sect_id} does not exist.")
        if sect.player_id != player_id:
            raise DomainError("action preview must target the player-owned sect.")
        try:
            cost = calculate_momentum_cost(action=action, sect_size=sect_size, efficiency_bonus=efficiency_bonus)
        except (KeyError, ValueError) as exc:
            raise DomainError(f"Unsupported sect action: {action}.") from exc
        momentum_before = round(float(getattr(sect, "momentum_current", 0.0)), 4)
        can_execute = momentum_before >= cost
        return {
            "sect_id": sect_id,
            "action": str(action.value if isinstance(action, MomentumAction) else action),
            "cost": round(cost, 4),
            "momentum_before": momentum_before,
            "momentum_after": round(momentum_before - cost, 4) if can_execute else None,
            "can_execute": can_execute,
            "blocking_reason": None if can_execute else "Insufficient Momentum.",
            "expected_outcomes": ["A canonical sect action will be recorded.", "The action may reinforce related evolution signals."],
            "risks": ["Other sect priorities receive less relative attention today."],
            "impacted_factions": [],
        }


class QiAllocationService:
    def __init__(
        self,
        *,
        sect_repository: SectRepository,
        allocation_repository: QiAllocationRepository,
    ) -> None:
        self._sect_repository = sect_repository
        self._allocation_repository = allocation_repository

    async def allocate(
        self,
        *,
        sect_id: uuid.UUID,
        reserve_qi: float,
        operations_qi: float,
        development_qi: float,
        agent_pool_qi: float,
        emergency_qi: float,
        note: str | None,
        allocated_at: datetime,
    ) -> QiAllocationORM:
        amounts = [reserve_qi, operations_qi, development_qi, agent_pool_qi, emergency_qi]
        if any(amount < 0 for amount in amounts):
            raise DomainError("Qi allocation amounts must be non-negative.")

        total = round(sum(amounts), 4)
        if total <= 0:
            raise DomainError("At least one Qi allocation bucket must be greater than zero.")

        sect = await self._sect_repository.get(sect_id, for_update=True)
        if sect is None:
            raise SectNotFoundError(f"Sect {sect_id} does not exist.")

        qi_before = sect.qi_current
        sect_model = _sect_from_orm(sect)
        sect_model.spend_qi(total)
        _apply_sect_to_orm(sect_model, sect)

        allocation = await self._allocation_repository.create(
            sect_id=sect_id,
            qi_before=qi_before,
            qi_after=sect.qi_current,
            reserve_qi=reserve_qi,
            operations_qi=operations_qi,
            development_qi=development_qi,
            agent_pool_qi=agent_pool_qi,
            emergency_qi=emergency_qi,
            note=note,
            allocated_at=allocated_at,
        )
        await self._sect_repository.flush()
        return allocation


def _sect_from_orm(sect: object) -> Sect:
    mastery_states = _deserialize_mastery_states(getattr(sect, "evolution_mastery_states", {}) or {})
    identity_summary = _deserialize_identity_summary(
        getattr(sect, "evolution_identity_summary", {}) or {}
    )
    return Sect(
        id=sect.id,
        player_id=sect.player_id,
        name=sect.name,
        tier=sect.tier,
        qi_current=sect.qi_current,
        qi_lifetime_total=sect.qi_lifetime_total,
        qi_last_updated=sect.qi_last_updated,
        created_at=sect.created_at,
        buildings=[],
        momentum_current=getattr(sect, "momentum_current", 0.0),
        momentum_cap=getattr(sect, "momentum_cap", 100.0),
        momentum_last_updated=getattr(sect, "momentum_last_updated", sect.qi_last_updated),
        specialization=getattr(sect, "specialization", "balanced"),
        specialization_tier=getattr(sect, "specialization_tier", "founder"),
        specialization_history=[],
        mastery_states=mastery_states,
        identity_summary=identity_summary,
    )


def _apply_sect_to_orm(domain_sect: Sect, orm_sect: object) -> None:
    orm_sect.qi_current = domain_sect.qi_current
    orm_sect.qi_lifetime_total = domain_sect.qi_lifetime_total
    orm_sect.qi_last_updated = domain_sect.qi_last_updated
    orm_sect.momentum_current = domain_sect.momentum_current
    orm_sect.momentum_cap = domain_sect.momentum_cap
    orm_sect.momentum_last_updated = domain_sect.momentum_last_updated or domain_sect.qi_last_updated
    orm_sect.specialization = domain_sect.specialization
    orm_sect.specialization_tier = domain_sect.specialization_tier
    orm_sect.evolution_mastery_states = _serialize_mastery_states(domain_sect.mastery_states)
    orm_sect.evolution_identity_summary = _serialize_identity_summary(domain_sect.identity_summary)


def _serialize_mastery_states(
    mastery_states: dict[SectMasteryKind, SectMasteryState]
) -> dict[str, dict[str, object]]:
    return {
        mastery.kind.value: {
            "kind": mastery.kind.value,
            "score": mastery.score,
            "stage": mastery.stage.value,
            "evolution_tier": mastery.evolution_tier.value,
            "last_reinforced_at": mastery.last_reinforced_at.isoformat()
            if mastery.last_reinforced_at is not None
            else None,
        }
        for mastery in mastery_states.values()
    }


def _deserialize_mastery_states(
    raw_states: dict[str, object]
) -> dict[SectMasteryKind, SectMasteryState]:
    mastery_states: dict[SectMasteryKind, SectMasteryState] = {}
    for kind_key, payload in raw_states.items():
        if not isinstance(payload, dict):
            continue
        try:
            kind = SectMasteryKind(payload.get("kind", kind_key))
            stage = SectEvolutionStage(payload.get("stage", SectEvolutionStage.LATENT.value))
            score = float(payload.get("score", 0.0))
        except (TypeError, ValueError):
            continue
        mastery_states[kind] = SectMasteryState(
            kind=kind,
            score=score,
            stage=stage,
            evolution_tier=_parse_mastery_evolution_tier(payload.get("evolution_tier")),
            last_reinforced_at=_parse_datetime(payload.get("last_reinforced_at")),
        )
    return mastery_states


def _serialize_identity_summary(summary: SectIdentitySummary) -> dict[str, object]:
    return {
        "dominant_masteries": [mastery.value for mastery in summary.dominant_masteries],
        "composite_identity": summary.composite_identity,
        "stage": summary.stage.value,
        "identity_key": summary.identity_key,
        "identity_kind": summary.identity_kind.value if summary.identity_kind is not None else None,
        "identity_name": summary.identity_name,
        "tradition_score": summary.tradition_score,
        "support_masteries": [mastery.value for mastery in summary.support_masteries],
        "tradition_scores": {
            mastery.value: score for mastery, score in summary.tradition_scores.items()
        },
        "mastery_focus_tier": summary.mastery_focus_tier.value,
        "discovered_halls": list(summary.discovered_halls),
        "hall_history": summary.hall_history,
        "discovered_schools": list(summary.discovered_schools),
        "school_history": summary.school_history,
        "discovered_traditions": list(summary.discovered_traditions),
    }


def _deserialize_identity_summary(raw_summary: dict[str, object]) -> SectIdentitySummary:
    dominant = raw_summary.get("dominant_masteries", [])
    if not isinstance(dominant, list):
        dominant = []
    composite_identity = raw_summary.get("composite_identity")
    identity_key = raw_summary.get("identity_key")
    identity_kind_raw = raw_summary.get("identity_kind")
    identity_name = raw_summary.get("identity_name")
    support_raw = raw_summary.get("support_masteries", [])
    tradition_scores_raw = raw_summary.get("tradition_scores", {})
    mastery_focus_tier_raw = raw_summary.get("mastery_focus_tier")
    discovered_halls_raw = raw_summary.get("discovered_halls", [])
    hall_history_raw = raw_summary.get("hall_history", {})
    discovered_schools_raw = raw_summary.get("discovered_schools", [])
    school_history_raw = raw_summary.get("school_history", {})
    discovered_traditions_raw = raw_summary.get("discovered_traditions", [])
    stage_value = raw_summary.get("stage", SectEvolutionStage.LATENT.value)
    try:
        stage = SectEvolutionStage(stage_value)
    except (TypeError, ValueError):
        stage = SectEvolutionStage.LATENT
    try:
        identity_kind = SectIdentityKind(identity_kind_raw) if identity_kind_raw is not None else None
    except (TypeError, ValueError):
        identity_kind = None
    dominant_masteries: list[SectMasteryKind] = []
    for item in dominant:
        try:
            dominant_masteries.append(SectMasteryKind(item))
        except (TypeError, ValueError):
            continue
    support_masteries: list[SectMasteryKind] = []
    if isinstance(support_raw, list):
        for item in support_raw:
            try:
                support_masteries.append(SectMasteryKind(item))
            except (TypeError, ValueError):
                continue
    tradition_scores: dict[SectMasteryKind, float] = {}
    if isinstance(tradition_scores_raw, dict):
        for mastery_key, score in tradition_scores_raw.items():
            try:
                tradition_scores[SectMasteryKind(str(mastery_key))] = float(score)
            except (TypeError, ValueError):
                continue
    return SectIdentitySummary(
        dominant_masteries=tuple(dominant_masteries),
        composite_identity=composite_identity if isinstance(composite_identity, str) else None,
        stage=stage,
        identity_key=identity_key if isinstance(identity_key, str) else None,
        identity_kind=identity_kind,
        identity_name=identity_name if isinstance(identity_name, str) else None,
        tradition_score=float(raw_summary.get("tradition_score", 0.0) or 0.0),
        support_masteries=tuple(support_masteries),
        tradition_scores=tradition_scores,
        mastery_focus_tier=_parse_mastery_evolution_tier(mastery_focus_tier_raw),
        discovered_halls=tuple(item for item in discovered_halls_raw if isinstance(item, str))
        if isinstance(discovered_halls_raw, list)
        else (),
        hall_history={
            str(key): int(value)
            for key, value in hall_history_raw.items()
            if isinstance(key, str) and isinstance(value, int) and value >= 0
        }
        if isinstance(hall_history_raw, dict)
        else {},
        discovered_schools=tuple(item for item in discovered_schools_raw if isinstance(item, str))
        if isinstance(discovered_schools_raw, list)
        else (),
        school_history={
            str(key): int(value)
            for key, value in school_history_raw.items()
            if isinstance(key, str) and isinstance(value, int) and value >= 0
        }
        if isinstance(school_history_raw, dict)
        else {},
        discovered_traditions=tuple(item for item in discovered_traditions_raw if isinstance(item, str))
        if isinstance(discovered_traditions_raw, list)
        else (),
    )


def _parse_mastery_evolution_tier(value: object) -> MasteryEvolutionTier:
    try:
        return MasteryEvolutionTier(value)
    except (TypeError, ValueError):
        return MasteryEvolutionTier.INDIVIDUAL


def _parse_datetime(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None