# Agent Architecture

## Purpose

This document explains how autonomous agents function in Wuxia and how engineers should extend the system without violating deterministic simulation rules.

## Assumptions

- AI is never used for agent decisions.
- Agents act in deterministic simulation ticks.
- Agent behavior emerges from perception, evaluation, goals, skills, memories, and relationships.
- Events are the durable output of agent action.

## Agent Lifecycle

At a high level, an agent loops through:

1. observe world state
2. interpret significance
3. choose a deterministic action
4. emit a durable event
5. update memories and relationships

## Lifecycle Sequence

```mermaid
sequenceDiagram
    autonumber
    participant Scheduler
    participant PerceptionSource
    participant Agent
    participant Evaluator
    participant Decider
    participant ActionSink
    participant EventStore

    Scheduler->>PerceptionSource: build_perception(agent_id, sect_id)
    PerceptionSource-->>Agent: Perception
    Agent->>Evaluator: evaluate(perception, goals, memories, relationships)
    Evaluator-->>Agent: Evaluation
    Agent->>Decider: choose_action(evaluation, skills, role constraints)
    Decider-->>Agent: Action
    Agent->>ActionSink: emit(action)
    ActionSink->>EventStore: persist event(s)
    EventStore-->>ActionSink: persisted
    ActionSink-->>Agent: ActionResult
```

## Agent State Model

Agents own or reference the following domains:

- identity
- cultivation stage
- skill list
- active goals
- personality traits
- Relationships to other agents
- Memories of prior events
- sect membership and role context

## Core Design Rule

Each new system must answer how it changes:

- what the agent can perceive
- how the agent scores options
- which actions are legal
- what Events it can emit
- which Relationships and Memories it updates

## Perception

Perception is a structured snapshot, not raw database access.

Inputs typically include:

- current sect Qi conditions
- nearby threats and opportunities
- rival presence
- building availability
- relationship-driven stimuli
- recent event summaries

Perception should remain bounded and composable so the simulation can scale.

## Decision-Making

Decision making is deterministic and rule-based.

Decision score inputs:

- stimulus intensity
- personality trait modifiers
- active goal relevance
- memory-based influence
- relationship-based influence
- skill readiness and role fit

The winning action is the highest scoring legal action after tie-breaking.

## Goal Engine

Agents maintain goals that evolve over time and influence both perception and action selection. Every goal belongs to a category so the simulation can model internal tension and prioritization.

Goal categories:

- `personal_growth`
- `status`
- `power`
- `wealth`
- `knowledge`
- `recognition`

Core rules:

- goals are not static; they gain urgency as circumstances intensify
- goal category drives conflict detection between competing objectives
- a power-first agent may conflict with a recognition-first agenda even when both are legitimate
- completion creates a durable memory record but does not bypass the deterministic decision pipeline

Example conflict:

- `SEIZE_POWER` and `BECOME_ELDER` often push in opposite directions when status and power compete for the same attention budget
- `MASTER_SKILL` and `SEIZE_POWER` create a long-game vs immediate-gratification tension
- `LEARN_SKILL` and `LEAD_SECT` can conflict when personal cultivation is overshadowed by leadership obligations

The goal engine therefore does three things:

1. advances progress toward a goal
2. increases or decreases urgency based on context
3. surfaces explicit goal conflicts for decision scoring and story escalation

## Action Generation

Agents can autonomously:

- train
- explore
- spar
- investigate
- betray
- cooperate
- discover
- defend
- mentor
- challenge

Actions must be emitted as structured intents before they become Events.

## Memory Usage

Memories are part of agent context, not flavor-only metadata.

Memories affect:

- salience of future stimuli
- trust and hostility persistence
- willingness to cooperate
- likelihood of revenge or protective action

Examples:

- a betrayal memory increases vigilance and rivalry response
- a triumph memory increases confidence around breakthroughs
- a bond memory strengthens protective behavior toward an ally

## Relationship Impact

Relationships are directional and dynamic.

Relationships affect:

- challenge likelihood
- alliance formation
- mentorship opportunities
- betrayal probability
- interpretation of ambiguous events

Example:

- the same training accident may be interpreted as negligence, sabotage, or misfortune depending on the existing relationship score.

## Agent State Diagram

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Observing
    Observing --> Evaluating
    Evaluating --> Deciding
    Deciding --> Acting
    Acting --> UpdatingSocialState
    UpdatingSocialState --> RecordingEvent
    RecordingEvent --> Idle
```

## Class Diagram

```mermaid
classDiagram
    class Agent {
      UUID id
      UUID sect_id
      CultivationStage cultivation_stage
      list~Trait~ traits
      list~Goal~ goals
      list~AgentSkill~ skills
      list~Relationship~ relationships
      list~Memory~ memories
      learn_skill()
      gain_xp()
      set_relationship()
      remember()
    }

    class Goal {
      UUID id
      GoalType goal_type
      float priority
      UUID target_id
      float progress
    }

    class Memory {
      UUID id
      MemoryType memory_type
      float importance
      float emotional_weight
      UUID event_id
    }

    class Relationship {
      UUID id
      UUID target_agent_id
      RelationshipType relationship_type
      int score
    }

    class AgentSkill {
      UUID id
      UUID skill_id
      int level
      int xp
    }

    Agent --> Goal
    Agent --> Memory
    Agent --> Relationship
    Agent --> AgentSkill
```

## Scaling Strategy

To keep agent simulation scalable:

- keep perception snapshots small
- process sect-days independently where possible
- persist only durable Events and meaningful state changes
- prefer derived read models for dashboards and reports
- avoid loading the entire world graph into one simulation transaction

## Extension Guidelines

When adding a new feature:

### Agents

- add explicit legal actions or modifiers

### Relationships

- define how scores shift and which transitions matter

### Memories

- define whether the feature generates memorable events and decay behavior

### Events

- define the canonical event type, payload, and narrative consequences

## Anti-Patterns

- hidden randomness without event explanation
- AI deciding actions instead of narrating them
- direct database access inside pure decision logic
- feature flags that alter outcomes without event traceability