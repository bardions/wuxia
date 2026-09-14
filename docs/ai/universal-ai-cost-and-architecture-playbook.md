# Universal AI Engineering & Token Optimization Standard (Vortex-Aligned)

## Purpose

Define a vendor-neutral architecture, governance, reliability, and cost-control standard for AI-powered systems while minimizing prompt, operational, and infrastructure costs.

This standard is intentionally generic and can be applied across product, platform, and enterprise teams without tying the guidance to a specific application domain.

---

## 1. Core Engineering Laws

The following laws define the default operating model for AI-enabled systems:

```text
┌──────────────────────────────────────────────┐
│ LAW 1: DETERMINISTIC SYSTEMS OWN TRUTH      │
│ LAW 2: AI GENERATES DERIVED CONTENT ONLY     │
│ LAW 3: GENERATE ONCE, READ MANY (GORM)      │
│ LAW 4: BATCH BEFORE SYNTHESIS                │
│ LAW 5: EVERY AI CALL MUST HAVE A FALLBACK   │
└──────────────────────────────────────────────┘
```

### Allowed AI responsibilities

- Summarization
- Classification
- Translation
- Content synthesis
- Sentiment extraction
- Explanation

### Forbidden AI responsibilities

- Authentication
- Authorization
- Billing
- Transactions
- State transitions
- Security decisions
- Regulatory compliance decisions
- Database mutations

---

## 2. Layer Architecture

### Layer responsibilities

| Layer | Purpose | AI allowed |
| --- | --- | --- |
| System of Record | Data and identity | No |
| Business Engine | Rules and workflows | No |
| Context Assembly | Ranking and compression | No |
| AI Adapter | Generation layer | Yes |
| Fallback Layer | Deterministic output | No |

### Architectural rule

All model providers must be abstracted behind a single adapter boundary.

```text
Allowed:
Application
└─ AI Adapter
   └─ Provider

Forbidden:
Controller → Provider
Service → Provider
Repository → Provider
```

This keeps AI concerns isolated from application logic, makes testing easier, and reduces vendor lock-in.

---

## 3. Context Compression Standard

The largest source of AI waste is:

```text
Prompt Size × Frequency
```

### Goal

1. Reduce tokens before retrieval.
2. Reduce retrieval before generation.
3. Reduce generation before storage.

### Context Pipeline 
![alt text](image-1.png)
### Compression rules

#### Rule 1: replace verbose JSON with compact strings

Before:

```json
{
  "eventType": "Error",
  "priority": "High",
  "timestamp": "2026-09-11T10:00:00Z"
}
```

After:

```text
10:00|ERROR|P1|Payment Timeout
```

#### Rule 2: remove repeated metadata

Do not send repeated fields such as:

```text
tenant_id
environment
request_id
timestamp
```

unless the generation task explicitly requires them.

#### Rule 3: use compact identifiers

Prefer:

```text
P1>P2>P3
AuthSvc
PaySvc
OrderSvc
```

over long narrative descriptions.

---

## 4. Dense Prompt Standard

### Static block

Use a compact, cache-friendly prompt skeleton:

```text
Role: {ROLE}

Task:
Generate {OUTPUT_TYPE}
using only supplied facts.

Rules:
- Do not invent information.
- Preserve identifiers.
- Keep brevity.
- Return content only.
```

### Dynamic block

```text
Scope: {SCOPE}

Facts:
[1] 10:00|P1|OrderSvc|Payment timeout
[2] 10:15|P2|OrderSvc|Recovered
[3] 10:30|P3|Billing|Retry success
```

### Output constraints

Use the smallest sufficient response size:

- 3 paragraphs maximum
- or 8 bullets maximum
- or 250 tokens maximum

Whichever is smaller.

---

## 5. Context Budget Policy

Before each model invocation:

```text
MAX_FACTS = 15
MAX_CHARS = 2000
MAX_OUTPUT = 250 TOKENS
```

If the budget is exceeded:

```text
Discard
  ↓
Rank
  ↓
Compress
  ↓
Generate
```

Never increase context first. Compress first.

---

## 6. Structured Retrieval Standard

### Priority formula

```text
Score = (100 × Priority) + TypeWeight + RelationWeight + FrequencyWeight
```

### Retrieval order

```text
Filter
  ↓
Rank
  ↓
Pack
  ↓
Generate
```

Never do this:

```text
Retrieve Everything
  ↓
Generate
```

This pattern creates token waste, latency spikes, and noisier outputs.

---

## 7. Cost Optimization Rules

### Rule 1: cache identical requests

```text
HASH = Facts + TemplateVersion + Locale + ModelProfile
```

### Rule 2: cap outputs aggressively

```text
Expected Output
  ↓
Token Limit
```

No uncapped generations.

### Rule 3: route by complexity

```text
Simple → Small Model
Medium → Standard Model
Complex → Advanced Model
```

### Rule 4: batch events

Avoid:

```text
10 events = 10 generations
```

Prefer:

```text
10 events = 1 generation
```

### Rule 5: generate asynchronously

Avoid synchronous UI-generation paths. Prefer:

```text
Event
  ↓
Queue
  ↓
Generation
  ↓
Storage
  ↓
Read
```

---

## 8. Reliability Standard
![alt text](image.png)

### Mandatory failure handling

Fallback on:

- Timeout
- Rate limit
- Network failure
- Provider error
- Validation failure

### Reliability rule

```text
AI Failure MUST NOT become user failure.
```

This means the system must degrade gracefully, surface clear fallback behavior, and preserve the user experience even when the model layer fails.

---

## 9. Telemetry Standard

Every AI invocation must record:

- Model
- Latency
- Input tokens
- Output tokens
- Cost
- Cache hit
- Fallback used
- Retry count

This telemetry is not optional. It is required for usage control, cost review, and reliability diagnosis.

---

## 10. Architecture Review Gate

Every design should be reviewed against the following criteria:

### Design

- Deterministic-first evaluated
- Single AI boundary implemented
- Asynchronous generation used
- Storage persistence implemented

### Token efficiency

- Dense facts used
- Context budget enforced
- Output cap enforced
- Compression performed before generation

### Reliability

- Fallback implemented
- Timeout enforced
- Retry policy defined
- Telemetry collected

### FinOps

- Caching enabled
- Request deduplication implemented
- Cost modeled
- Complexity-based routing implemented

---
