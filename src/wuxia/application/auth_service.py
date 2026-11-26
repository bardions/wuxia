"""Authentication and authorization application service."""

from __future__ import annotations

import random
import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import and_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.application.engagement_telemetry import record_engagement_event
from wuxia.application.founding_cast import (
    CAST_VERSION_V1,
    CAST_VERSION_V2,
    compose_founding_cast_v2,
)
from wuxia.core.api_errors import ApiError
from wuxia.core.config import settings
from wuxia.core.exceptions import DomainError
from wuxia.core.security import (
    decode_access_token,
    hash_password,
    hash_refresh_token,
    hash_request_fingerprint,
    issue_access_token,
    issue_refresh_token,
    verify_password,
)
from wuxia.domain.agents.identity import CharacterIdentity
from wuxia.domain.agents.models import CultivationStage
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.domain.sect.models import (
    SectSpecialization,
    SectSpecializationTier,
    SectTier,
)
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.auth import (
    AuthAuditEventORM,
    AuthRateLimitBucketORM,
    PlayerAccountORM,
    RefreshTokenFamilyORM,
    RefreshTokenORM,
    UserORM,
)
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.sects import SectORM


@dataclass(slots=True)
class AuthTokens:
    access_token: str
    refresh_token: str


@dataclass(slots=True)
class Principal:
    user_id: uuid.UUID
    player_id: uuid.UUID
    session_id: uuid.UUID
    jti: uuid.UUID


