# People Before Sect: Playtest #3 Protocol

**Purpose:** Measure whether first-time players understand and care about the founding cast, can connect a response to a canonical consequence, and can find that consequence again without moderator help.

**Status:** Protocol and local variant-account setup prepared; no participant sessions or results are recorded here.

## Local Test Accounts

The regular local runner is not a clean first-session fixture: `scripts/start_local_game.sh` invokes `scripts/seed_local_rich_sect.py`, which reuses a fixed account and adds established identity, history, relationships, and Chronicle content. Do not use that account for this study.

Use the isolated Compose database and the guarded bootstrapper instead. These commands target only `localhost:5433/wuxia`; the bootstrapper refuses any non-local target and any database that already contains users or sects.

```sh
docker compose -p wuxia-playtest -f infra/docker/docker-compose.yml up -d --wait db
DATABASE_URL=postgresql+asyncpg://wuxia:wuxia@localhost:5433/wuxia .venv/bin/alembic upgrade head
.venv/bin/python scripts/prepare_people_before_sect_playtest.py --cast-generation-version 2 --dry-run
.venv/bin/python scripts/prepare_people_before_sect_playtest.py --cast-generation-version 2 --confirm-empty-local-db
```

The bootstrapper's `--cast-generation-version` defaults to the configured new-sect version (currently V2). The reproducible V2 seeds `00000000-0000-0000-0000-000000000001` and `00000000-0000-0000-0000-000000000002` provide an `overlooked_detail` scenario and an `unauthorized_change` comparison respectively. Account creation makes four clean accounts per variant by default (8 total); adjust `--participants-per-variant` to 5 or 6 for 10 or 12 accounts. Generated random credentials are written to the selected credentials file with owner-only permissions; do not paste them into study notes. The completed local preflight created four accounts per variant and verified all eight log in, load the expected five-person cast, and have a persisted opening scene. It also exposed and fixed an auth response persistence race: successful auth mutations now commit their session changes before returning tokens. A separate 390px Chromium smoke session passed login, Arrival, first-situation display, five visible cast names, and no horizontal overflow. Earlier accounts and databases were discarded; newly provisioned participant accounts remain fresh, with no arrival completion or founding responses. The bootstrapper does not start the app or create participant sessions.

For the playable app, run the API and frontend in separate terminals without invoking the seeder:

```sh
APP_ENV=development DEBUG=false SECRET_KEY=test-secret-key-local DATABASE_URL=postgresql+asyncpg://wuxia:wuxia@localhost:5433/wuxia STORY_ISSUES_ENABLED=true AZURE_OPENAI_ENDPOINT=https://example.openai.azure.com AZURE_OPENAI_API_KEY=test AZURE_OPENAI_DEPLOYMENT=test .venv/bin/uvicorn wuxia.main:app --host 0.0.0.0 --port 8000
```

```sh
cd frontend
FASTAPI_INTERNAL_URL=http://127.0.0.1:8000 NEXT_PUBLIC_API_URL=http://127.0.0.1:8000 NEXT_PUBLIC_STORY_ISSUES_ENABLED=true NEXT_PUBLIC_DEMO_MODE=false npm run dev -- --hostname 0.0.0.0 --port 3000
```

Both flags default to off. Enable them together only in the approved validation environment; the API flag controls situation authoring/projection and response writes, while the frontend build flag controls the special response UI. When the frontend flag is off, persisted validation scenes fall back to their legacy founding response options.

This provisions test accounts only. Before each participant, assign one account from the appropriate variant and ensure its game state is fresh; do not share one account across participants without restoring a clean baseline. Do not remove the Compose volume while the study is in progress. No participant has used these accounts yet.

## Study Shape

- Recruit 8-12 participants. Aim for an even split across two persisted founding-cast variants (4-6 participants per variant).
- Prioritize people who have not played this build. Record previous familiarity; do not treat repeated participants as first-time players.
- Assign variants before the session and alternate assignments as practical. Record the actual cast generation version, seed, and visible names; do not assume the seed alone guarantees a distinct experience.
- Run the same tasks and timing rules for both variants. Do not explain the intended conflict, status meanings, or preferred answers before observation is complete.
- Treat results as directional qualitative evidence, not population estimates or retention proof.

## Facilitator Preparation

