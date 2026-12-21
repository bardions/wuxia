"""Application services powering the public FastAPI backend."""

import hashlib
import json
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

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
from wuxia.core.config import settings
from wuxia.core.exceptions import (
    DomainError,
    InsufficientMomentumError,
    PlayerNotFoundError,
    RequestIdempotencyConflictError,
    SectNotFoundError,
)
from wuxia.domain.agents.memory_hooks import build_founding_response_memory_hooks
from wuxia.domain.agents.relationship_interactions import RelationshipInteractionKind
from wuxia.domain.agents.research_focus import ResearchFocus, parse_research_focus
from wuxia.domain.agents.research_timing import build_research_timing_effect
from wuxia.domain.events.models import EventParticipantRole
from wuxia.domain.momentum.models import (
    EXECUTABLE_MOMENTUM_ACTIONS,
    MomentumAction,
    calculate_daily_momentum,
    calculate_momentum_cost,
)
from wuxia.domain.sect.evidence import EvidenceRecord, MemoryInterpretation
from wuxia.domain.sect.models import (
    MasteryEvolutionTier,
    Sect,
    SectEvolutionStage,
    SectIdentityKind,
    SectIdentitySummary,
    SectMasteryKind,
    SectMasteryState,
    SectSpecialization,
    SectSpecializationTier,
)
from wuxia.infrastructure.database.orm.activities import ActivityORM
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.qi_allocations import QiAllocationORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.stories import StoryORM