@dataclass(slots=True)
class AuthRequestMetadata:
    request_id: str
    ip_hash: str
    user_agent_hash: str


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def persist_security_side_effects(self) -> None:
        """Persist audit/rate-limit/lockout changes for handled auth failures."""
        await self._session.commit()

    async def register(
        self,
        *,
        email: str,
        username: str,
        password: str,
        sect_name: str | None = None,
        metadata: AuthRequestMetadata | None = None,
    ) -> AuthTokens:
        email = email.strip().lower()
        try:
            await self._apply_rate_limit(
                scope="register_ip",
                bucket_key=self._ip_bucket_key(metadata),
                limit=settings.auth_rate_limit_register_per_ip,
            )
        except ApiError:
            await self._log_audit(
                user_id=None,
                event_type="register_rate_limited",
                metadata=metadata,
            )
            raise

        existing_user = await self._session.scalar(select(UserORM).where(UserORM.email == email))
        if existing_user is not None:
            await self._log_audit(
                user_id=existing_user.id,
                event_type="register_failed",
                metadata=metadata,
                event_details={"reason": "email_exists"},
            )
            raise ApiError(
                code="AUTH_EMAIL_EXISTS", message="Email is already registered.", status=409
            )

        existing_player_email = await self._session.scalar(
            select(PlayerORM.id).where(PlayerORM.email == email)
        )
        if existing_player_email is not None:
            await self._log_audit(
                user_id=None,
                event_type="register_failed",
                metadata=metadata,
                event_details={"reason": "email_exists"},
            )
            raise ApiError(
                code="AUTH_EMAIL_EXISTS", message="Email is already registered.", status=409
            )

        existing_username = await self._session.scalar(
            select(PlayerORM.id).where(PlayerORM.username == username)
        )
        if existing_username is not None:
            await self._log_audit(
                user_id=None,
                event_type="register_failed",
                metadata=metadata,
                event_details={"reason": "username_exists"},
            )
            raise ApiError(
                code="AUTH_USERNAME_EXISTS", message="Username is already registered.", status=409
            )

        # Validate sect name if provided
        chosen_sect_name = (sect_name or "").strip()
        if chosen_sect_name:
            existing_sect = await self._session.scalar(
                select(SectORM.id).where(SectORM.name == chosen_sect_name)
            )
            if existing_sect is not None:
                await self._log_audit(
                    user_id=None,
                    event_type="register_failed",
                    metadata=metadata,
                    event_details={"reason": "sect_name_exists"},
                )
                raise ApiError(
                    code="SECT_NAME_EXISTS",
                    message=(
                        f"A sect named '{chosen_sect_name}' already "
                        f"exists. Please choose a different name."
                    ),
                    status=409,
                )
            final_sect_name = chosen_sect_name
        else:
            default_name = f"{username}'s Sect"
            existing_sect = await self._session.scalar(
                select(SectORM.id).where(SectORM.name == default_name)
            )
            if existing_sect is not None:
                final_sect_name = f"{username}'s Sect {str(uuid.uuid4())[:4]}"
            else:
                final_sect_name = default_name

        now = datetime.now(tz=UTC)
        player = PlayerORM(
            username=username,
            email=email,
            created_at=now,
            last_active_at=now,
        )
        self._session.add(player)
        await self._session.flush()

        user = UserORM(
            email=email,
            password_hash=hash_password(password),
            is_active=True,
            password_changed_at=now,
            created_at=now,
            updated_at=now,
        )
        self._session.add(user)
        await self._session.flush()

        self._session.add(PlayerAccountORM(player_id=player.id, user_id=user.id, created_at=now))

        sect = SectORM(
            player_id=player.id,
            name=final_sect_name,
            tier=SectTier.MORTAL,
            qi_current=0.0,
            qi_lifetime_total=0.0,
            qi_last_updated=now,
            created_at=now,
            momentum_current=100.0,
            momentum_cap=100.0,
            momentum_last_updated=now,
            specialization=SectSpecialization.BALANCED,
            specialization_tier=SectSpecializationTier.FOUNDER,
            evolution_mastery_states={},
            evolution_identity_summary={},
        )
        self._session.add(sect)
        await self._session.flush()
        await self._provision_founder_roster(sect_id=sect.id, created_at=now)
        await self._record_foundation_scene(
            sect_id=sect.id,
            occurred_at=now,
            simulation_date=now.date(),
        )
        record_engagement_event(
            session=self._session,
            player_id=player.id,
            sect_id=sect.id,
            event_type="registration_completed",
            metadata={"registration_method": "password"},
        )

        tokens = await self._issue_session_tokens(
            user_id=user.id,
            player_id=player.id,
            metadata=metadata,
        )
        await self._log_audit(user_id=user.id, event_type="register_success", metadata=metadata)
        return tokens

    async def _provision_founder_roster(
        self,
        *,
        sect_id: uuid.UUID,
        created_at: datetime,
        generation_version: int | None = None,
    ) -> None:
        """Create a stable, sect-seeded cast; sects that already have a cast keep its version."""
        existing_orders: set[int] = set()
        existing_rows = (
            await self._session.scalars(select(AgentORM.traits).where(AgentORM.sect_id == sect_id))
        ).all()
        for traits in existing_rows:
            if isinstance(traits, list) and traits and isinstance(traits[0], dict):
                order = traits[0].get("founding_order")
                if isinstance(order, int):
                    existing_orders.add(order)
        if generation_version is None and existing_rows:
            generation_version = await self._existing_cast_version(sect_id)
        roster = self._compose_founder_roster(sect_id, generation_version=generation_version)
        agents = [
            AgentORM(
                sect_id=sect_id,
                name=name,
                cultivation_stage=stage,
                qi_affinity=1.0,
                loyalty=0.8 if role_metadata["role"] != "sect_master" else 1.0,
                traits=[role_metadata],
                goals=[],
                identity=CharacterIdentity.from_legacy_name(
                    name,
                    title=role_metadata.get("title"),  # type: ignore[arg-type]
                    name_parts=role_metadata.get("name_parts"),  # type: ignore[arg-type]
                ).to_dict(),
                created_at=created_at,
            )
            for name, stage, role_metadata in roster
            if role_metadata["founding_order"] not in existing_orders
        ]
        if agents:
            self._session.add_all(agents)
            await self._session.flush()

    async def _existing_cast_version(self, sect_id: uuid.UUID) -> int | None:
        rows = (
            await self._session.scalars(
                select(AgentORM.traits).where(AgentORM.sect_id == sect_id).limit(1)
            )
        ).all()
        for traits in rows:
            if isinstance(traits, list) and traits and isinstance(traits[0], dict):
                return int(traits[0].get("cast_generation_version", CAST_VERSION_V1))
        return None

    @staticmethod
    def _compose_founder_roster(
        sect_id: uuid.UUID,
        generation_version: int | None = None,
    ) -> tuple[tuple[str, CultivationStage, dict[str, object]], ...]:
        """Dispatch by generation version; None means the version configured for new sects."""
        version = (
            settings.founding_cast_version if generation_version is None else generation_version
        )
        if version == CAST_VERSION_V1:
            return AuthService._compose_founder_roster_v1(sect_id)
        if version == CAST_VERSION_V2:
            return compose_founding_cast_v2(sect_id)
        raise DomainError(f"Unsupported founding cast generation version: {version}")

    @staticmethod
    def _compose_founder_roster_v1(
        sect_id: uuid.UUID,
    ) -> tuple[tuple[str, CultivationStage, dict[str, object]], ...]:
        """V1: Python-random based; frozen so sects created under it stay valid."""
        names = (
            "Shen Tao",
            "Lan Mei",
            "Qiu Ren",
            "Bao Lin",
            "Jia Wen",
            "Yun Zhao",
            "Wei Fang",
            "Hai Rong",
            "Mu Chen",
            "Lei Jun",
            "Lin Yue",
            "Guo An",
            "Su Nian",
            "Duan Yi",
            "He Qiao",
            "Zhou Min",
            "Feng Rui",
            "Tang Xue",
            "Xu Bo",
            "Yan Ke",
            "Luo Xin",
            "Bai He",
            "Chen Yu",
            "Song Li",
            "Ren Xia",
            "Mo Zhen",
            "Jiang Ning",
            "Pei An",
            "Lu Wen",
            "Xie Lan",
            "Gao Shun",
            "Cai Ning",
            "Huo Yan",
            "Zhuo Qing",
            "Fan Yi",
        )
        master_profiles: tuple[dict[str, object], ...] = (
            {
                "temperament": "measured",
                "leadership": "deliberate",
                "dilemma": (
                    "Must protect a fragile new community without deciding every matter for them."
                ),
                "fear": "That the first hard disagreement will scatter the circle.",
                "ambition": "Build a home where capable people can disagree and still remain.",
                "behavior_cue": "Waits for everyone to finish before answering.",
                "relationship_stake": (
                    "Feels responsible for keeping the circle together without silencing it."
                ),
                "opening_line": (
                    "A roof can shelter us. Only what we do for one another can make this a home."
                ),
            },
            {
                "temperament": "restless",
                "leadership": "protective",
                "dilemma": (
                    "Wants the sect to act boldly but fears the cost of moving be"
                    "fore everyone is heard."
                ),
                "fear": (
                    "A preventable mistake becoming the first story outsiders tell about the sect."
                ),
                "ambition": (
                    "Let the circle earn respect through the way it faces difficult moments."
                ),
                "behavior_cue": "Paces the gate whenever a decision is left unresolved.",
                "relationship_stake": (
                    "Needs the elder's judgment and the disciples' trust to pull "
                    "in the same direction."
                ),
                "opening_line": (
                    "We need not agree at once. We do need to hear what the disag"
                    "reement is protecting."
                ),
            },
        )
        elder_profiles: tuple[dict[str, object], ...] = (
            {
                "temperament": "cautious mentor",
                "cultivation_rank": "high",
                "latent_discipline": "defense",
                "dilemma": (
                    "A past failure taught this elder to question confident claim"
                    "s before the group acts."
                ),
                "fear": "That an overlooked risk will harm someone who trusted the circle.",
                "ambition": (
                    "Teach the disciples to challenge an idea without humiliating its speaker."
                ),
                "behavior_cue": "Counts each person present before giving advice.",
                "relationship_stake": (
                    "Wants the disciples' trust, but does not know when caution s"
                    "ounds like dismissal."
                ),
                "opening_line": "Tell me what you noticed. Then tell me what you think it means.",
            },
            {
                "temperament": "exacting archivist",
                "cultivation_rank": "high",
                "latent_discipline": "scholar",
                "dilemma": (
                    "Keeps correcting the record so carefully that others sometim"
                    "es mistake precision for distrust."
                ),
                "fear": "That a careless account will turn a small mistake into lasting harm.",
                "ambition": "Preserve a history honest enough for the next generation to question.",
                "behavior_cue": (
                    "Rewrites a sentence whenever one word claims more than the evidence."
                ),
                "relationship_stake": (
                    "Respects honest disagreement, though rarely shows it at first."
                ),
                "opening_line": (
                    "A clear account can survive correction. Let us make this one clear together."
                ),
            },
            {
                "temperament": "warm mediator",
                "cultivation_rank": "high",
                "latent_discipline": "medicine",
                "dilemma": "Can read hurt in a room but hesitates to name the conflict directly.",
                "fear": "That a disagreement will become a wound no apology can reach.",
                "ambition": "Help the circle repair trust before pride makes repair difficult.",
                "behavior_cue": "Offers tea to the quietest person before opening a discussion.",
                "relationship_stake": (
                    "Often bridges people, but worries both sides will see that a"
                    "s taking neither seriously."
                ),
                "opening_line": (
                    "Let us hear the whole account before we decide what it asks of us."
                ),
            },
        )
        disciple_profiles: tuple[dict[str, object], ...] = (
            {
                "latent_affinity": {"category": "weapon", "value": "spear"},
                "temperament": "observant challenger",
                "dilemma": (
                    "Noticed a detail others missed and must decide whether speak"
                    "ing up is worth appearing disrespectful."
                ),
                "fear": "Being dismissed before finishing the explanation.",
                "ambition": "Be trusted for judgment as well as effort.",
                "behavior_cue": "Recreates a movement in the dirt when words fail.",
                "relationship_stake": (
                    "Wants the elder's respect without giving up the right to question them."
                ),
                "opening_line": (
                    "I may have the detail wrong, but I do not think we should leave it out."
                ),
                "opening_scene": (
                    "At the first gathering, {elder} challenges {lead}'s account "
                    "of what happened in the courtyard. {lead} insists an important "
                    "detail was missed; {witness} watches as the circle falls quiet."
                ),
                "opening_tension": (
                    "{lead} wants the detail heard. {elder} wants to keep the "
                    "circle disciplined without dismissing a useful observation."
                ),
                "opening_question": "Will {lead} explain the missed detail when the circle "
                "responds?",
            },
            {
                "latent_affinity": {"category": "discipline", "value": "scholar"},
                "temperament": "protective skeptic",
                "dilemma": (
                    "Questioned a decision after seeing a younger disciple put at"
                    " risk, but fears being blamed for slowing the group."
                ),
                "fear": "That caution will be called cowardice after someone is hurt.",
                "ambition": "Earn a place as the person others trust to notice danger early.",
                "behavior_cue": "Checks every knot and latch twice before leaving camp.",
                "relationship_stake": (
                    "Protects the others first and explains the reason only when challenged."
                ),
                "opening_line": (
                    "I am not trying to stop us. I am asking who carries the cost"
                    " if this goes wrong."
                ),
                "opening_scene": (
                    "At the first gathering, {lead} questions the elder's plan af"
                    "ter spotting a risk to one of the younger disciples. {elder}"
                    " asks whether the danger is real; {witness} waits for the an"
                    "swer."
                ),
                "opening_tension": (
                    "{lead} wants the risk taken seriously. {elder} wants to know"
                    " whether caution should change the plan."
                ),
                "opening_question": "Will the circle treat {lead}'s warning as care or hesitation?",
            },
            {
                "latent_affinity": {"category": "element", "value": "water"},
                "temperament": "quiet truth-teller",
                "dilemma": (
                    "Knows the public account left someone out and must choose wh"
                    "ether to correct it in front of the whole circle."
                ),
                "fear": "That telling the truth will cost a friendship they need.",
                "ambition": "Make sure the people who did the work are named in the record.",
                "behavior_cue": "Keeps a small list of names in the sleeve of their robe.",
                "relationship_stake": (
                    "Wants fairness between peers but dislikes being made the judge between them."
                ),
                "opening_line": (
                    "Before we praise the work, can we remember who actually carried it?"
                ),
                "opening_scene": (
                    "At the first gathering, {lead} interrupts the elder's accoun"
                    "t to say another disciple's work has gone unmentioned. {elde"
                    "r} asks them to explain; {witness} looks toward the absent n"
                    "ame in the record."
                ),
                "opening_tension": (
                    "{lead} wants the missing person acknowledged. {elder} wants "
                    "to know whether the omission was careless or deliberate."
                ),
                "opening_question": (
                    "Will the circle correct the record while the person left out"
                    " is still listening?"
                ),
            },
            {
                "latent_affinity": {"category": "discipline", "value": "craft"},
                "temperament": "restless improviser",
                "dilemma": (
                    "Changed a shared plan without asking because the original me"
                    "thod seemed to be failing."
                ),
                "fear": "That the group will value obedience more than a useful result.",
                "ambition": (
                    "Prove there is room in the sect for people who solve problems differently."
                ),
                "behavior_cue": "Takes apart broken tools to see which piece still has a use.",
                "relationship_stake": (
                    "Wants freedom to improvise and a team that will still trust them afterwards."
                ),
                "opening_line": (
                    "I changed the plan because it was failing. I should have told you first."
                ),
                "opening_scene": (
                    "At the first gathering, {elder} confronts {lead} for changin"
                    "g a shared plan without permission. {lead} says the original"
                    " method was failing; {witness} knows the work still got done"
                    "."
                ),
                "opening_tension": (
                    "{lead} wants the result considered. {elder} wants the breach"
                    " of trust acknowledged."
                ),
                "opening_question": (
                    "Can the circle recognize the useful result without excusing the broken trust?"
                ),
            },
            {
                "latent_affinity": {"category": "element", "value": "fire"},
                "temperament": "earnest rival",
                "dilemma": (
                    "Publicly challenged a peer for taking credit, then realized "
                    "the peer may not know they caused harm."
                ),
                "fear": "That an honest rivalry will turn into a lasting feud.",
                "ambition": "Become strong without having to make a friend smaller.",
                "behavior_cue": "Practices a difficult move only when someone else is watching.",
                "relationship_stake": "Competes fiercely with a peer and quietly wants their "
                "approval.",
                "opening_line": (
                    "I wanted them to admit I could do it too. I did not mean to "
                    "make them look small."
                ),
                "opening_scene": (
                    "At the first gathering, {elder} asks {lead} to explain why t"
                    "hey mocked a peer's failed attempt in the courtyard. {lead} "
                    "says they wanted a fair chance; {witness} saw the peer leave"
                    " hurt."
                ),
                "opening_tension": (
                    "{lead} wants recognition. The peer wants an apology that doe"
                    "s not erase the rivalry."
                ),
                "opening_question": "Will the peer accept an apology if the competition continues?",
            },
        )

        rng = random.Random(sect_id.int)
        cast_names = rng.sample(names, 5)
        master_profile = dict(rng.choice(master_profiles))
        elder_profile = dict(rng.choice(elder_profiles))
        disciple_profile_indices = rng.sample(range(len(disciple_profiles)), 3)
        selected_disciple_profiles = [
            dict(disciple_profiles[index]) for index in disciple_profile_indices
        ]
        profile_templates = (master_profile, elder_profile, *selected_disciple_profiles)
        stages = (
            CultivationStage.FOUNDATION,
            CultivationStage.FOUNDATION,
            CultivationStage.QI_CONDENSATION,
            CultivationStage.QI_CONDENSATION,
            CultivationStage.QI_CONDENSATION,
        )
        roles = ("sect_master", "founding_elder", "disciple", "disciple", "disciple")
        role_labels = ("Sect Master", "Founding Elder", "Disciple", "Disciple", "Disciple")
        roster_items = []
        for founding_order, (name, stage, role, role_label, profile) in enumerate(
            zip(cast_names, stages, roles, role_labels, profile_templates, strict=True)
        ):
            traits: dict[str, object] = {
                "role": role,
                "founding_order": founding_order,
                "title": role_label,
                "cast_generation_version": 1,
                "cast_seed": str(sect_id),
                **profile,
            }
            roster_items.append((name, stage, traits))

        return tuple(roster_items)

    async def _record_foundation_scene(
        self,
        *,
        sect_id: uuid.UUID,
        occurred_at: datetime,
        simulation_date: date,
    ) -> None:
        agents = list(
            (
                await self._session.scalars(
                    select(AgentORM)
                    .where(AgentORM.sect_id == sect_id)
                    .order_by(AgentORM.created_at.asc(), AgentORM.id.asc())
                )
            ).all()
        )
        if len(agents) < 5:
            return
        agents.sort(
            key=lambda agent: (
                int((agent.traits or [{}])[0].get("founding_order", 99)),
                str(agent.id),
            )
        )
        participant_names = [agent.name for agent in agents]
        elder_name, first_disciple_name = participant_names[1:3]
        second_disciple_name = participant_names[3]
        lead_profile = (agents[2].traits or [{}])[0]

        def format_scene(key: str, fallback: str) -> str:
            return str(lead_profile.get(key, fallback)).format(
                elder=elder_name,
                lead=first_disciple_name,
                witness=second_disciple_name,
            )

        context: dict[str, object] = {
            "system": "founding_era",
            "scene": format_scene(
                "opening_scene",
                (
                    "At the first gathering, {elder} challenges {lead}'s account."
                    " {lead} insists an important detail was missed; {witness} "
                    "watches as the circle falls quiet."
                ),
            ),
            "tension": format_scene(
                "opening_tension",
                (
                    "{lead} wants the detail heard. {elder} wants to keep the circle "
                    "disciplined without dismissing a useful observation."
                ),
            ),
            "who_noticed": elder_name,
            "next_question": format_scene(
                "opening_question",
                "Will {lead} explain the missed detail when the circle responds?",
            ),
            "response_options": [
                {
                    "kind": "stay_with_them",
                    "label": f"Stand beside {first_disciple_name}",
                    "description": (
                        "Stay with them after the exchange and hear the detail they were "
                        "trying to explain."
                    ),
                },
                {
                    "kind": "ask_what_they_saw",
                    "label": f"Hear {elder_name}'s concern",
                    "description": "Ask what the elder was trying to protect before taking a side.",
                },
                {
                    "kind": "invite_them_to_speak",
                    "label": f"Invite {first_disciple_name} to answer",
                    "description": "Give them room to explain their observation to the whole "
                    "circle.",
                },
            ],
            "resolution_mode": "founding_scene",
        }
        situation_key = lead_profile.get("opening_situation_key")
        if situation_key is None and lead_profile.get("opening_kernel") == "overlooked_detail":
            situation_key = "founding.courtyard_record.v1"
        if situation_key == "founding.courtyard_record.v1" and settings.story_issues_enabled:
            context["scene"] = (
                f"At the first gathering, {elder_name} reads the courtyard account. "
                f"{first_disciple_name} says an important detail is missing. "
                f"{elder_name} wants the correction reviewed before the account is amended; "
                f"{second_disciple_name} waits to hear what the circle records."
            )
            context["tension"] = (
                f"{first_disciple_name} wants the correction included. {elder_name} "
                "wants the shared account to distinguish a claim from a verified detail."
            )
            context["next_question"] = (
                "Should the shared courtyard account include the disciple's correction?"
            )
            context["founding_situation"] = {
                "schema_version": 1,
                "situation_key": situation_key,
                "record_key": "courtyard_drill_record",
                "claimant_agent_id": str(agents[2].id),
                "elder_agent_id": str(agents[1].id),
                "claim_kind": "important_detail_omitted",
                "elder_position": "review_before_amendment",
                "unresolved_question": "Should the shared courtyard account include the disciple's "
                "correction?",
                "follow_up_policy": "claimant_requests_review_once",
                "follow_up_policy_version": 1,
            }
            context["founding_situation_legacy_response_options"] = context["response_options"]
            situation_response_options = [
                {
                    "kind": "record_both_accounts",
                    "label": "Record both accounts as disputed",
                    "description": (
                        "Keep the current entry and the disciple's correction side by side "
                        "without deciding which is true."
                    ),
                },
                {
                    "kind": "defer_for_review",
                    "label": "Leave the entry pending review",
                    "description": (
                        "Do not amend the entry yet; leave the correction open for review "
                        "without treating it as false."
                    ),
                },
            ]
            context["founding_situation_response_options"] = situation_response_options
            context["response_options"] = situation_response_options
        event = EventORM(
            sect_id=sect_id,
            event_type=EventType.RITUAL,
            severity=0.2,
            context=context,
            occurred_at=occurred_at,
            simulation_date=simulation_date,
        )
        self._session.add(event)
        await self._session.flush()
        roles = [
            EventParticipantRole.WITNESS,
            EventParticipantRole.INITIATOR,
            EventParticipantRole.TARGET,
            EventParticipantRole.WITNESS,
            EventParticipantRole.WITNESS,
        ]
        for agent, role in zip(agents, roles, strict=False):
            self._session.add(EventParticipantORM(event_id=event.id, agent_id=agent.id, role=role))
        await self._session.flush()

    async def login(
        self,
        *,
        email: str,
        password: str,
        metadata: AuthRequestMetadata | None = None,
    ) -> AuthTokens:
        normalized_email = email.strip().lower()
        account_key = self._email_bucket_key(normalized_email)

        try:
            await self._apply_rate_limit(
                scope="login_ip",
                bucket_key=self._ip_bucket_key(metadata),
                limit=settings.auth_rate_limit_login_per_ip,
            )
            await self._apply_rate_limit(
                scope="login_account",
                bucket_key=account_key,
                limit=settings.auth_rate_limit_login_per_account,
            )
        except ApiError:
            await self._log_audit(
                user_id=None,
                event_type="login_rate_limited",
                metadata=metadata,
                event_details={"email_key": account_key},
            )
            raise

        user = await self._session.scalar(select(UserORM).where(UserORM.email == normalized_email))

        now = datetime.now(tz=UTC)
        if user is not None and user.lockout_until is not None and user.lockout_until > now:
            retry_after_seconds = int((user.lockout_until - now).total_seconds())
            await self._log_audit(
                user_id=user.id,
                event_type="login_locked",
                metadata=metadata,
                event_details={"retry_after_seconds": max(1, retry_after_seconds)},
            )
            raise ApiError(
                code="AUTH_ACCOUNT_LOCKED",
                message="Too many failed attempts. Try again later.",
                status=429,
                details={"retry_after_seconds": max(1, retry_after_seconds)},
            )

        if user is None or not verify_password(password, user.password_hash):
            lockout_seconds = 0
            if user is not None:
                lockout_seconds = self._record_failed_login_attempt(user=user, now=now)
            await self._log_audit(
                user_id=user.id if user else None,
                event_type="login_failed",
                metadata=metadata,
                event_details={"lockout_seconds": lockout_seconds},
            )
            raise ApiError(
                code="AUTH_INVALID_CREDENTIALS", message="Invalid credentials.", status=401
            )
        if not user.is_active:
            await self._log_audit(
                user_id=user.id, event_type="login_inactive_user", metadata=metadata
            )
            raise ApiError(code="AUTH_INACTIVE_USER", message="User is inactive.", status=403)

        self._reset_failed_login_state(user)

        player_account = await self._session.scalar(
            select(PlayerAccountORM).where(PlayerAccountORM.user_id == user.id)
        )
        if player_account is None:
            raise ApiError(
                code="AUTH_PLAYER_LINK_MISSING", message="Player account is not linked.", status=500
            )

        tokens = await self._issue_session_tokens(
            user_id=user.id,
            player_id=player_account.player_id,
            metadata=metadata,
        )
        await self._log_audit(user_id=user.id, event_type="login_success", metadata=metadata)
        return tokens

    async def refresh(
        self,
        *,
        refresh_token: str,
        metadata: AuthRequestMetadata | None = None,
    ) -> AuthTokens:
        try:
            await self._apply_rate_limit(
                scope="refresh_ip",
                bucket_key=self._ip_bucket_key(metadata),
                limit=settings.auth_rate_limit_refresh_per_ip,
            )
        except ApiError:
            await self._log_audit(
                user_id=None, event_type="refresh_rate_limited", metadata=metadata
            )
            raise

        token_hash = hash_refresh_token(refresh_token)
        try:
            await self._apply_rate_limit(
                scope="refresh_token",
                bucket_key=f"refresh:{token_hash[:32]}",
                limit=settings.auth_rate_limit_refresh_per_token,
            )
        except ApiError:
            await self._log_audit(
                user_id=None,
                event_type="refresh_rate_limited",
                metadata=metadata,
                event_details={"token_key": token_hash[:16]},
            )
            raise

        token_row = await self._session.scalar(
            select(RefreshTokenORM)
            .where(RefreshTokenORM.token_hash == token_hash)
            .with_for_update()
        )
        if token_row is None:
            await self._log_audit(user_id=None, event_type="refresh_failed", metadata=metadata)
            raise ApiError(
                code="AUTH_REFRESH_INVALID", message="Refresh token is invalid.", status=401
            )
        family = await self._session.get(RefreshTokenFamilyORM, token_row.family_id)
        if family is None or family.revoked_at is not None:
            await self._log_audit(
                user_id=token_row.user_id,
                event_type="refresh_failed",
                metadata=metadata,
                event_details={"reason": "family_revoked"},
            )
            raise ApiError(
                code="AUTH_REFRESH_REVOKED",
                message="Refresh token is revoked or expired.",
                status=401,
            )
        now = datetime.now(tz=UTC)
        if token_row.revoked_at is not None or token_row.expires_at <= now:
            await self._log_audit(
                user_id=token_row.user_id,
                event_type="refresh_failed",
                metadata=metadata,
                event_details={"reason": "revoked_or_expired"},
            )
            raise ApiError(
                code="AUTH_REFRESH_REVOKED",
                message="Refresh token is revoked or expired.",
                status=401,
            )
        if token_row.consumed_at is not None:
            if family is not None and family.revoked_at is None:
                family.revoked_at = now
                family.revoke_reason = "refresh_reuse_detected"
            token_row.reuse_detected = True
            await self._log_audit(
                user_id=token_row.user_id,
                event_type="refresh_reuse_detected",
                metadata=metadata,
            )
            raise ApiError(
                code="AUTH_REFRESH_REUSED", message="Refresh token reuse detected.", status=401
            )

        token_row.consumed_at = now

        player_account = await self._session.scalar(
            select(PlayerAccountORM).where(PlayerAccountORM.user_id == token_row.user_id)
        )
        if player_account is None:
            raise ApiError(
                code="AUTH_PLAYER_LINK_MISSING", message="Player account is not linked.", status=500
            )

        tokens = await self._issue_session_tokens(
            user_id=token_row.user_id,
            player_id=player_account.player_id,
            family_id=token_row.family_id,
            rotated_from=token_row.id,
            metadata=metadata,
        )
        await self._log_audit(
            user_id=token_row.user_id, event_type="refresh_success", metadata=metadata
        )
        return tokens

    async def logout(
        self, *, refresh_token: str, metadata: AuthRequestMetadata | None = None
    ) -> None:
        try:
            await self._apply_rate_limit(
                scope="logout_ip",
                bucket_key=self._ip_bucket_key(metadata),
                limit=settings.auth_rate_limit_logout_per_ip,
            )
        except ApiError:
            await self._log_audit(user_id=None, event_type="logout_rate_limited", metadata=metadata)
            raise

        token_hash = hash_refresh_token(refresh_token)
        token_row = await self._session.scalar(
            select(RefreshTokenORM).where(RefreshTokenORM.token_hash == token_hash)
        )
        if token_row is None:
            await self._log_audit(user_id=None, event_type="logout_success", metadata=metadata)
            return
        now = datetime.now(tz=UTC)
        token_row.revoked_at = now
        family = await self._session.get(RefreshTokenFamilyORM, token_row.family_id)
        if family is not None and family.revoked_at is None:
            family.revoked_at = now
            family.revoke_reason = "logout"
        await self._log_audit(
            user_id=token_row.user_id, event_type="logout_success", metadata=metadata
        )

    async def authenticate_access_token(self, *, bearer_token: str) -> Principal:
        try:
            payload = decode_access_token(bearer_token)
        except Exception as exc:  # noqa: BLE001
            raise ApiError(
                code="AUTH_INVALID_TOKEN", message="Access token is invalid.", status=401
            ) from exc

        user_id = uuid.UUID(str(payload["sub"]))
        player_id = uuid.UUID(str(payload["pid"]))
        session_id = uuid.UUID(str(payload["sid"]))
        jti = uuid.UUID(str(payload["jti"]))

        user = await self._session.get(UserORM, user_id)
        if user is None or not user.is_active:
            raise ApiError(
                code="AUTH_INVALID_TOKEN", message="Access token is invalid.", status=401
            )

        family = await self._session.get(RefreshTokenFamilyORM, session_id)
        if family is None or family.user_id != user_id or family.revoked_at is not None:
            raise ApiError(
                code="AUTH_INVALID_TOKEN", message="Access token is invalid.", status=401
            )

        account = await self._session.scalar(
            select(PlayerAccountORM.player_id).where(PlayerAccountORM.user_id == user_id)
        )
        if account is None or account != player_id:
            raise ApiError(
                code="AUTH_INVALID_TOKEN", message="Access token is invalid.", status=401
            )

        return Principal(
            user_id=user_id,
            player_id=player_id,
            session_id=session_id,
            jti=jti,
        )

    async def ensure_sect_owner(self, *, player_id: uuid.UUID, sect_id: uuid.UUID) -> None:
        sect = await self._session.scalar(
            select(SectORM.id).where(and_(SectORM.id == sect_id, SectORM.player_id == player_id))
        )
        if sect is None:
            raise ApiError(
                code="AUTH_OWNERSHIP_VIOLATION",
                message="You do not own this sect.",
                status=403,
                details={"sect_id": str(sect_id)},
            )

    async def ensure_agent_owner(self, *, player_id: uuid.UUID, agent_id: uuid.UUID) -> None:
        owned_agent = await self._session.scalar(
            select(AgentORM.id)
            .join(SectORM, SectORM.id == AgentORM.sect_id)
            .where(and_(AgentORM.id == agent_id, SectORM.player_id == player_id))
        )
        if owned_agent is None:
            raise ApiError(
                code="AUTH_OWNERSHIP_VIOLATION",
                message="You do not own this agent.",
                status=403,
                details={"agent_id": str(agent_id)},
            )

    async def _issue_session_tokens(
        self,
        *,
        user_id: uuid.UUID,
        player_id: uuid.UUID,
        family_id: uuid.UUID | None = None,
        rotated_from: uuid.UUID | None = None,
        metadata: AuthRequestMetadata | None = None,
    ) -> AuthTokens:
        now = datetime.now(tz=UTC)
        family = None
        if family_id is not None:
            family = await self._session.get(RefreshTokenFamilyORM, family_id)
        if family is None:
            family = RefreshTokenFamilyORM(
                user_id=user_id,
                created_at=now,
                user_agent_hash=metadata.user_agent_hash if metadata else None,
                ip_hash=metadata.ip_hash if metadata else None,
            )
            self._session.add(family)
            await self._session.flush()
        elif metadata is not None:
            if family.user_agent_hash is None:
                family.user_agent_hash = metadata.user_agent_hash
            if family.ip_hash is None:
                family.ip_hash = metadata.ip_hash

        access_token, jti = issue_access_token(
            user_id=user_id,
            player_id=player_id,
            session_id=family.id,
            ttl_minutes=settings.jwt_access_ttl_minutes,
        )
        refresh_token, refresh_expires_at = issue_refresh_token(
            ttl_days=settings.jwt_refresh_ttl_days
        )
        refresh_row = RefreshTokenORM(
            family_id=family.id,
            user_id=user_id,
            token_hash=hash_refresh_token(refresh_token),
            jti=uuid.UUID(jti),
            issued_at=now,
            expires_at=refresh_expires_at,
            rotated_from=rotated_from,
        )
        self._session.add(refresh_row)
        return AuthTokens(access_token=access_token, refresh_token=refresh_token)

    async def _log_audit(
        self,
        *,
        user_id: uuid.UUID | None,
        event_type: str,
        metadata: AuthRequestMetadata | None = None,
        event_details: dict[str, object] | None = None,
    ) -> None:
        self._session.add(
            AuthAuditEventORM(
                user_id=user_id,
                event_type=event_type,
                occurred_at=datetime.now(tz=UTC),
                request_id=metadata.request_id if metadata else None,
                ip_hash=metadata.ip_hash if metadata else None,
                user_agent_hash=metadata.user_agent_hash if metadata else None,
                metadata_json=event_details or {},
            )
        )

    async def _apply_rate_limit(self, *, scope: str, bucket_key: str, limit: int) -> None:
        now = datetime.now(tz=UTC)
        lock_identity = f"auth-rate-limit:{scope}:{bucket_key}"
        await self._session.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:lock_identity, 0))"),
            {"lock_identity": lock_identity},
        )
        bucket = await self._session.scalar(
            select(AuthRateLimitBucketORM)
            .where(
                AuthRateLimitBucketORM.scope == scope,
                AuthRateLimitBucketORM.bucket_key == bucket_key,
            )
            .with_for_update()
        )

        if bucket is None:
            bucket = AuthRateLimitBucketORM(
                scope=scope,
                bucket_key=bucket_key,
                window_started_at=now,
                request_count=0,
                blocked_until=None,
                last_request_at=now,
                created_at=now,
                updated_at=now,
            )
            self._session.add(bucket)
            await self._session.flush()

        if bucket.blocked_until is not None and bucket.blocked_until > now:
            retry_after_seconds = int((bucket.blocked_until - now).total_seconds())
            raise ApiError(
                code="AUTH_RATE_LIMITED",
                message="Too many authentication requests. Slow down and retry later.",
                status=429,
                details={"retry_after_seconds": max(1, retry_after_seconds), "scope": scope},
            )

        window_seconds = settings.auth_rate_limit_window_seconds
        if (now - bucket.window_started_at).total_seconds() >= window_seconds:
            bucket.window_started_at = now
            bucket.request_count = 0
            bucket.blocked_until = None

        bucket.request_count += 1
        bucket.last_request_at = now
        bucket.updated_at = now

        if bucket.request_count > limit:
            overflow_attempts = bucket.request_count - limit
            block_seconds = self._compute_exponential_backoff_seconds(
                overflow_attempts=overflow_attempts,
                base_seconds=settings.auth_rate_limit_block_base_seconds,
                max_seconds=settings.auth_rate_limit_block_max_seconds,
            )
            bucket.blocked_until = now + timedelta(seconds=block_seconds)
            raise ApiError(
                code="AUTH_RATE_LIMITED",
                message="Too many authentication requests. Slow down and retry later.",
                status=429,
                details={"retry_after_seconds": block_seconds, "scope": scope},
            )

    @staticmethod
    def _compute_exponential_backoff_seconds(
        *, overflow_attempts: int, base_seconds: int, max_seconds: int
    ) -> int:
        steps = max(1, overflow_attempts)
        return min(max_seconds, base_seconds * (1 << (steps - 1)))

    @staticmethod
    def _reset_failed_login_state(user: UserORM) -> None:
        user.failed_login_attempts = 0
        user.last_failed_login_at = None
        user.lockout_until = None

    @staticmethod
    def _compute_lockout_seconds(*, failed_attempts: int) -> int:
        overflow = failed_attempts - settings.auth_login_lockout_threshold
        if overflow < 0:
            return 0
        return AuthService._compute_exponential_backoff_seconds(
            overflow_attempts=overflow + 1,
            base_seconds=settings.auth_login_lockout_base_seconds,
            max_seconds=settings.auth_login_lockout_max_seconds,
        )

    def _record_failed_login_attempt(self, *, user: UserORM, now: datetime) -> int:
        prior_failure = user.last_failed_login_at
        if (
            prior_failure is None
            or (now - prior_failure).total_seconds() > settings.auth_login_failure_window_seconds
        ):
            user.failed_login_attempts = 0

        user.failed_login_attempts += 1
        user.last_failed_login_at = now

        lockout_seconds = self._compute_lockout_seconds(failed_attempts=user.failed_login_attempts)
        if lockout_seconds > 0:
            user.lockout_until = now + timedelta(seconds=lockout_seconds)
        return lockout_seconds

    @staticmethod
    def _ip_bucket_key(metadata: AuthRequestMetadata | None) -> str:
        return metadata.ip_hash if metadata else "ip:unknown"

    @staticmethod
    def _email_bucket_key(email: str) -> str:
        return f"email:{hash_request_fingerprint(email, purpose='auth_email')}"
