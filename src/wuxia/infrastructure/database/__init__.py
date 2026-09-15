"""
ORM table registry.

All models must be imported here so Alembic autogenerate detects them.
"""
from wuxia.infrastructure.database.base import Base  # noqa: F401
from wuxia.infrastructure.database.orm import (  # noqa: F401
    ActivityORM,
    AgentJournalORM,
    AgentORM,
    AgentSkillMutationORM,
    AgentSkillORM,
    AuthAuditEventORM,
    BuildingORM,
    DailyChronicleORM,
    DailySimulationRunORM,
    EventORM,
    EventOutboxORM,
    EventParticipantORM,
    InterSectRelationORM,
    MemoryORM,
    PlayerAccountORM,
    PlayerORM,
    QiAllocationORM,
    RefreshTokenFamilyORM,
    RefreshTokenORM,
    RelationshipChangeORM,
    RelationshipORM,
    RegionalLandmarkORM,
    RegionalLandmarkInfluenceORM,
    NpcSectDecisionORM,
    RivalSectDailyEventORM,
    RivalSectORM,
    SeasonalRealmSnapshotORM,
    SectORM,
    SkillModifierORM,
    SkillMutationORM,
    SkillORM,
    StoryEventChainORM,
    StoryORM,
    TreatyORM,
    UserORM,
    WorldEventORM,
)
