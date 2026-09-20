# Spot V4 — Exact EPLR Failure Attribution V1

Status: **PREREGISTERED / POST-STOP RECOVERY NOT OPENED / RETROSPECTIVE RESEARCH ONLY**

Date: 2026-09-20

## Objective

Track C closed the identity problem by producing exact lifecycle outcomes for
all frozen `EPLR-*` plans. Track D asks a narrower question for the 10 plans
that were already planner-admissible before outcome:

```text
STOP_FIRST
→ was direction wrong?
or
→ did the same frozen TP1 arrive only after stop?
```

This stage does not create an entry/profile classifier.

## Clean forward boundary

Early Setup/Profile Forward V1.1 cut over at:

```text
2026-09-20T04:20:34.880887Z
```

Current V1.1 forward registration count at the Track D precheck was zero.
The latest frozen Track C EPLR plan predates that cutover.

Therefore historical V1.1 backfill is forbidden. Track D uses the already
frozen V3.1 decision-time features only as retrospective descriptors.

## Frozen cohort

Source authority is Track C **preregistration**, not Track C outcome:

```text
planner-admissible rows = 10
exact EPLR identities   = 10
selection_uses_outcome  = NO
```

Frozen causal descriptors include checkpoint/fill displacement, 5M distance
from EMA13, distance from prior 1H/4H high, EMA13 hold counts, 5M HL proxy,
detection age and Strategy Matrix match set.

## Existing forensic contract reused unchanged

The existing Entry Timing Forensic V1 contract is reused:

```text
POST_STOP_LOOKAHEAD_HOURS        = 48
DIRECTION_RECOVERY_FLOOR_PCT     = 2
```

Classification:

```text
TP1_FIRST
→ KEEP_RC1_WINNER_PATH

STOP_FIRST + original frozen EPLR TP1 reached after stop
→ REPAIR_LATE_OR_TIGHT_EXECUTION

STOP_FIRST + TP1 not reached + 48h window incomplete
→ UNRESOLVED_DIRECTION_OR_EXECUTION

STOP_FIRST + window complete + post-stop recovery >= 2%
→ UNRESOLVED_DIRECTION_OR_EXECUTION

STOP_FIRST + window complete + weak/no recovery
→ DIRECTION_FAILURE_CANDIDATE

any unresolved same-bar ambiguity
→ AMBIGUOUS_NO_DECISION
```

A direction failure is therefore impossible to declare early merely because a
stop occurred.

## Safety

```text
AUTHORITY = RETROSPECTIVE_RESEARCH_ONLY
EARLY_SETUP_V1_1_BACKFILL = NO
PROFILE_CLASSIFIER = NO
PRODUCTION_REPAIR = NO
RUNTIME_MUTATION = NO
NEW_SHADOW = NO
READY_MUTATION = NO
TELEGRAM_MUTATION = NO
BE_MUTATION = NO
LIVE_ORDER_CHANGE = NO
```
