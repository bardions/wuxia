"""Seed rich local gameplay state for Chronicles of the Unknown."""

import asyncio
import os
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

import wuxia.infrastructure.database.orm  # noqa: F401
from wuxia.core.security import hash_password
from wuxia.domain.agents.models import CultivationStage, RelationshipType
from wuxia.domain.events.models import EventType
from wuxia.domain.sect.models import (
    SectSpecialization,
    SectSpecializationTier,
    SectTier,
)
from wuxia.infrastructure.database.base import Base
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.auth import PlayerAccountORM, UserORM
from wuxia.infrastructure.database.orm.chronicles import DailyChronicleORM
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.player_notifications import PlayerNotificationORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.relationship_changes import RelationshipChangeORM
from wuxia.infrastructure.database.orm.relationships import RelationshipORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM


async def seed() -> None:
    db_url = os.environ.get("DATABASE_URL", "postgresql+asyncpg://wuxia:wuxia@localhost:5433/wuxia")
    engine = create_async_engine(db_url, future=True)

    # 0. Ensure schema exists
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    now_tz = datetime.now(UTC)
    now_naive = datetime.now(UTC).replace(tzinfo=None)
    today = now_tz.date()

    async with async_session() as session:
        # 1. Find or create user
        email = "local-test-20260911@example.com"
        result = await session.execute(select(UserORM).where(UserORM.email == email))
        user = result.scalar_one_or_none()
        if not user:
            user = UserORM(
                id=uuid.uuid4(),
                email=email,
                password_hash=hash_password("TestPassword!123"),
                is_active=True,
                password_changed_at=now_tz,
                created_at=now_tz,
                updated_at=now_tz,
            )
            session.add(user)
            await session.flush()

        # 2. Get or create player account
        res_pa = await session.execute(
            select(PlayerAccountORM).where(PlayerAccountORM.user_id == user.id)
        )
        pa = res_pa.scalar_one_or_none()
        if not pa:
            player = PlayerORM(
                id=uuid.uuid4(),
                username="keeper_azure",
                email=user.email,
                created_at=now_tz,
                last_active_at=now_tz,
            )
            session.add(player)
            await session.flush()
            pa = PlayerAccountORM(player_id=player.id, user_id=user.id, created_at=now_tz)
            session.add(pa)
            await session.flush()
        else:
            player_res = await session.execute(
                select(PlayerORM).where(PlayerORM.id == pa.player_id)
            )
            player = player_res.scalar_one()

        # 3. Create or update Sect
        sect_res = await session.execute(select(SectORM).where(SectORM.player_id == player.id))
        sect = sect_res.scalar_one_or_none()
        if not sect:
            sect = SectORM(
                id=uuid.uuid4(),
                player_id=player.id,
                name="Azure Cloud Mist Sect",
                tier=SectTier.MORTAL,
                qi_current=150.0,
                qi_lifetime_total=850.0,
                qi_last_updated=now_tz,
                created_at=now_tz,
                momentum_current=85.0,
                momentum_cap=100.0,
                momentum_last_updated=now_tz,
                specialization=SectSpecialization.BALANCED,
                specialization_tier=SectSpecializationTier.FOUNDER,
                evolution_mastery_states={
                    "sword": {
                        "kind": "sword",
                        "score": 62.5,
                        "stage": "strong",
                        "evolution_tier": "school",
                        "last_reinforced_at": now_tz.isoformat(),
                    },
                    "scholar": {
                        "kind": "scholar",
                        "score": 48.0,
                        "stage": "rising",
                        "evolution_tier": "lineage",
                        "last_reinforced_at": now_tz.isoformat(),
                    },
                    "alchemy": {
                        "kind": "alchemy",
                        "score": 35.0,
                        "stage": "latent",
                        "evolution_tier": "individual",
                        "last_reinforced_at": now_tz.isoformat(),
                    },
                    "defense": {
                        "kind": "defense",
                        "score": 22.0,
                        "stage": "latent",
                        "evolution_tier": "individual",
                        "last_reinforced_at": now_tz.isoformat(),
                    },
                },
                evolution_identity_summary={
                    "dominant_masteries": ["sword", "scholar"],
                    "composite_identity": "Imperial Sword Scholars",
                    "stage": "discovered",
                    "identity_name": "Azure Sword Scholars",
                    "tradition_score": 58.0,
                    "support_masteries": ["sword", "scholar"],
                    "tradition_scores": {"sword": 62.5, "scholar": 48.0},
                    "mastery_focus_tier": "school",
                },
            )
            session.add(sect)
            await session.flush()
        else:
            sect.momentum_current = 85.0
            sect.momentum_cap = 100.0
            sect.evolution_mastery_states = {
                "sword": {
                    "kind": "sword",
                    "score": 62.5,
                    "stage": "strong",
                    "evolution_tier": "school",
                    "last_reinforced_at": now_tz.isoformat(),
                },
                "scholar": {
                    "kind": "scholar",
                    "score": 48.0,
                    "stage": "rising",
                    "evolution_tier": "lineage",
                    "last_reinforced_at": now_tz.isoformat(),
                },
                "alchemy": {
                    "kind": "alchemy",
                    "score": 35.0,
                    "stage": "latent",
                    "evolution_tier": "individual",
                    "last_reinforced_at": now_tz.isoformat(),
                },
                "defense": {
                    "kind": "defense",
                    "score": 22.0,
                    "stage": "latent",
                    "evolution_tier": "individual",
                    "last_reinforced_at": now_tz.isoformat(),
                },
            }
            sect.evolution_identity_summary = {
                "dominant_masteries": ["sword", "scholar"],
                "composite_identity": "Imperial Sword Scholars",
                "stage": "discovered",
                "identity_name": "Azure Sword Scholars",
                "tradition_score": 58.0,
                "support_masteries": ["sword", "scholar"],
                "tradition_scores": {"sword": 62.5, "scholar": 48.0},
                "mastery_focus_tier": "school",
            }
            await session.flush()

        # 4. Create Disciples
        disciples_data = [
            (
                "Elder Xiao Feng",
                CultivationStage.FOUNDATION,
                0.95,
                1.4,
                ["Honorable", "Disciplined", "Sword Master"],
                ["Protect Disciple", "Master Skill"],
            ),
            (
                "Disciple Li Wei",
                CultivationStage.QI_CONDENSATION,
                0.85,
                1.1,
                ["Ambitious", "Diligent"],
                ["Learn Skill", "Advance Cultivation"],
            ),
            (
                "Alchemist Bai Ling",
                CultivationStage.QI_CONDENSATION,
                0.80,
                1.2,
                ["Perceptive", "Scholarly"],
                ["Master Skill", "Accumulate Qi"],
            ),
            (
                "Scout Chen Yang",
                CultivationStage.QI_CONDENSATION,
                0.75,
                0.9,
                ["Resourceful", "Cautious"],
                ["Explore Realm"],
            ),
        ]

        agents = []
        for name, stage, loyalty, qi_aff, traits, goals in disciples_data:
            trait_records = [{"title": trait} for trait in traits]
            goal_records = [{"description": goal} for goal in goals]
            existing = await session.execute(
                select(AgentORM).where(AgentORM.sect_id == sect.id, AgentORM.name == name)
            )
            ag = existing.scalar_one_or_none()
            if not ag:
                ag = AgentORM(
                    id=uuid.uuid4(),
                    sect_id=sect.id,
                    name=name,
                    cultivation_stage=stage,
                    loyalty=loyalty,
                    qi_affinity=qi_aff,
                    traits=trait_records,
                    goals=goal_records,
                    created_at=now_naive - timedelta(days=5),
                )
                session.add(ag)
                await session.flush()
            else:
                ag.traits = trait_records
                ag.goals = goal_records
            agents.append(ag)

        # 5. Create Events
        evt1 = EventORM(
            id=uuid.uuid4(),
            sect_id=sect.id,
            event_type=EventType.TRAINING,
            severity=0.8,
            context={"summary": "Elder Xiao Feng led the morning sword forms in the courtyard."},
            occurred_at=now_naive - timedelta(hours=3),
        )
        evt2 = EventORM(
            id=uuid.uuid4(),
            sect_id=sect.id,
            event_type=EventType.DISCOVERY,
            severity=0.9,
            context={
                "summary": (
                    'An ancient scripture fragment on Sword Resonance was deciphered in the '
                    'archive.'
                )
            },
            occurred_at=now_naive - timedelta(hours=1),
        )
        session.add_all([evt1, evt2])
        await session.flush()

        # 6. Create Daily Simulation Run & Chronicle
        run_res = await session.execute(
            select(DailySimulationRunORM).where(
                DailySimulationRunORM.sect_id == sect.id,
                DailySimulationRunORM.simulation_date == today,
            )
        )
        run = run_res.scalar_one_or_none()
        if not run:
            run = DailySimulationRunORM(
                id=uuid.uuid4(),
                sect_id=sect.id,
                simulation_date=today,
                run_key=f"run:{sect.id}:{today}",
                status="completed",
                deterministic_seed=12345678,
                started_at=now_tz - timedelta(hours=4),
                completed_at=now_tz - timedelta(hours=3),
                created_at=now_tz,
                updated_at=now_tz,
            )
            session.add(run)
            await session.flush()

        chronicle_res = await session.execute(
            select(DailyChronicleORM).where(DailyChronicleORM.sect_id == sect.id)
        )
        chronicle = chronicle_res.scalar_one_or_none()
        narrative_text = (
            'The dawn mist parted over Azure Mountain as Elder Xiao Feng '
            'gathered the disciples in the courtyard. '
            'Disciple Li Wei executed the third movement of the Morning '
            'Breeze sequence with newfound precision, drawing a nod of '
            'quiet approval from the Elder.\n\n'
            'Later in the afternoon, Alchemist Bai Ling reported a subtle '
            'resonance in the scripture hall: the ancient Sword Resonance '
            'text has begun yielding its secrets to patient study. '
            'Meanwhile, Scout Chen Yang returned from the western ridge '
            'with news that rival sects are observing the valley with '
            'growing caution.\n\n'
            'As evening settled, the sect stood fortified—with 85% '
            'Momentum stored and traditions deepening toward the Azure '
            'Sword Scholars path.'
        )

        if not chronicle:
            chronicle = DailyChronicleORM(
                id=uuid.uuid4(),
                run_id=run.id,
                sect_id=sect.id,
                simulation_date=today,
                narrative=narrative_text,
                style="wuxia_classical",
                locale="en-US",
                used_fallback=False,
                word_count=len(narrative_text.split()),
                prompt_tokens=150,
                completion_tokens=220,
                model_deployment="gpt-storyteller",
                generated_at=now_tz - timedelta(hours=3),
            )
            session.add(chronicle)
            await session.flush()
        else:
            chronicle.narrative = narrative_text
            chronicle.generated_at = now_tz - timedelta(hours=3)

        # 7. Create Relationships & History
        if len(agents) >= 3:
            rel_res = await session.execute(
                select(RelationshipORM).where(
                    RelationshipORM.source_agent_id == agents[0].id,
                    RelationshipORM.target_agent_id == agents[1].id,
                )
            )
            rel = rel_res.scalar_one_or_none()
            if not rel:
                rel = RelationshipORM(
                    id=uuid.uuid4(),
                    sect_id=sect.id,
                    source_agent_id=agents[0].id,
                    target_agent_id=agents[1].id,
                    relationship_type=RelationshipType.MENTOR,
                    score=85,
                    updated_at=now_naive,
                )
                session.add(rel)

            hist_res = await session.execute(
                select(RelationshipChangeORM).where(RelationshipChangeORM.sect_id == sect.id)
            )
            hist = hist_res.scalars().first()
            if not hist:
                hist1 = RelationshipChangeORM(
                    id=uuid.uuid4(),
                    sect_id=sect.id,
                    source_agent_id=agents[0].id,
                    target_agent_id=agents[1].id,
                    relationship_event_id=evt1.id,
                    interaction_kind="mentor_guidance",
                    old_type="neutral",
                    new_type="mentor",
                    score_before=50,
                    score_after=75,
                    delta=25,
                    story_hook=(
                        "Elder Xiao Feng recognized Disciple Li Wei's dedication and took him "
                        'as a personal student.'
                    ),
                    occurred_at=now_naive - timedelta(hours=3),
                )
                hist2 = RelationshipChangeORM(
                    id=uuid.uuid4(),
                    sect_id=sect.id,
                    source_agent_id=agents[1].id,
                    target_agent_id=agents[2].id,
                    relationship_event_id=evt2.id,
                    interaction_kind="joint_research",
                    old_type="neutral",
                    new_type="friend",
                    score_before=50,
                    score_after=65,
                    delta=15,
                    story_hook=(
                        'Disciple Li Wei and Alchemist Bai Ling shared insights on spirit herb '
                        'cultivation.'
                    ),
                    occurred_at=now_naive - timedelta(hours=1),
                )
                session.add_all([hist1, hist2])

        # 8. Create Notifications
        notif_res = await session.execute(
            select(PlayerNotificationORM).where(PlayerNotificationORM.player_id == player.id)
        )
        existing_notifs = notif_res.scalars().all()
        if not existing_notifs:
            n1 = PlayerNotificationORM(
                id=uuid.uuid4(),
                player_id=player.id,
                event_id=evt2.id,
                created_at=now_tz - timedelta(hours=1),
                acknowledged_at=None,
                dismissed_at=None,
            )
            session.add(n1)

        await session.commit()
        print(f"Successfully seeded rich cultivation sect state for {email}!")


if __name__ == "__main__":
    asyncio.run(seed())