if TYPE_CHECKING:
    from wuxia.application.memory_service import MemoryMaterializationService
    from wuxia.application.relationship_service import RelationshipService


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
        relationship_service: "RelationshipService | None" = None,
        idempotency_repository: SectActionIdempotencyRepository | None = None,
        memory_service: "MemoryMaterializationService | None" = None,
    ) -> None:
        self._sect_repository = sect_repository
        self._agent_repository = agent_repository
        self._event_repository = event_repository
        self._relationship_service = relationship_service
        self._idempotency_repository = idempotency_repository
        self._memory_service = memory_service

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
        acting_agent_id: uuid.UUID | None = None,
        research_focus: ResearchFocus | str | None = None,
        response_kind: str | None = None,
        occurred_at: datetime | None = None,
    ) -> dict[str, object]:
        action_value = self._validate_executable_action(action)
        focus = parse_research_focus(research_focus)
        if focus is not None and action_value != MomentumAction.RESEARCH.value:
            raise DomainError("A research focus can only be assigned to a research action.")
        request_hash = self._request_hash(
            sect_id=sect_id,
            action=action_value,
            sect_size=1,
            efficiency_bonus=0.0,
            target_agent_id=target_agent_id,
            acting_agent_id=acting_agent_id,
            research_focus=focus,
            response_kind=response_kind,
        )

        if self._idempotency_repository is not None:
            await self._idempotency_repository.lock_player_scope(player_id=player_id)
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
                response_payload = dict(existing.response_payload)
                response_payload.setdefault("action_id", existing.id)
                return response_payload

        if focus is not None and not settings.research_focus_enabled:
            raise DomainError("Research focus selection is not currently enabled.")

        sect = await self._sect_repository.get(sect_id, for_update=True)
        if sect is None:
            raise SectNotFoundError(f"Sect {sect_id} does not exist.")
        if sect.player_id != player_id:
            raise DomainError("action must be executed against the player-owned sect.")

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
                response_payload = dict(existing.response_payload)
                response_payload.setdefault("action_id", existing.id)
                return response_payload

        target_agent = None
        if target_agent_id is not None:
            if self._agent_repository is None:
                raise DomainError("Targeted sect actions are not configured.")
            target_agent = await self._agent_repository.get_in_sect(
                agent_id=target_agent_id, sect_id=sect_id
            )
            if target_agent is None:
                raise DomainError("The selected person does not belong to this sect.")
        acting_agent = None
        wisdom_snapshot = None
        if acting_agent_id is not None:
            if action_value != MomentumAction.RESEARCH.value:
                raise DomainError("An acting agent can only be assigned to a research action.")
            if target_agent_id is not None:
                raise DomainError(
                    "A research actor cannot be combined with a founding-response target."
                )
            if self._agent_repository is None:
                raise DomainError("Assigned research actors are not configured.")
            acting_agent, wisdom_snapshot = await self._agent_repository.research_wisdom_snapshot(
                agent_id=acting_agent_id,
                sect_id=sect_id,
            )
            if acting_agent is None:
                raise DomainError("The selected research actor does not belong to this sect.")
        if target_agent_id is not None and response_kind not in {
            "stay_with_them",
            "ask_what_they_saw",
            "invite_them_to_speak",
        }:
            raise DomainError("A founding response must describe how you meet the selected person.")

        founding_simulation_date = None
        if target_agent is not None and self._event_repository is not None:
            founding_simulation_date = await self._event_repository.founding_simulation_date(
                sect_id=sect_id
            )
            if founding_simulation_date is None:
                raise DomainError(
                    "Founding response requires canonical simulation-date provenance."
                )

        cost = calculate_momentum_cost(
            action=action,
        )
        momentum_before = float(getattr(sect, "momentum_current", 0.0))
        if momentum_before < cost:
            raise InsufficientMomentumError(
                f"Sect '{sect.name}' has {momentum_before:.2f}% "
                f"momentum but {cost:.2f}% is required for {action}."
            )

        occurred_at_value = occurred_at or datetime.now(tz=UTC)
        timing_era, duration = self._timing_for_action(
            sect=sect,
            occurred_at=occurred_at_value,
            action=action_value,
            immediate=target_agent is not None,
        )
        timing_effect = None
        if action_value == MomentumAction.RESEARCH.value and target_agent is None:
            timing_effect = build_research_timing_effect(
                base_seconds=duration.days * 86400 + duration.seconds,
                researcher_id=acting_agent.id if acting_agent is not None else None,
                wisdom=wisdom_snapshot,
                enabled=settings.wisdom_research_effect_enabled,
            )
            duration = timedelta(seconds=timing_effect.effective_duration_seconds)
        expected_return_at = occurred_at_value + duration
        sect_model = _sect_from_orm(sect)
        sect_model.spend_momentum(cost)
        _apply_sect_to_orm(sect_model, sect)
        await self._sect_repository.flush()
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
            "acting_agent_id": acting_agent.id if acting_agent is not None else None,
            "research_focus": focus.value if focus is not None else None,
            "response_kind": response_kind,
            "status": status,
            "timing_era": timing_era,
            "expected_return_at": expected_return_at,
            "completed_at": occurred_at_value if status == "resolved" else None,
            "event_id": resolution_event_id,
        }
        if timing_effect is not None:
            result["research_timing_effect"] = timing_effect.model_dump(mode="json")

        if target_agent is not None and self._event_repository is not None:
            assert founding_simulation_date is not None
            completed_founding_count = (
                await self._event_repository.completed_founding_response_count(
                    player_id=player_id, sect_id=sect_id
                )
            )
            current_step = completed_founding_count + 1

            elder_name = "the elder"
            founding_elder = None
            if self._agent_repository is not None:
                elder = await self._agent_repository.get_first_elder_in_sect(sect_id=sect_id)
                founding_elder = elder
                elder_name = elder.name if elder is not None else elder_name

            if current_step == 1:
                consequence_by_response = {
                    "stay_with_them": (
                        f"You stayed beside {target_agent.name} after the "
                        f"exchange. They explained the detail they had "
                        f"noticed, and the elder listened without interrupting."
                    ),
                    "ask_what_they_saw": (
                        f"You asked the elder what concerned him. He explained the risk "
                        f"he saw, and {target_agent.name} listened before answering."
                    ),
                    "invite_them_to_speak": (
                        f"You invited {target_agent.name} to answer before the circle. "
                        f"The elder gave them room to explain what he had missed."
                    ),
                }
                next_question_by_response = {
                    "stay_with_them": (
                        f"Will {target_agent.name} trust the elder with another concern?"
                    ),
                    "ask_what_they_saw": (
                        f"Will {target_agent.name} feel heard after the elder explains his concern?"
                    ),
                    "invite_them_to_speak": (
                        f"Will the other disciples support {target_agent.name}'s account?"
                    ),
                }
                next_scene = {
                    "chapter": 2,
                    "scene": (
                        f"After the first gathering, {target_agent.name} "
                        f"and the elder remained at the mountain gate "
                        f"while the elder considered the disciple's account."
                    ),
                    "tension": (
                        f"{target_agent.name} has spoken up once. The circle is waiting to "
                        f"see whether the elder will make room for another point of view."
                    ),
                    "next_question": (
                        f"How will you guide the circle after {target_agent.name} has spoken?"
                    ),
                    "response_options": [
                        {
                            "kind": "stay_with_them",
                            "label": "Drill Fundamental Stance",
                            "description": (
                                "Repetition turns technique into innate martial instinct."
                            ),
                        },
                        {
                            "kind": "ask_what_they_saw",
                            "label": "Seek Elder's Insight",
                            "description": (
                                "Invite the elder to impart the secret breath transition."
                            ),
                        },
                        {
                            "kind": "invite_them_to_speak",
                            "label": "Open Courtyard Discussion",
                            "description": (
                                "Encourage the whole circle to analyze the form together."
                            ),
                        },
                    ],
                }
            elif current_step == 2:
                consequence_by_response = {
                    "stay_with_them": (
                        f"Under your instruction, {target_agent.name} repeated the form thirty "
                        f"times. Their martial poise solidified into unwavering foundation."
                    ),
                    "ask_what_they_saw": (
                        f"The elder demonstrated the hidden breath "
                        f"transition. {target_agent.name} experienced "
                        f"a moment of enlightenment as Qi aligned."
                    ),
                    "invite_them_to_speak": (
                        "The circle debated the technique openly. A shared martial in"
                        "sight spread among all disciples, bonding the group."
                    ),
                }
                next_question_by_response = {
                    "stay_with_them": (
                        "How will the disciples channel this new stability during eve"
                        "ning meditation?"
                    ),
                    "ask_what_they_saw": (
                        "Will the disciples maintain this Qi alignment through the night?"
                    ),
                    "invite_them_to_speak": (
                        "Who will lead the disciples in the next cultivation breakthrough?"
                    ),
                }
                next_scene = {
                    "chapter": 3,
                    "scene": (
                        "As dusk settles over the peaks, faint Qi resonance stirs wit"
                        "hin the disciples' meridians. The quiet mountain air hums wi"
                        "th spiritual warmth."
                    ),
                    "tension": (
                        "The young cultivators feel the first stirrings of internal Q"
                        "i and seek guidance on how to temper their minds."
                    ),
                    "next_question": (
                        "How will the sect spend its first evening cultivation session?"
                    ),
                    "response_options": [
                        {
                            "kind": "stay_with_them",
                            "label": "Courtyard Breath Meditation",
                            "description": (
                                "Lead the disciples in calm, synchronized breath-gathering un"
                                "der the stars."
                            ),
                        },
                        {
                            "kind": "ask_what_they_saw",
                            "label": "Perimeter Awareness Patrol",
                            "description": (
                                "Send disciple pairs to test their spiritual senses along the"
                                " mountain ridge."
                            ),
                        },
                        {
                            "kind": "invite_them_to_speak",
                            "label": "Decipher Ancient Tablet",
                            "description": (
                                "Gather around the courtyard stone tablet to interpret its we"
                                "athered scripture."
                            ),
                        },
                    ],
                }
            elif current_step == 3:
                consequence_by_response = {
                    "stay_with_them": (
                        f"The communal meditation settled the mountain into stillness. "
                        f"{target_agent.name}'s Qi expanded smoothly without hindrance."
                    ),
                    "ask_what_they_saw": (
                        f"{target_agent.name} patrolled the mountain ridge, discovering "
                        f"wild spirit herbs and feeling the mountain's elemental pulse."
                    ),
                    "invite_them_to_speak": (
                        "Deciphering the ancient tablet revealed forgotten cultivatio"
                        "n mantras, uniting the disciples in purpose."
                    ),
                }
                next_question_by_response = {
                    "stay_with_them": "What opportunities will dawn bring to the mountain?",
                    "ask_what_they_saw": "Will the scouts find safe paths down to the valley?",
                    "invite_them_to_speak": (
                        "How will the sect practice the newly deciphered mantra?"
                    ),
                }
                next_scene = {
                    "chapter": 4,
                    "scene": (
                        "At dawn, distant courier birds and wild beast cries echo fro"
                        "m the misty valley below. The outside world begins to stir."
                    ),
                    "tension": (
                        "Neighboring factions and untamed frontier valleys lie beyond"
                        " the gate. The sect must choose its stance toward the outer "
                        "realm."
                    ),
                    "next_question": "How will the sect engage with the frontier valley below?",
                    "response_options": [
                        {
                            "kind": "stay_with_them",
                            "label": "Dispatch Scouting Pair",
                            "description": (
                                "Send agile disciples to harvest wild spirit herbs and chart "
                                "the passes."
                            ),
                        },
                        {
                            "kind": "ask_what_they_saw",
                            "label": "Fortify Mountain Wards",
                            "description": (
                                "Direct attention toward reinforcing the protective barrier a"
                                "nd watchtowers."
                            ),
                        },
                        {
                            "kind": "invite_them_to_speak",
                            "label": "Send Diplomatic Greeting",
                            "description": (
                                "Dispatch an emissary to deliver peaceful greetings to neighb"
                                "oring pavilions."
                            ),
                        },
                    ],
                }
            elif current_step == 4:
                consequence_by_response = {
                    "stay_with_them": (
                        f"{target_agent.name} returned from the valley with valuable "
                        f"spirit materials and a clear chart of neighboring boundaries."
                    ),
                    "ask_what_they_saw": (
                        "The mountain gate now stands reinforced with protective spir"
                        "it wards, safeguarding the inner sanctuary."
                    ),
                    "invite_them_to_speak": (
                        f"Valley travelers and merchants have acknowledged "
                        f"the rising banner of {sect.name} with goodwill."
                    ),
                }
                next_question_by_response = {
                    "stay_with_them": (
                        f"Will {target_agent.name} want to speak "
                        f"for the circle when the gate opens?"
                    ),
                    "ask_what_they_saw": (
                        f"Will the elder trust {target_agent.name} to carry the circle's account?"
                    ),
                    "invite_them_to_speak": (
                        f"Who will stand beside {target_agent.name} when the circle is heard?"
                    ),
                }
                next_scene = {
                    "chapter": 5,
                    "scene": (
                        f"As the founding circle prepares to open the "
                        f"gate, {target_agent.name} asks to speak for the "
                        f"sect. {elder_name} hesitates, concerned that "
                        f"one voice should not carry everyone's account."
                    ),
                    "tension": (
                        f"{target_agent.name} wants the circle to be heard. {elder_name} "
                        f"is unsure whether the disciple should speak for everyone."
                    ),
                    "next_question": (
                        f"How will you respond to {target_agent.name}'s "
                        f"request to represent the circle?"
                    ),
                    "response_options": [
                        {
                            "kind": "stay_with_them",
                            "label": f"Hear {target_agent.name} privately",
                            "description": (
                                "Make room for their concern before deciding what the circle "
                                "should say."
                            ),
                        },
                        {
                            "kind": "ask_what_they_saw",
                            "label": f"Ask {elder_name} what worries him",
                            "description": (
                                "Understand why the elder hesitates to choose one speaker."
                            ),
                        },
                        {
                            "kind": "invite_them_to_speak",
                            "label": f"Let {target_agent.name} answer the circle",
                            "description": (
                                "Give the disciple a chance to speak while the others listen."
                            ),
                        },
                    ],
                }
            elif current_step == 5:
                consequence_by_response = {
                    "stay_with_them": (
                        f"You heard {target_agent.name} privately before the "
                        f"circle decided how to present itself beyond the gate."
                    ),
                    "ask_what_they_saw": (
                        f"The elder explained his concern, and {target_agent.name} "
                        f"heard why he hesitated to choose one speaker."
                    ),
                    "invite_them_to_speak": (
                        f"{target_agent.name} answered before the circle, and the "
                        f"founding members listened before deciding how to open the gate."
                    ),
                }
                next_question_by_response = {
                    "stay_with_them": (
                        f"Will {target_agent.name} still want to "
                        f"speak when the first visitors arrive?"
                    ),
                    "ask_what_they_saw": (
                        f"Will the elder make room for {target_agent.name}'s "
                        f"account before the gate opens?"
                    ),
                    "invite_them_to_speak": (
                        "Whose voice will represent the sect when the wider realm answers?"
                    ),
                }
                next_scene = {
                    "chapter": 6,
                    "scene": (
                        "The founding circle gathers before the Grand Sanctum. Five n"
                        "ames have turned a quiet mountain into a living lineage with"
                        " history, bonds, and renown."
                    ),
                    "tension": (
                        "The founding era reaches its grand culmination! The gate ope"
                        "ns to the entire living realm."
                    ),
                    "next_question": (
                        "Will you seal the founding charter and open the sect to the "
                        "Nine Provinces?"
                    ),
                    "response_options": [
                        {
                            "kind": "stay_with_them",
                            "label": "Seal the Founding Charter",
                            "description": (
                                "Formally register the sect in the provincial annals and unlo"
                                "ck the living realm."
                            ),
                        },
                        {
                            "kind": "ask_what_they_saw",
                            "label": "Swear Eternal Brotherhood",
                            "description": (
                                "Bind all disciples in sacred fellowship before stepping into"
                                " the wider world."
                            ),
                        },
                        {
                            "kind": "invite_them_to_speak",
                            "label": "Ring the Great Bell of Dawn",
                            "description": (
                                "Broadcast the dawn of a new martial power across the Nine Pr"
                                "ovinces."
                            ),
                        },
                    ],
                }
            else:
                consequence_by_response = {
                    "stay_with_them": (
                        f"The founding charter of {sect.name} has been officially "
                        f"sealed! The living realm is now fully open to your sect."
                    ),
                    "ask_what_they_saw": (
                        "The sacred oath of brotherhood is sworn! All disciples stand"
                        " united as the living realm opens."
                    ),
                    "invite_them_to_speak": (
                        f"The great bell of dawn resounds across the mountain "
                        f"valleys! {sect.name} has formally entered the Nine Provinces."
                    ),
                }
                next_question_by_response = {
                    "stay_with_them": (
                        "Which person from the founding circle will you trust to meet"
                        " the first visitor?"
                    ),
                    "ask_what_they_saw": (
                        "What will the circle choose to carry beyond the mountain gate?"
                    ),
                    "invite_them_to_speak": (
                        "Whose voice will represent the sect when the wider realm answers?"
                    ),
                }
                next_scene = None

            consequence = consequence_by_response.get(
                response_kind or "stay_with_them", consequence_by_response["stay_with_them"]
            )
            next_question = next_question_by_response.get(
                response_kind or "stay_with_them", next_question_by_response["stay_with_them"]
            )

            response_scene = {
                "stay_with_them": {
                    "what_changed": (
                        f"{target_agent.name} explained the detail they "
                        f"had noticed, and the elder heard them out."
                    ),
                    "who_changed": target_agent.name,
                    "why_it_matters": (
                        "The first disagreement did not end with the disciple being s"
                        "ent away unheard."
                    ),
                    "what_happens_next": next_question,
                    "actor_reaction": (
                        f"{target_agent.name} stays after the gathering "
                        f"and explains what the correction overlooked."
                    ),
                    "witness_reaction": (
                        f"{elder_name} listens before responding, "
                        f"while the other disciples watch the exchange."
                    ),
                    "social_pressure": (
                        "The circle has seen that a disagreement can continue without"
                        " ending the conversation."
                    ),
                    "future_hook": (
                        f"The next gathering will show whether {target_agent.name} "
                        f"trusts the elder enough to speak again."
                    ),
                },
                "ask_what_they_saw": {
                    "what_changed": (
                        f"The elder explained his concern, and {target_agent.name} "
                        f"heard the reason behind the correction."
                    ),
                    "who_changed": target_agent.name,
                    "why_it_matters": (
                        "The player chose to hear both sides before deciding how the "
                        "circle should respond."
                    ),
                    "what_happens_next": next_question,
                    "actor_reaction": (
                        f"{target_agent.name} listens closely, still waiting "
                        f"to see whether the elder will hear their answer."
                    ),
                    "witness_reaction": (
                        f"{elder_name} explains his concern in front "
                        f"of the circle rather than ending the exchange."
                    ),
                    "social_pressure": (
                        "The circle now expects both the elder and disciple to respon"
                        "d to each other, not only to the player."
                    ),
                    "future_hook": (
                        f"Will {target_agent.name} feel heard "
                        f"after {elder_name} explains his concern?"
                    ),
                },
                "invite_them_to_speak": {
                    "what_changed": (
                        f"{target_agent.name} answered in front of the "
                        f"circle, and the elder gave them room to finish."
                    ),
                    "who_changed": target_agent.name,
                    "why_it_matters": (
                        "The disciple's account became part of the founding circle's shared record."
                    ),
                    "what_happens_next": next_question,
                    "actor_reaction": (
                        f"{target_agent.name} explains the detail "
                        f"they noticed while the others listen."
                    ),
                    "witness_reaction": f"{elder_name} lets the disciple finish before answering.",
                    "social_pressure": (
                        "The other disciples have seen that the elder may be challeng"
                        "ed in public without silencing the speaker."
                    ),
                    "future_hook": (
                        f"Will the other disciples support {target_agent.name}'s account?"
                    ),
                },
            }
            if current_step >= 6:
                final_response_scene = {
                    "stay_with_them": {
                        "what_changed": (
                            f"{target_agent.name} stayed beside the founding "
                            f"circle as {sect.name} entered the wider realm."
                        ),
                        "who_changed": target_agent.name,
                        "why_it_matters": (
                            "The six founding responses are now part of the sect's record"
                            "ed history."
                        ),
                        "what_happens_next": next_question,
                        "actor_reaction": (
                            f"{target_agent.name} remains with the "
                            f"people whose first disputes shaped the sect."
                        ),
                        "witness_reaction": (
                            f"{elder_name} stands with the circle as its founding chapter closes."
                        ),
                        "social_pressure": (
                            "The founding circle now carries its disagreements and record"
                            "ed bonds into the wider realm."
                        ),
                        "future_hook": next_question,
                    },
                    "ask_what_they_saw": {
                        "what_changed": (
                            f"{target_agent.name} helped the circle reflect "
                            f"before {sect.name} entered the wider realm."
                        ),
                        "who_changed": target_agent.name,
                        "why_it_matters": (
                            "The founding record closes with the circle having heard more"
                            " than one perspective."
                        ),
                        "what_happens_next": next_question,
                        "actor_reaction": (
                            f"{target_agent.name} looks toward the open gate, "
                            f"carrying the circle's different accounts with them."
                        ),
                        "witness_reaction": (
                            f"{elder_name} leaves the final word "
                            f"open as the founding chapter closes."
                        ),
                        "social_pressure": (
                            "The first visitors will meet a circle that has learned to he"
                            "ar disagreement."
                        ),
                        "future_hook": next_question,
                    },
                    "invite_them_to_speak": {
                        "what_changed": (
                            f"{target_agent.name} spoke before the circle "
                            f"as {sect.name} entered the wider realm."
                        ),
                        "who_changed": target_agent.name,
                        "why_it_matters": (
                            "A disciple's voice is part of the founding record the sect c"
                            "arries beyond its gate."
                        ),
                        "what_happens_next": next_question,
                        "actor_reaction": (
                            f"{target_agent.name} steps toward the "
                            f"open gate with the circle listening."
                        ),
                        "witness_reaction": (
                            f"{elder_name} lets the disciple's answer "
                            f"stand in the final founding record."
                        ),
                        "social_pressure": (
                            "The wider realm may now answer a sect whose disciples have b"
                            "een heard in public."
                        ),
                        "future_hook": next_question,
                    },
                }
                scene_facts = final_response_scene.get(
                    response_kind or "stay_with_them",
                    final_response_scene["stay_with_them"],
                )
            elif current_step == 5:
                chapter_five_response_scene = {
                    "stay_with_them": {
                        "what_changed": (
                            f"{target_agent.name} was heard privately before "
                            f"the circle decided how to speak beyond the gate."
                        ),
                        "who_changed": target_agent.name,
                        "why_it_matters": (
                            "The disciple's concern was heard before the sect chose how t"
                            "o represent itself."
                        ),
                        "what_happens_next": next_question,
                        "actor_reaction": (
                            f"{target_agent.name} explains why they hoped to speak for the circle."
                        ),
                        "witness_reaction": (
                            f"{elder_name} waits while the disciple "
                            f"describes what the request means to them."
                        ),
                        "social_pressure": (
                            "The founding members must decide whether one person can spea"
                            "k for a circle that is still learning to trust itself."
                        ),
                        "future_hook": next_question,
                    },
                    "ask_what_they_saw": {
                        "what_changed": (
                            f"{elder_name} explained why he hesitated, and "
                            f"{target_agent.name} heard the concern behind it."
                        ),
                        "who_changed": target_agent.name,
                        "why_it_matters": (
                            "The player heard the elder's concern before deciding how the"
                            " disciple should be heard."
                        ),
                        "what_happens_next": next_question,
                        "actor_reaction": (
                            f"{target_agent.name} listens, then "
                            f"considers whether to answer the elder."
                        ),
                        "witness_reaction": (
                            f"{elder_name} names his concern without closing the question."
                        ),
                        "social_pressure": (
                            "The circle has heard the elder's reason; the disciple's resp"
                            "onse is still unsettled."
                        ),
                        "future_hook": next_question,
                    },
                    "invite_them_to_speak": {
                        "what_changed": (
                            f"{target_agent.name} spoke before the circle "
                            f"about representing the sect beyond the gate."
                        ),
                        "who_changed": target_agent.name,
                        "why_it_matters": (
                            "The disciple's wish to represent the sect entered the shared"
                            " founding record before its identity was settled."
                        ),
                        "what_happens_next": next_question,
                        "actor_reaction": f"{target_agent.name} answers while the circle listens.",
                        "witness_reaction": (
                            f"{elder_name} hears the disciple's "
                            f"answer before giving his own response."
                        ),
                        "social_pressure": (
                            "The founding circle has heard one voice; it has not yet deci"
                            "ded how the group will be represented."
                        ),
                        "future_hook": next_question,
                    },
                }
                scene_facts = chapter_five_response_scene.get(
                    response_kind or "stay_with_them",
                    chapter_five_response_scene["stay_with_them"],
                )
            else:
                scene_facts = response_scene.get(
                    response_kind or "stay_with_them", response_scene["stay_with_them"]
                )

            event = await self._event_repository.create_training_event(
                sect_id=sect_id,
                agent_id=target_agent.id,
                severity=0.25,
                occurred_at=occurred_at_value,
                simulation_date=founding_simulation_date,
                context={
                    "system": "founding_era",
                    "chapter": current_step,
                    "action": action_value,
                    "target_agent_id": str(target_agent.id),
                    "target_agent_name": target_agent.name,
                    "response_kind": response_kind,
                    "consequence": consequence,
                    "next_question": next_question,
                    "what_changed": scene_facts["what_changed"],
                    "who_changed": scene_facts["who_changed"],
                    "why_it_matters": scene_facts["why_it_matters"],
                    "what_happens_next": scene_facts["what_happens_next"],
                    "actor_reaction": scene_facts["actor_reaction"],
                    "witness_reaction": scene_facts["witness_reaction"],
                    "social_pressure": scene_facts["social_pressure"],
                    "future_hook": scene_facts["future_hook"],
                    "resolution_mode": "immediate",
                },
            )
            result["event_id"] = event.id
            resolution_event_id = event.id
            result["consequence"] = consequence
            result["what_changed"] = scene_facts["what_changed"]
            result["who_changed"] = scene_facts["who_changed"]
            result["why_it_matters"] = scene_facts["why_it_matters"]
            result["what_happens_next"] = scene_facts["what_happens_next"]
            result["actor_reaction"] = scene_facts["actor_reaction"]
            result["witness_reaction"] = scene_facts["witness_reaction"]
            result["social_pressure"] = scene_facts["social_pressure"]
            result["future_hook"] = scene_facts["future_hook"]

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
                        interaction_kind=interaction_by_response.get(
                            response_kind or "stay_with_them",
                            RelationshipInteractionKind.SHARED_TRAINING,
                        ),
                        occurred_at=occurred_at_value,
                        simulation_date=founding_simulation_date,
                    )
                    result["relationship_event_id"] = relationship_result.event_id
                    result["relationship_consequence"] = (
                        f"{target_agent.name} and {elder.name} now carry this moment between them."
                    )
                    if isinstance(getattr(event, "context", None), dict):
                        event.context = {
                            **event.context,
                            "relationship_event_id": str(relationship_result.event_id),
                            "relationship_consequence": result["relationship_consequence"],
                        }

                    if next_scene is not None:
                        next_scene_context = {
                            "system": "founding_era",
                            "chapter": next_scene["chapter"],
                            "resolution_mode": "founding_scene",
                            "scene": next_scene["scene"],
                            "tension": next_scene["tension"],
                            "next_question": next_scene["next_question"],
                            "response_options": next_scene["response_options"],
                            "what_changed": scene_facts["what_changed"],
                            "who_changed": scene_facts["who_changed"],
                            "why_it_matters": scene_facts["why_it_matters"],
                            "what_happens_next": scene_facts["what_happens_next"],
                            "actor_reaction": scene_facts["actor_reaction"],
                            "witness_reaction": scene_facts["witness_reaction"],
                            "social_pressure": scene_facts["social_pressure"],
                            "future_hook": scene_facts["future_hook"],
                        }
                        await self._event_repository.create_founding_scene(
                            sect_id=sect_id,
                            participants=[
                                (target_agent.id, EventParticipantRole.TARGET),
                                (elder.id, EventParticipantRole.WITNESS),
                            ],
                            severity=0.3,
                            occurred_at=occurred_at_value + timedelta(microseconds=1),
                            simulation_date=founding_simulation_date,
                            context=next_scene_context,
                        )

            if self._memory_service is not None:
                await self._memory_service.upsert_hooks(
                    build_founding_response_memory_hooks(
                        event_id=event.id,
                        response_kind=response_kind or "stay_with_them",
                        target_agent_id=target_agent.id,
                        elder_agent_id=founding_elder.id if founding_elder is not None else None,
                        target_summary=str(scene_facts["what_changed"]),
                        elder_summary=str(scene_facts["witness_reaction"]),
                        occurred_at=occurred_at_value.astimezone(UTC).replace(tzinfo=None),
                    )
                )

        if idempotency_key and self._idempotency_repository is not None:
            response_payload = self._serialize_result(result)
            action_record = await self._idempotency_repository.create(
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
            result["action_id"] = action_record.id
            action_record.response_payload = self._serialize_result(result)

        return result

    @staticmethod
    def _timing_for_action(
        *, sect: object, occurred_at: datetime, action: str, immediate: bool
    ) -> tuple[str, timedelta]:
        if immediate:
            return "founding_era", timedelta(0)
        created_at = getattr(sect, "created_at", occurred_at)
        if not isinstance(created_at, datetime):
            return "founding_era", timedelta(minutes=1)
        age_days = max(1, (occurred_at.date() - created_at.date()).days + 1)
        if age_days <= 7:
            minutes = (
                30
                if action
                in {"expedition", "split_expedition", "grouped_expedition", "major_expedition"}
                else 15
            )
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
        acting_agent_id: uuid.UUID | None,
        research_focus: ResearchFocus | None = None,
        response_kind: str | None,
    ) -> str:
        request = {
            "sect_id": str(sect_id),
            "action": action,
            "sect_size": int(sect_size),
            "efficiency_bonus": round(float(efficiency_bonus), 6),
            "target_agent_id": str(target_agent_id) if target_agent_id else None,
            "acting_agent_id": str(acting_agent_id) if acting_agent_id else None,
            "response_kind": response_kind,
        }
        if research_focus is not None:
            request["research_focus"] = research_focus.value
        canonical = json.dumps(
            request,
            sort_keys=True,
            separators=(",", ":"),
        )
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    @staticmethod
    def _serialize_result(result: dict[str, object]) -> dict[str, object]:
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
        action_value = self._validate_executable_action(action)
        try:
            cost = calculate_momentum_cost(action=action_value)
        except (KeyError, ValueError) as exc:
            raise DomainError(f"Unsupported sect action: {action}.") from exc
        momentum_before = round(float(getattr(sect, "momentum_current", 0.0)), 4)
        can_execute = momentum_before >= cost
        previewed_at = datetime.now(tz=UTC)
        timing_era, duration = self._timing_for_action(
            sect=sect,
            occurred_at=previewed_at,
            action=action_value,
            immediate=False,
        )
        return {
            "sect_id": sect_id,
            "action": action_value,
            "cost": round(cost, 4),
            "momentum_before": momentum_before,
            "momentum_after": round(momentum_before - cost, 4) if can_execute else None,
            "can_execute": can_execute,
            "blocking_reason": None if can_execute else "Insufficient Momentum.",
            "timing_era": timing_era,
            "estimated_return_at": previewed_at + duration,
            "expected_outcomes": [
                "A canonical sect action will be recorded.",
                "The action may reinforce related evolution signals.",
            ],
            "risks": ["Other sect priorities receive less relative attention today."],
            "impacted_factions": [],
        }

    @staticmethod
    def _validate_executable_action(action: MomentumAction | str) -> str:
        action_value = str(action.value if isinstance(action, MomentumAction) else action)
        try:
            normalized_action = MomentumAction(action_value)
        except ValueError as exc:
            raise DomainError(f"Unsupported sect action: {action_value}.") from exc
        if normalized_action not in EXECUTABLE_MOMENTUM_ACTIONS:
            raise DomainError(f"Unsupported sect action: {action_value}.")
        return action_value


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