- Use a clean test account and a usable build. Verify that the selected account has the assigned persisted cast and that the opening response can be submitted.
- Check that the consequence and relationship history are available, including their source-thread links. If a dependency fails, record it and do not silently replace the participant's experience with a mock.
- Prepare a blank capture sheet for each participant. Use a participant code; do not put names, emails, or account credentials in notes.
- If recording audio or video, explain what will be captured, obtain explicit consent, and follow the team's retention policy. Otherwise take anonymized notes only.
- Do not troubleshoot or narrate the interface during timed tasks. If intervention is required, record when and why; mark the task as assisted.

## Opening Script

> Thanks for helping us evaluate an early game build. We are testing the game, not you. Please use it as you normally would and say aloud what you are trying to understand. I may stay quiet while you explore. You can stop at any time. I will not explain what a screen or choice is supposed to mean until we finish the tasks.

Ask separately for consent before any audio/video recording. Do not ask participants to agree with a product hypothesis.

## Session Tasks

### First Five Minutes

1. Start timing when the first usable game screen is visible. Do not count account creation or technical setup.
2. Say: “Please explore this as you normally would. Tell me what you are trying to understand.” Do not direct the participant to a character or feature.
3. Record time to first choice, whether the participant identifies a person and conflict without help, and any points where they stop, reread, or ask what to do.
4. After five minutes, ask these questions verbatim, without offering choices or corrections:
   - “Who do you remember, and what detail made them distinct?”
   - “What conflict did you see, and what did each person want?”
   - “What changed because of your choice?”
   - “What do you think happens next?”

### Consequence and Return Visit

1. After the participant commits a response, start the consequence timer when the resulting screen is usable. Do not point to status, relationship, or source links.
2. Say: “Imagine you have come back after some time away. Find out what changed and where you would look to understand why.”
3. Stop the timer when the participant accurately names a person-specific change and identifies its source or a useful next action. Cap at 60 seconds; record `>60s` if not reached.
4. Record voluntary navigation to a person dossier, story thread, or Chronicle separately from navigation prompted by the task.

### After Thirty Minutes

Ask, without suggesting names or answers:

- “Who do you care about, distrust, or want to help?”
- “Which relationship changed, and where can you see the evidence?”
- “Did the game feel more like relating to people or managing a sect? What caused that?”
- “Would you return to see a specific thing happen? What is it?”

Record the participant's words as closely as possible. Do not convert a vague positive reaction into a named-person attachment.

## Capture Sheet

Copy one sheet per participant. Store only anonymized notes.

```text
Participant code:
Variant label / cast generation version:
Persisted cast seed (internal test metadata only):
Visible cast names:
Prior familiarity: none / watched / played previous build / other
Device and viewport:
Facilitator intervention (if any):

First usable screen time:
First choice time:
First choice reached within 60s: yes / no
Person recalled without prompting:
Distinguishing detail (quote or close paraphrase):
Conflict and each person's want (quote or close paraphrase):
Choice -> consequence explanation (quote or close paraphrase):
Expected next event/question (quote or close paraphrase):

Return-visit task start:
Person-specific change correctly named:
Source or next action correctly identified:
Elapsed seconds (or >60s):
Completed within 60s without help: yes / no
Voluntary dossier/thread/Chronicle visits before task prompt:
Voluntary consequence revisit:
Status mistaken for a canonical/authored fact: yes / no; evidence:

30-minute attachment answer (named person + reason):
Relationship evidence answer:
Relating vs managing answer (quote):
Would return for (specific person/event, or none):
Observed hesitation, rereading, or confusion with timestamps:
Build/API/test-data issue that affected the session:
Facilitator notes:
```

## Scoring Rules

Use binary scoring for the directional thresholds; preserve the quote next to every score.

- **Distinct person:** names one cast member and a detail actually shown in the build (behavior, stake, or action).
- **People-centered conflict:** describes what at least two people wanted or disagreed about, not merely the sect's task.
- **Causal consequence:** describes a supported change and connects it to the participant's preceding response. A matching event/source link is evidence; a generic “things improved” is not.
- **Next pressure:** identifies a specific unresolved question or plausible next event grounded in the visible record.
- **Source found:** reaches the source event/thread or correctly identifies a useful next action within 60 seconds, without facilitator help.
- **Fact/status confusion:** marks yes only when the participant treats a presentation label or unsupported inference as a canonical fact; record the exact wording and screen.
- **Attachment intent:** counts only when the participant names a person or relationship and gives a concrete reason they would return. This is intent, not retention.

Exclude sessions materially disrupted by outages from comprehension denominators, but report the exclusion and technical failure. Keep assisted sessions in the raw sheet and report them separately; they do not count as unprompted successes.

## Decision Gate

For each variant and for the combined sample, report numerator/denominator and raw counts alongside percentages. Do not claim statistical significance from this sample.

