# Import order respects FK dependencies:
#   players → sects → agents → skills/agent_skills/buildings/events
#   → relationships/memories/stories/activities

from wuxia.infrastructure.database.orm.activities import ActivityORM
from wuxia.infrastructure.database.orm.agent_development import (
    AgentAttributeGrowthORM,
    AgentAttributeStateORM,
)
from wuxia.infrastructure.database.orm.agent_skill_mutations import AgentSkillMutationORM
from wuxia.infrastructure.database.orm.agent_skills import AgentSkillORM
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.auth import (
    AuthAuditEventORM,
    AuthRateLimitBucketORM,
    PlayerAccountORM,
    RefreshTokenFamilyORM,
    RefreshTokenORM,
    UserORM,
)
from wuxia.infrastructure.database.orm.buildings import BuildingORM
from wuxia.infrastructure.database.orm.chronicles import AgentJournalORM, DailyChronicleORM
from wuxia.infrastructure.database.orm.culture_packs import (
    CultureLocalizationORM,
    CulturePackConfigORM,
    CulturePackORM,
    SectCultureORM,
)
from wuxia.infrastructure.database.orm.discovery_contests import (
    DiscoveryContestORM,
    DiscoveryContestResolutionORM,
    InterpretationCandidateORM,
    InterpretationEvidenceORM,
)
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.expedition_submissions import ExpeditionSubmissionORM
from wuxia.infrastructure.database.orm.exploration_routes import (
    AgentRouteFamiliarityORM,
    ExplorationRouteORM,
    RouteDetectionRecordORM,
)
from wuxia.infrastructure.database.orm.historical_sites import HistoricalSiteORM
from wuxia.infrastructure.database.orm.legendary_discoveries import (
    LegendaryDiscoveryORM,
    LegendaryEvaluationORM,
    LegendaryEvidenceORM,
)
from wuxia.infrastructure.database.orm.lost_discoveries import (
    DiscoveryFragmentORM,
    DiscoveryTransitionORM,
    LostDiscoveryORM,
    RecoveryEvidenceORM,
)
from wuxia.infrastructure.database.orm.memories import MemoryORM
from wuxia.infrastructure.database.orm.physical_challenges import PhysicalChallengeRunORM
from wuxia.infrastructure.database.orm.player_engagement_events import PlayerEngagementEventORM
from wuxia.infrastructure.database.orm.player_mutation_idempotency import (
    PlayerMutationIdempotencyORM,
)
from wuxia.infrastructure.database.orm.player_mutation_replay_metrics import (
    PlayerMutationReplayMetricORM,
)
from wuxia.infrastructure.database.orm.player_notifications import PlayerNotificationORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.qi_allocations import QiAllocationORM
from wuxia.infrastructure.database.orm.realm_history import (
    NpcSectDecisionORM,
    RegionalLandmarkInfluenceORM,
    RegionalLandmarkORM,
    SeasonalRealmSnapshotORM,
    TreatyORM,
)
from wuxia.infrastructure.database.orm.relationship_changes import RelationshipChangeORM
from wuxia.infrastructure.database.orm.relationships import RelationshipORM
from wuxia.infrastructure.database.orm.rival_sects import (
    InterSectRelationORM,
    RivalSectDailyEventORM,
    RivalSectORM,
)
from wuxia.infrastructure.database.orm.sect_action_idempotency import SectActionIdempotencyORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.site_evolutions import SiteEvolutionORM
from wuxia.infrastructure.database.orm.skill_modifiers import SkillModifierORM
from wuxia.infrastructure.database.orm.skill_mutations import SkillMutationORM
from wuxia.infrastructure.database.orm.skills import SkillORM
from wuxia.infrastructure.database.orm.stories import (
    StoryORM,  # must precede EventORM (deferred FK)
)
from wuxia.infrastructure.database.orm.story_event_chains import StoryEventChainORM
from wuxia.infrastructure.database.orm.story_issues import (
    StoryIssueParticipantORM,
    StoryIssueThreadEventORM,
    StoryIssueThreadORM,
)
from wuxia.infrastructure.database.orm.survival_retreat import (
    SurvivalExposureORM,
    SurvivalResponseORM,
    SurvivalSuccessORM,
)
from wuxia.infrastructure.database.orm.worker_metrics import WorkerFailureTickORM
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM, WorldEventORM
from wuxia.infrastructure.database.orm.world_history import (
    FutureGenerationImpactORM,
    WorldHistoryEvidenceORM,
    WorldHistoryLegacyORM,
)

__all__ = [
    "PhysicalChallengeRunORM",
    "SurvivalExposureORM",
    "SurvivalResponseORM",
    "SurvivalSuccessORM",
    "RouteDetectionRecordORM",
    "HistoricalSiteORM",
    "ExplorationRouteORM",
    "AgentRouteFamiliarityORM",
    "DiscoveryContestORM",
    "DiscoveryContestResolutionORM",
    "InterpretationCandidateORM",
    "InterpretationEvidenceORM",
    "SiteEvolutionORM",
    "LostDiscoveryORM",
    "DiscoveryContestORM",
    "DiscoveryContestResolutionORM",
    "InterpretationCandidateORM",
    "InterpretationEvidenceORM",
    "DiscoveryTransitionORM",
    "DiscoveryFragmentORM",
    "RecoveryEvidenceORM",
    "LegendaryDiscoveryORM",
    "LegendaryEvidenceORM",
    "LegendaryEvaluationORM",
    "WorldHistoryEvidenceORM",
    "WorldHistoryLegacyORM",
    "FutureGenerationImpactORM",
    "LegendaryDiscoveryORM",
    "LegendaryEvidenceORM",
    "LegendaryEvaluationORM",
    "LegendaryDiscoveryORM",
    "LegendaryEvidenceORM",
    "LegendaryEvaluationORM",
    "ExpeditionSubmissionORM",
    "PlayerORM",
    "PlayerMutationIdempotencyORM",
    "PlayerMutationReplayMetricORM",
    "PlayerNotificationORM",
    "PlayerEngagementEventORM",
    "SectORM",
    "AgentORM",
    "AgentAttributeStateORM",
    "AgentAttributeGrowthORM",
    "SkillORM",
    "AgentSkillORM",
    "SkillModifierORM",
    "SkillMutationORM",
    "AgentSkillMutationORM",
    "QiAllocationORM",
    "RivalSectORM",
    "InterSectRelationORM",
    "RivalSectDailyEventORM",
    "TreatyORM",
    "RegionalLandmarkORM",
    "RegionalLandmarkInfluenceORM",
    "SeasonalRealmSnapshotORM",
    "NpcSectDecisionORM",
    "BuildingORM",
    "StoryORM",
    "EventORM",
    "EventParticipantORM",
    "RelationshipORM",
    "RelationshipChangeORM",
    "StoryEventChainORM",
    "StoryIssueThreadORM",
    "StoryIssueThreadEventORM",
    "StoryIssueParticipantORM",
    "MemoryORM",
    "ActivityORM",
    "SectActionIdempotencyORM",
    "WorldEventORM",
    "EventOutboxORM",
    "DailyChronicleORM",
    "AgentJournalORM",
    "CulturePackORM",
    "CultureLocalizationORM",
    "CulturePackConfigORM",
    "SectCultureORM",
    "UserORM",
    "PlayerAccountORM",
    "RefreshTokenFamilyORM",
    "RefreshTokenORM",
    "AuthAuditEventORM",
    "AuthRateLimitBucketORM",
    "DailySimulationRunORM",
    "WorkerFailureTickORM",
]