def _sect_from_orm(sect: SectORM) -> Sect:
    mastery_states = _deserialize_mastery_states(
        getattr(sect, "evolution_mastery_states", {}) or {}
    )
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
        specialization=getattr(sect, "specialization", SectSpecialization.BALANCED),
        specialization_tier=getattr(sect, "specialization_tier", SectSpecializationTier.FOUNDER),
        specialization_history=[],
        mastery_states=mastery_states,
        identity_summary=identity_summary,
    )


def _apply_sect_to_orm(domain_sect: Sect, orm_sect: SectORM) -> None:
    orm_sect.qi_current = domain_sect.qi_current
    orm_sect.qi_lifetime_total = domain_sect.qi_lifetime_total
    orm_sect.qi_last_updated = domain_sect.qi_last_updated
    orm_sect.momentum_current = domain_sect.momentum_current
    orm_sect.momentum_cap = domain_sect.momentum_cap
    orm_sect.momentum_last_updated = (
        domain_sect.momentum_last_updated or domain_sect.qi_last_updated
    )
    orm_sect.specialization = domain_sect.specialization
    orm_sect.specialization_tier = domain_sect.specialization_tier
    orm_sect.evolution_mastery_states = _serialize_mastery_states(domain_sect.mastery_states)
    orm_sect.evolution_identity_summary = _serialize_identity_summary(domain_sect.identity_summary)