- At least 80% name a person and a distinguishing detail.
- At least 70% describe a people-centered conflict and accurately explain a choice-linked change.
- At least 60% identify a specific next question and express concrete return intent for a named person or relationship.
- At least 80% of eligible first-time and returning participants find the person-specific change plus source/next action within 60 seconds without help.
- No participant mistakes a noncanonical status projection for an authored or canonical fact.

If any comprehension target misses, identify the exact failed screen or transition from observed evidence and revise that slice before adding scenarios. Report variant differences descriptively; do not choose a “winner” from small percentage differences alone. Track actual cohort return separately from stated intent.

## Results Summary Template

Complete after sessions; leave blank until evidence exists.

```text
Dates / build:
Participants enrolled:                 Eligible / excluded:
Variant A participant count:            Variant B participant count:

Measure                              A count / n       B count / n       Overall count / n
Distinct person + detail              ___ / ___         ___ / ___         ___ / ___
People-centered conflict              ___ / ___         ___ / ___         ___ / ___
Causal consequence explained          ___ / ___         ___ / ___         ___ / ___
Specific next question                ___ / ___         ___ / ___         ___ / ___
Concrete named-person return intent   ___ / ___         ___ / ___         ___ / ___
Change + source within 60 seconds     ___ / ___         ___ / ___         ___ / ___
Status/fact confusion                 ___ / ___         ___ / ___         ___ / ___

Median and slowest return-task time by variant:
Most common observed confusion:
Evidence-backed change to make next:
Technical exclusions and reasons:
Actual return behavior follow-up date / result:
```

## Living Chronicle Phase 1 Follow-Up Addendum

**Status:** Research protocol prepared on 2026-11-04; participant sessions, baseline measurements, and next-day follow-up have not been run. This addendum applies to the proposed Living Chronicle Phase 1 choice-and-continuation slice. It does not revise or reinterpret historical Playtest #3 results above.

### Sample And Comparison

- Recruit 5-10 moderated participants for usability discovery. Prefer people new to the current build; record familiarity and report eligible counts. This sample is not statistical proof of retention or a retention-lift estimate.
- Test one frozen scenario fixture and build. Do not compare cast variants unless the exact situations, tasks, and evidence are demonstrably equivalent; report variant observations descriptively, not as a winner.
- Compare with prior experience only using an equivalent task and neutral prompt. If no comparable prior observation exists, mark baseline unavailable instead of inventing a percentage.
- Ask the next-day recall prompt roughly 20-30 hours later. This is a research follow-up interval, not an in-game wait, action cooldown, or content gate.

### Primary Phase 1 Gates

Report numerator, denominator, raw count, and percentage for each measure. A participant counts only when the full definition is met without moderator help.

| Measure | Target | Definition |
| --- | --- | --- |
| Person and supported change | At least 80% within 60 seconds | Names the affected person and the supported change shown in the committed record |
| Choice and consequence | At least 80% | Distinguishes the committed response from the unchosen alternative and names the observed consequence |
| Next-day recall | At least 70% of eligible follow-ups | Recalls one person and a specific encounter, not just the feature or sect |

Outages that prevent a usable task are excluded from comprehension denominators but counted and explained. Assisted sessions remain in the raw notes and do not count as unprompted success. Missing follow-ups are reported separately and never silently removed from the enrolled count. These small-sample percentages guide iteration; do not claim statistical significance, D1 retention uplift, or causality from them.

### Neutral Tasks And Guardrails

Use the existing opening script, consent, anonymized participant codes, and facilitator-intervention recording above. Once the scenario is frozen, ask participants to explore without directing them to a character or response. After the response, ask them to explain what changed and what they think happens next. At the next-day follow-up, ask what person or encounter they remember before showing the game again.

Keep conflict comprehension, next-pressure comprehension, source navigation, time to first choice, concrete return intent, status/fact confusion, and observed friction as secondary diagnostics. Record exact language for invented motives, “nothing I did mattered,” or any presentation label mistaken for canonical fact. Any such material misunderstanding requires qualitative review even if primary thresholds pass.

Clicks, opens, and clarity self-reports are diagnostic only. Do not feed them into story ranking or treat them as attachment. Do not collect credentials, account names, or Chronicle prose in telemetry; study notes stay anonymized in the approved restricted location.

**Freeze condition:** Do not recruit until Product/Narrative approves one persisted scenario fixture, two legitimate response contracts, what remains unresolved, and the explicit source-backed closure predicate. Sprint 0's 2026-11-04 audit has not met this condition.