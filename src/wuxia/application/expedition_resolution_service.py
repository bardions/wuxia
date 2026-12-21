"""Resolve owner-selected expeditions from canonical, persisted profiles only."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import String, cast, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.application.agent_development_service import record_expedition_discovery_growth
from wuxia.application.historical_site_service import HistoricalSiteService
from wuxia.application.memory_service import MemoryMaterializationService
from wuxia.application.relationship_service import RelationshipService
from wuxia.application.story_issue_projection import StoryIssueProjectionService
from wuxia.domain.agents.character_development import ATTRIBUTE_DISCOVERY
from wuxia.domain.agents.memory_hooks import (
    MemoryCategory,
    MemoryHook,
    build_relationship_memory_hooks,
)
from wuxia.domain.agents.models import MemoryType, RelationshipType
from wuxia.domain.agents.relationship_interactions import (
    RelationshipInteractionKind,
)
from wuxia.domain.cultivation import calculate_combat_power
from wuxia.domain.event_sourcing.events import (
    CanonicalDiscoveryEvent,
    EventMetadata,
    ExpeditionResolvedEvent,
    WorldEvent,
)
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.domain.expeditions.ruins import (
    CombatantProfile,
    ExpeditionResolution,
    ExpeditionSectProfile,
    ExpeditionStrategy,
    KnowledgeArtifact,
    MasteryProfile,
    MentorshipProfile,
    RuinDangerTier,
    RuinSpec,
    RuinStage,
    resolve_expedition,
)
from wuxia.domain.sect.models import SectMasteryKind
from wuxia.domain.sites.lifecycle import SiteLifecycleState, SiteOriginFamily
from wuxia.domain.sites.source_predicates import (
    SiteArtifactProfile,
    SiteDangerTier,
    SiteResolutionProfile,
)
from wuxia.infrastructure.database.orm.agent_development import AgentAttributeStateORM
from wuxia.infrastructure.database.orm.agent_skill_mutations import AgentSkillMutationORM
from wuxia.infrastructure.database.orm.agent_skills import AgentSkillORM
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.expedition_submissions import ExpeditionSubmissionORM
from wuxia.infrastructure.database.orm.historical_sites import HistoricalSiteORM
from wuxia.infrastructure.database.orm.relationships import RelationshipORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.skill_modifiers import SkillModifierORM
from wuxia.infrastructure.database.orm.skill_mutations import SkillMutationORM
from wuxia.infrastructure.database.orm.skills import SkillORM
from wuxia.infrastructure.database.orm.world_events import WorldEventORM
from wuxia.infrastructure.event_sourcing.outbox import EventOutbox
from wuxia.infrastructure.event_sourcing.postgres_event_store import PostgresEventStore


def _relationship_projection_event_id(
    expedition_event_id: uuid.UUID,
    source_agent_id: uuid.UUID,
    target_agent_id: uuid.UUID,
) -> uuid.UUID:
    pair_key = ":".join(sorted((str(source_agent_id), str(target_agent_id))))
    return uuid.uuid5(expedition_event_id, f"relationship:{pair_key}")


class ExpeditionResolutionService:
    """One submission at a time; resolution and every consequence share its DB transaction."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._relationships = RelationshipService(session)
        self._memories = MemoryMaterializationService(session)
        self._event_store = PostgresEventStore(lambda: session, outbox=EventOutbox(lambda: session))

    async def resolve_pending(
        self,
        *,
        limit: int = 20,
        submission_ids: tuple[uuid.UUID, ...] | None = None,
        sect_id: uuid.UUID | None = None,
        simulation_date: date | None = None,
    ) -> int:
        if limit <= 0:
            return 0
        if simulation_date is not None and sect_id is None:
            raise ValueError("A run simulation_date requires an owning sect_id.")
        statement = select(ExpeditionSubmissionORM).where(
            ExpeditionSubmissionORM.status == "submitted",
            ExpeditionSubmissionORM.resolution_status == "pending",
            or_(
                ExpeditionSubmissionORM.route_id.is_(None),
                ExpeditionSubmissionORM.traversal_status == "completed",
            ),
        )
        if sect_id is not None:
            statement = statement.where(ExpeditionSubmissionORM.sect_id == sect_id)
        if submission_ids is not None:
            if not submission_ids:
                return 0
            statement = statement.where(ExpeditionSubmissionORM.id.in_(submission_ids))
        submissions = (
            await self._session.scalars(
                statement.order_by(
                    ExpeditionSubmissionORM.resolution_attempted_at.asc().nullsfirst(),
                    ExpeditionSubmissionORM.submitted_at,
                    ExpeditionSubmissionORM.id,
                )
                .with_for_update(skip_locked=True)
                .limit(limit)
            )
        ).all()
        resolved = 0
        for submission in submissions:
            submission.resolution_attempted_at = datetime.now(tz=UTC)
            site = await self._session.scalar(
                select(HistoricalSiteORM)
                .where(HistoricalSiteORM.id == submission.site_id)
                .with_for_update()
            )
            if site is None:
                submission.resolution_blockers = ["site_resolution_profile_missing"]
                continue
            if site.visibility_scope == "private" and site.origin_sect_id != submission.sect_id:
                submission.resolution_blockers = ["private_site_ownership_changed"]
                continue
            if site.origin_sect_id != submission.sect_id:
                submission.resolution_blockers = ["site_profile_visibility_unverified"]
                continue
            if not isinstance(site.resolution_profile, dict):
                submission.resolution_blockers = ["site_resolution_profile_missing"]
                continue
            if site.lifecycle_state not in {
                SiteLifecycleState.DECLINING.value,
                SiteLifecycleState.RUINED.value,
            }:
                submission.resolution_blockers = ["site_not_expedition_ready"]
                continue
            source = await self._session.scalar(
                select(WorldEventORM).where(
                    WorldEventORM.event_id == site.source_event_id,
                    WorldEventORM.sect_id == submission.sect_id,
                )
            )
            if source is None or source.simulation_date is None:
                submission.resolution_blockers = ["site_origin_canonical_date_missing"]
                continue
            issue_date = simulation_date or await StoryIssueProjectionService(
                self._session
            ).latest_committed_simulation_date(submission.sect_id)
            if source.simulation_date > issue_date:
                submission.resolution_blockers = ["site_origin_after_simulation_date"]
                continue
            blockers, profile = await self._build_profiles(submission, site)
            if blockers:
                submission.resolution_blockers = sorted(set(blockers))
                continue

            assert profile is not None
            resolution = resolve_expedition(
                submission_id=submission.id,
                sect=profile["sect"],
                roster=profile["roster"],
                leader_agent_id=submission.leader_agent_id,
                site=profile["site"],
                mastery=profile["mastery"],
                mentorship=profile["mentorship"],
                strategy=ExpeditionStrategy(submission.strategy),
                recovery_agent_id=submission.recovery_agent_id,
            )
            await self._materialize(
                submission,
                site,
                resolution,
                profile,
                simulation_date=issue_date,
            )
            resolved += 1
        await self._session.flush()
        return resolved

    async def _build_profiles(
        self,
        submission: ExpeditionSubmissionORM,
        site: HistoricalSiteORM,
    ) -> tuple[list[str], dict[str, Any] | None]:
        blockers: list[str] = []
        raw = site.resolution_profile
        if not isinstance(raw, dict) or raw.get("schema_version") != 1:
            return ["unsupported_site_resolution_profile"], None
        try:
            authored_profile = SiteResolutionProfile(
                site_name=str(raw["site_name"]),
                danger_tier=SiteDangerTier(str(raw["danger_tier"])),
                primary_affinity=str(raw["primary_affinity"]),
                base_required_power=float(raw["base_required_power"]),
                discovered_at=datetime.fromisoformat(str(raw["discovered_at"])),
                artifacts=tuple(
                    SiteArtifactProfile(
                        id=uuid.UUID(str(item["id"])),
                        name=str(item["name"]),
                        mastery_affinity=str(item["mastery_affinity"]),
                        prestige_value=float(item["prestige_value"]),
                        lore_summary=str(item["lore_summary"]),
                        lineage_fragment=item.get("lineage_fragment"),
                    )
                    for item in raw.get("artifacts", [])
                ),
                investigation_progress=float(raw["investigation_progress"]),
                schema_version=int(raw["schema_version"]),
            )
            artifacts = tuple(
                KnowledgeArtifact(
                    id=item.id,
                    name=item.name,
                    mastery_affinity=SectMasteryKind(item.mastery_affinity),
                    prestige_value=item.prestige_value,
                    lore_summary=item.lore_summary,
                    lineage_fragment=item.lineage_fragment,
                )
                for item in authored_profile.artifacts
            )
            ruin = RuinSpec(
                id=site.id,
                name=authored_profile.site_name,
                stage=RuinStage.PREPARED,
                danger_tier=RuinDangerTier(authored_profile.danger_tier.value),
                primary_affinity=SectMasteryKind(authored_profile.primary_affinity),
                base_required_power=authored_profile.base_required_power,
                discovered_at=authored_profile.discovered_at,
                artifacts=artifacts,
                investigation_progress=authored_profile.investigation_progress,
            )
        except (KeyError, TypeError, ValueError):
            return ["invalid_site_resolution_profile"], None

        try:
            member_ids = [uuid.UUID(str(value)) for value in submission.member_agent_ids]
        except (TypeError, ValueError):
            return ["invalid_persisted_roster"], None
        if len(set(member_ids)) != len(member_ids) or submission.leader_agent_id not in member_ids:
            return ["invalid_persisted_roster"], None
        if (
            submission.recovery_agent_id is not None
            and submission.recovery_agent_id not in member_ids
        ):
            return ["recovery_agent_not_in_roster"], None
        rows = list(
            (
                await self._session.scalars(
                    select(AgentORM)
                    .where(
                        AgentORM.sect_id == submission.sect_id,
                        AgentORM.id.in_(member_ids),
                    )
                    .order_by(AgentORM.id)
                    .with_for_update()
                )
            ).all()
        )
        by_id = {row.id: row for row in rows}
        if set(by_id) != set(member_ids):
            return ["roster_membership_no_longer_valid"], None
        discovery_states = (
            await self._session.scalars(
                select(AgentAttributeStateORM).where(
                    AgentAttributeStateORM.agent_id.in_(member_ids),
                    AgentAttributeStateORM.attribute_key == ATTRIBUTE_DISCOVERY,
                )
            )
        ).all()
        discovery_by_agent = {state.agent_id: state.current_value for state in discovery_states}
        sect = await self._session.get(SectORM, submission.sect_id)
        if sect is None:
            return ["sect_unavailable"], None

        skill_rows = (
            await self._session.execute(
                select(AgentSkillORM, SkillORM)
                .join(SkillORM, SkillORM.id == AgentSkillORM.skill_id)
                .where(AgentSkillORM.agent_id.in_(member_ids))
                .order_by(AgentSkillORM.agent_id, SkillORM.id)
            )
        ).all()
        skill_ids = [skill.id for _, skill in skill_rows]
        base_modifiers: dict[uuid.UUID, list[SkillModifierORM]] = {
            skill_id: [] for skill_id in skill_ids
        }
        if skill_ids:
            modifier_rows = (
                await self._session.scalars(
                    select(SkillModifierORM)
                    .where(SkillModifierORM.skill_id.in_(skill_ids))
                    .order_by(SkillModifierORM.skill_id, SkillModifierORM.id)
                )
            ).all()
            for modifier in modifier_rows:
                base_modifiers.setdefault(modifier.skill_id, []).append(modifier)
        mutations = (
            await self._session.execute(
                select(
                    AgentSkillMutationORM.agent_skill_id,
                    SkillMutationORM.id,
                    SkillMutationORM.modifiers,
                )
                .join(SkillMutationORM, SkillMutationORM.id == AgentSkillMutationORM.mutation_id)
                .where(
                    AgentSkillMutationORM.active.is_(True),
                    AgentSkillMutationORM.unlocked.is_(True),
                    AgentSkillMutationORM.agent_skill_id.in_([row.id for row, _ in skill_rows]),
                )
                .order_by(AgentSkillMutationORM.agent_skill_id, AgentSkillMutationORM.mutation_id)
            )
        ).all()
        mutation_modifiers: dict[uuid.UUID, list[tuple[uuid.UUID, dict[str, Any]]]] = {}
        for skill_row_id, mutation_id, modifiers in mutations:
            mutation_modifiers.setdefault(skill_row_id, []).extend(
                (mutation_id, value)
                for value in (modifiers.values() if isinstance(modifiers, dict) else modifiers)
                if isinstance(value, dict)
            )

        roster: list[CombatantProfile] = []
        matched: list[uuid.UUID] = []
        mastery_evidence: list[tuple[uuid.UUID, str, str]] = []
        requested_affinity = str(raw["primary_affinity"])
        affinity_category = (
            "weapon"
            if requested_affinity in {"sword", "spear", "bow", "blade", "hammer", "staff", "dagger"}
            else "element"
            if requested_affinity
            in {"fire", "water", "earth", "wind", "lightning", "ice", "wood", "metal"}
            else "discipline"
        )
        for row in rows:
            affinity = next(
                (
                    trait.get("latent_affinity")
                    for trait in row.traits or []
                    if isinstance(trait, dict) and isinstance(trait.get("latent_affinity"), dict)
                ),
                None,
            )
            if (
                isinstance(affinity, dict)
                and affinity.get("category") == affinity_category
                and affinity.get("value") == requested_affinity
            ):
                matched.append(row.id)
                mastery_evidence.append((row.id, affinity_category, requested_affinity))
            combat_bonus = 0.0
            sources: list[dict[str, object]] = []
            weapon_mastery = element_mastery = 0.0
            for skill_row, skill in skill_rows:
                if skill_row.agent_id != row.id:
                    continue
                relevant_base_modifiers = [
                    modifier
                    for modifier in base_modifiers.get(skill.id, [])
                    if modifier.stat == "combat_power"
                ]
                base = sum(
                    modifier.additive * skill_row.level for modifier in relevant_base_modifiers
                )
                mutation_bonus = sum(
                    float(modifier.get("additive", 0.0)) * skill_row.level
                    for _, modifier in mutation_modifiers.get(skill_row.id, [])
                    if modifier.get("stat") == "combat_power"
                )
                combat_bonus += base + mutation_bonus
                if base + mutation_bonus:
                    sources.append(
                        {
                            "skill_id": str(skill.id),
                            "agent_skill_id": str(skill_row.id),
                            "level": skill_row.level,
                            "combat_power_modifier": base + mutation_bonus,
                            "base_modifier_ids": [
                                str(modifier.id) for modifier in relevant_base_modifiers
                            ],
                            "mutation_ids": [
                                str(mutation_id)
                                for mutation_id, modifier in mutation_modifiers.get(
                                    skill_row.id, []
                                )
                                if modifier.get("stat") == "combat_power"
                            ],
                        }
                    )
            try:
                power = calculate_combat_power(
                    realm=row.cultivation_stage.value,
                    attributes={"combat_power": combat_bonus},
                    weapon_mastery_level=weapon_mastery,
                    element_mastery_level=element_mastery,
                    trait_bonus=0.0,
                    relationship_bonus=0.0,
                    seeded_roll=0.0,
                ).total_power
            except ValueError:
                blockers.append(f"unsupported_cultivation_stage:{row.id}")
                continue
            sources.append({"source": "cultivation_stage", "value": row.cultivation_stage.value})
            roster.append(
                CombatantProfile(
                    row.id,
                    row.name,
                    row.cultivation_stage.value,
                    power,
                    tuple(sources),
                    discovery_by_agent.get(row.id, 0),
                )
            )

        relationships = (
            await self._session.scalars(
                select(RelationshipORM)
                .where(
                    RelationshipORM.sect_id == submission.sect_id,
                    RelationshipORM.source_agent_id.in_(member_ids),
                    RelationshipORM.target_agent_id.in_(member_ids),
                    cast(RelationshipORM.relationship_type, String)
                    == RelationshipType.MENTOR.value,
                )
                .order_by(RelationshipORM.source_agent_id, RelationshipORM.target_agent_id)
            )
        ).all()
        mentor_pairs: list[tuple[uuid.UUID, uuid.UUID]] = []
        mentorship_source_ids: set[uuid.UUID] = set()
        for mentor_rel in relationships:
            reciprocal = await self._session.scalar(
                select(RelationshipORM.id).where(
                    RelationshipORM.sect_id == submission.sect_id,
                    RelationshipORM.source_agent_id == mentor_rel.target_agent_id,
                    RelationshipORM.target_agent_id == mentor_rel.source_agent_id,
                    cast(RelationshipORM.relationship_type, String)
                    == RelationshipType.DISCIPLE.value,
                )
            )
            if reciprocal is not None:
                mentor_pairs.append((mentor_rel.source_agent_id, mentor_rel.target_agent_id))
                mentorship_source_ids.update((mentor_rel.id, reciprocal))

        return blockers, {
            "sect": ExpeditionSectProfile(submission.sect_id, sect.name, sect.specialization.value),
            "site": ruin,
            "roster": tuple(roster),
            "mastery": MasteryProfile(
                requested_affinity,
                tuple(sorted(matched, key=str)),
                tuple(sorted(mastery_evidence, key=lambda item: str(item[0]))),
            ),
            "mentorship": MentorshipProfile(
                tuple(mentor_pairs),
                tuple(sorted(mentorship_source_ids, key=str)),
            ),
            "agent_rows": rows,
        }

    async def _materialize(
        self,
        submission: ExpeditionSubmissionORM,
        site: HistoricalSiteORM,
        resolution: ExpeditionResolution,
        profile: dict[str, Any],
        *,
        simulation_date: date | None = None,
    ) -> None:
        if site.resolution_profile is None:
            raise ValueError("Expedition resolution requires a site resolution profile.")
        occurred_at = datetime.now(tz=UTC)
        outcome = resolution.outcome
        artifact_payloads = [
            {
                "artifact_id": str(artifact.id),
                "name": artifact.name,
                "mastery_affinity": artifact.mastery_affinity.value,
                "lore_summary": artifact.lore_summary,
                "lineage_fragment": artifact.lineage_fragment,
            }
            for artifact in outcome.artifacts_acquired
        ]
        investigation_outcome = resolution.recovery_investigation
        recovery_investigation = (
            {
                "agent_id": str(investigation_outcome.agent_id),
                "status": investigation_outcome.status,
                "evidence_artifact_ids": [
                    str(value) for value in investigation_outcome.evidence_artifact_ids
                ],
            }
            if investigation_outcome is not None
            else None
        )
        power_sources = {
            str(member.agent_id): {
                "cultivation_stage": member.cultivation_stage,
                "combat_power": member.combat_power,
                "sources": list(member.power_sources),
            }
            for member in resolution.roster
        }
        mentor_links = {frozenset(pair) for pair in resolution.mentorship.mentor_disciple_pairs}
        member_ids = [member.agent_id for member in resolution.roster]
        interaction_kind = {
            (
                True,
                ExpeditionStrategy.GROUPED,
            ): RelationshipInteractionKind.EXPEDITION_SUCCESS_GROUPED,
            (True, ExpeditionStrategy.SPLIT): RelationshipInteractionKind.EXPEDITION_SUCCESS_SPLIT,
            (
                False,
                ExpeditionStrategy.GROUPED,
            ): RelationshipInteractionKind.EXPEDITION_SETBACK_GROUPED,
            (False, ExpeditionStrategy.SPLIT): RelationshipInteractionKind.EXPEDITION_SETBACK_SPLIT,
        }[(outcome.success, outcome.strategy)]
        relationship_pairs = [
            (source_id, target_id)
            for index, source_id in enumerate(member_ids)
            for target_id in member_ids[index + 1 :]
            if frozenset((source_id, target_id)) not in mentor_links
        ]
        outcome_payload = {
            "submission_id": str(submission.id),
            "request_hash": submission.request_hash,
            "site_id": str(site.id),
            "site_source_event_id": str(site.source_event_id),
            "site_profile_schema_version": site.resolution_profile.get("schema_version"),
            "site_version_before": site.version,
            "leader_agent_id": str(resolution.leader_agent_id),
            "recovery_agent_id": (
                str(resolution.recovery_agent_id)
                if resolution.recovery_agent_id is not None
                else None
            ),
            "recovery_investigation": recovery_investigation,
            "roster_agent_ids": [str(member.agent_id) for member in resolution.roster],
            "strategy": outcome.strategy.value,
            "success": outcome.success,
            "effective_power": outcome.effective_power,
            "required_power": outcome.required_power,
            "power_ratio": outcome.power_ratio,
            "power_sources": power_sources,
            "mastery": {
                "site_affinity": resolution.mastery.site_affinity,
                "matched_agent_ids": [str(value) for value in resolution.mastery.matched_agent_ids],
                "evidence": [
                    {"agent_id": str(agent_id), "category": category, "value": value}
                    for agent_id, category, value in resolution.mastery.evidence
                ],
            },
            "mentorship_pairs": [
                [str(mentor), str(disciple)]
                for mentor, disciple in resolution.mentorship.mentor_disciple_pairs
            ],
            "mentorship_source_relationship_ids": [
                str(value) for value in resolution.mentorship.source_relationship_ids
            ],
            "investigation_progress": profile["site"].investigation_progress,
            "deterministic_adjustments": {
                "strategy_multiplier": 1.20
                if outcome.strategy == ExpeditionStrategy.GROUPED
                else 0.95,
                "mentor_multiplier": 1.15 if resolution.mentorship.mentor_disciple_pairs else 1.0,
                "mastery_multiplier": 1.15 if resolution.mastery.matched_agent_ids else 1.0,
                "preparation_multiplier": 1.0
                + min(0.30, max(0.0, profile["site"].investigation_progress / 100.0 * 0.30)),
                "random_roll": 0.0,
                "discovery_multiplier": outcome.discovery_multiplier,
                "discovery_input": {
                    "ruleset_version": outcome.discovery_ruleset_version,
                    "recovery_agent_id": (
                        str(resolution.recovery_agent_id)
                        if resolution.recovery_agent_id is not None
                        else None
                    ),
                    "recovery_investigation": recovery_investigation,
                    "value": resolution.discovery_input_value,
                },
            },
            "prestige_gain": outcome.prestige_gain,
            "affinity_gains": outcome.affinity_gains,
            "injuries": list(outcome.injuries),
            "bond_cohesion_delta": outcome.bond_cohesion_delta,
            "relationship_impact": {
                "interaction_kind": interaction_kind.value,
                "pairs": [],
            },
            "artifacts_acquired": artifact_payloads,
            "site_stage_after": outcome.next_stage.value,
            "site_version_after": site.version + 1,
            "site_evolution": (
                {"site_id": str(site.id), "to_state": "recovered"} if outcome.success else None
            ),
            "summary": outcome.chronicle_summary,
        }
        projection = StoryIssueProjectionService(self._session)
        issue_date = simulation_date or await projection.latest_committed_simulation_date(
            submission.sect_id
        )
        occurred_event = ExpeditionResolvedEvent(
            meta=EventMetadata(
                event_id=resolution.resolution_event_id,
                stream_id=submission.sect_id,
                actor_id=resolution.leader_agent_id,
                sect_id=submission.sect_id,
                occurred_at=occurred_at,
                simulation_date=issue_date,
                correlation_id=submission.id,
                causation_id=site.source_event_id,
            ),
            payload=outcome_payload,
        )
        world_events: list[WorldEvent] = [occurred_event]
        if resolution.discovery_event_id is not None:
            discovery_payload = {
                "source_event_id": str(resolution.resolution_event_id),
                "source_submission_id": str(submission.id),
                "site_id": str(site.id),
                "sect_id": str(submission.sect_id),
                "artifact_ids": [artifact["artifact_id"] for artifact in artifact_payloads],
                "artifacts": artifact_payloads,
                "outcome": "successful_artifact_recovery",
                "recovery_contributor_agent_ids": [
                    str(value) for value in resolution.recovery_contributor_agent_ids
                ],
                "recovery_agent_id": (
                    str(resolution.recovery_agent_id)
                    if resolution.recovery_agent_id is not None
                    else None
                ),
                "recovery_investigation": recovery_investigation,
                "discovery_input_value": resolution.discovery_input_value,
                "discovery_ruleset_version": outcome.discovery_ruleset_version,
                "power_sources": power_sources,
                "visibility": "private",
            }
            world_events.append(
                CanonicalDiscoveryEvent(
                    meta=EventMetadata(
                        event_id=resolution.discovery_event_id,
                        stream_id=submission.sect_id,
                        actor_id=resolution.recovery_agent_id or resolution.leader_agent_id,
                        sect_id=submission.sect_id,
                        occurred_at=occurred_at,
                        simulation_date=issue_date,
                        correlation_id=submission.id,
                        causation_id=resolution.resolution_event_id,
                    ),
                    payload=discovery_payload,
                )
            )
            self._session.add(
                EventORM(
                    id=resolution.discovery_event_id,
                    sect_id=submission.sect_id,
                    event_type=EventType.DISCOVERY,
                    severity=0.7,
                    context={"source": "expedition_artifact_recovery", **discovery_payload},
                    occurred_at=occurred_at,
                    simulation_date=issue_date,
                )
            )
            self._session.add_all(
                [
                    EventParticipantORM(
                        event_id=resolution.discovery_event_id,
                        agent_id=member.agent_id,
                        role=(
                            EventParticipantRole.INITIATOR
                            if resolution.recovery_agent_id is not None
                            and member.agent_id == resolution.recovery_agent_id
                            else EventParticipantRole.WITNESS
                        ),
                    )
                    for member in resolution.roster
                ]
            )

        agents_by_id = {agent.id: agent for agent in profile["agent_rows"]}
        for source_id, target_id in relationship_pairs:
            relationship_result = await self._relationships.apply_interaction(
                sect_id=submission.sect_id,
                source_agent_id=source_id,
                target_agent_id=target_id,
                interaction_kind=interaction_kind,
                occurred_at=occurred_at,
                simulation_date=issue_date,
                event_id=_relationship_projection_event_id(
                    resolution.resolution_event_id,
                    source_id,
                    target_id,
                ),
                action_context={
                    "source_event_id": str(resolution.resolution_event_id),
                    "expedition_submission_id": str(submission.id),
                    "site_id": str(site.id),
                    "outcome": "success" if outcome.success else "setback",
                },
            )
            relationship_event = await self._session.get(EventORM, relationship_result.event_id)
            relationship_context = (
                relationship_event.context
                if relationship_event is not None and isinstance(relationship_event.context, dict)
                else {}
            )
            source_change = relationship_context.get("source")
            target_change = relationship_context.get("target")
            if isinstance(source_change, dict) and isinstance(target_change, dict):
                outcome_payload["relationship_impact"]["pairs"].append(
                    {
                        "event_id": str(relationship_result.event_id),
                        "source_agent_id": str(source_id),
                        "target_agent_id": str(target_id),
                        "source_delta": source_change.get("delta"),
                        "target_delta": target_change.get("delta"),
                        "source_score_before": source_change.get("score_before"),
                        "source_score_after": source_change.get("score_after"),
                        "source_type_before": source_change.get("type_before"),
                        "source_type_after": source_change.get("type_after"),
                        "target_score_before": target_change.get("score_before"),
                        "target_score_after": target_change.get("score_after"),
                        "target_type_before": target_change.get("type_before"),
                        "target_type_after": target_change.get("type_after"),
                    }
                )
            opportunities = [
                {
                    "source_agent_id": str(item.source_agent_id),
                    "target_agent_id": str(item.target_agent_id),
                    "delta": item.delta,
                    "story_hook": item.hook,
                }
                for item in relationship_result.opportunities
            ]
            await self._memories.upsert_hooks(
                build_relationship_memory_hooks(
                    event_id=relationship_result.event_id,
                    interaction_kind=interaction_kind.value,
                    opportunities=opportunities,
                    occurred_at=occurred_at,
                    specialization=profile["sect"].specialization,
                    agent_names={agent_id: agent.name for agent_id, agent in agents_by_id.items()},
                )
            )

        self._session.add(
            EventORM(
                id=resolution.resolution_event_id,
                sect_id=submission.sect_id,
                event_type=EventType.EXPEDITION,
                severity=1.0 if outcome.success else 0.6,
                context={"source": "expedition_resolution", **outcome_payload},
                occurred_at=occurred_at,
                simulation_date=issue_date,
            )
        )
        self._session.add_all(
            [
                EventParticipantORM(
                    event_id=resolution.resolution_event_id,
                    agent_id=member.agent_id,
                    role=(
                        EventParticipantRole.INITIATOR
                        if member.agent_id == resolution.leader_agent_id
                        else EventParticipantRole.WITNESS
                    ),
                )
                for member in resolution.roster
            ]
        )
        await self._session.flush()
        if resolution.discovery_event_id is not None and resolution.recovery_agent_id is not None:
            await record_expedition_discovery_growth(
                self._session,
                resolution.discovery_event_id,
            )
        await self._event_store.append_many_in_session(self._session, world_events)
        if outcome.success:
            await HistoricalSiteService(self._session).evolve(
                site_id=site.id,
                source_event_id=resolution.resolution_event_id,
                family=SiteOriginFamily(site.origin_family),
                target_state=SiteLifecycleState.RECOVERED,
                reason="A successful expedition recorded recovery of the existing site.",
            )

        memory_category = MemoryCategory.PROMOTION if outcome.success else MemoryCategory.DEFEAT
        memory_type = MemoryType.TRIUMPH if outcome.success else MemoryType.DEFEAT
        await self._memories.upsert_hooks(
            [
                MemoryHook(
                    agent_id=member.agent_id,
                    summary=(
                        f"Participated in the successful expedition to {profile['site'].name}; "
                        f"measured power ratio {outcome.power_ratio:.6f}."
                        if outcome.success
                        else f"Retreated from the expedition to {profile['site'].name}; "
                        f"measured power ratio {outcome.power_ratio:.6f}."
                    ),
                    source_event_id=resolution.resolution_event_id,
                    importance=0.75,
                    emotional_weight=0.65 if outcome.success else -0.70,
                    timestamp=occurred_at,
                    memory_type=memory_type,
                    category=memory_category,
                )
                for member in resolution.roster
            ]
        )

        if not outcome.success:
            site.lifecycle_state = SiteLifecycleState.RUINED.value
        submission.outcome = outcome_payload
        submission.resolution_event_id = resolution.resolution_event_id
        submission.discovery_event_ids = (
            [str(resolution.discovery_event_id)] if resolution.discovery_event_id else []
        )
        submission.resolution_blockers = []
        submission.resolution_status = "resolved"
        submission.resolved_at = occurred_at