def _serialize_mastery_states(
    mastery_states: dict[SectMasteryKind, SectMasteryState],
) -> dict[str, object]:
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
    raw_states: dict[str, object],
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
        "evidence_records": [record.to_dict() for record in summary.evidence_records],
        "memory_interpretation": (
            summary.memory_interpretation.to_dict()
            if summary.memory_interpretation is not None
            else None
        ),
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
    evidence_records_raw = raw_summary.get("evidence_records", [])
    memory_interpretation_raw = raw_summary.get("memory_interpretation")
    stage_value = raw_summary.get("stage", SectEvolutionStage.LATENT.value)
    try:
        stage = (
            SectEvolutionStage(stage_value)
            if isinstance(stage_value, str)
            else SectEvolutionStage.LATENT
        )
    except (TypeError, ValueError):
        stage = SectEvolutionStage.LATENT
    try:
        identity_kind = (
            SectIdentityKind(identity_kind_raw) if isinstance(identity_kind_raw, str) else None
        )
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
    evidence_records: list[EvidenceRecord] = []
    if isinstance(evidence_records_raw, list):
        for item in evidence_records_raw:
            if isinstance(item, dict):
                try:
                    evidence_records.append(EvidenceRecord.from_dict(item))
                except (KeyError, TypeError, ValueError):
                    continue
    try:
        memory_interpretation = (
            MemoryInterpretation.from_dict(memory_interpretation_raw)
            if isinstance(memory_interpretation_raw, dict)
            else None
        )
    except (KeyError, TypeError, ValueError):
        memory_interpretation = None
    return SectIdentitySummary(
        dominant_masteries=tuple(dominant_masteries),
        composite_identity=composite_identity if isinstance(composite_identity, str) else None,
        stage=stage,
        identity_key=identity_key if isinstance(identity_key, str) else None,
        identity_kind=identity_kind,
        identity_name=identity_name if isinstance(identity_name, str) else None,
        tradition_score=(
            float(tradition_score_raw)
            if isinstance(
                tradition_score_raw := raw_summary.get("tradition_score", 0.0),
                (int, float, str),
            )
            else 0.0
        ),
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
        discovered_traditions=tuple(
            item for item in discovered_traditions_raw if isinstance(item, str)
        )
        if isinstance(discovered_traditions_raw, list)
        else (),
        evidence_records=tuple(evidence_records),
        memory_interpretation=memory_interpretation,
    )


def _parse_mastery_evolution_tier(value: object) -> MasteryEvolutionTier:
    if not isinstance(value, str):
        return MasteryEvolutionTier.INDIVIDUAL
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
