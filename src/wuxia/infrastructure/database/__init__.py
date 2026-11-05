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
    NpcSectDecisionORM,
    PlayerAccountORM,
    PlayerORM,
    QiAllocationORM,
    RefreshTokenFamilyORM,
    RefreshTokenORM,
    RegionalLandmarkInfluenceORM,
    RegionalLandmarkORM,
    RelationshipChangeORM,
    RelationshipORM,
    RivalSectDailyEventORM,
    RivalSectORM,
    SeasonalRealmSnapshotORM,
    SectORM,
    SkillModifierORM,
    SkillMutationORM,
    SkillORM,
    StoryEventChainORM,
    StoryIssueParticipantORM,
    StoryIssueThreadEventORM,
    StoryIssueThreadORM,
    StoryORM,
    TreatyORM,
    UserORM,
    WorldEventORM,
)
