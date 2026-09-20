# Spot V4 — Exact EPLR Failure Attribution V1

Status: **COMPLETE / PARTIAL 48H MATURITY / ONE EXECUTION-REPAIR CANDIDATE / NO PROMOTION**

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


## Frozen result

The preregistration and scorer were frozen before opening post-stop market
evidence:

```text
PREREG_COMMIT = 29e1329e84c7028ed8c9ffdeb78221e65f00c8d9
SCORER_COMMIT  = 738b9d537755736acf988bd4fdfe88ed7b99f2f2

OBSERVED_AT = 2026-09-20T05:13:57Z
```

Frozen result:

```text
planner-admissible rows              = 10

KEEP_RC1_WINNER_PATH                 = 4
REPAIR_LATE_OR_TIGHT_EXECUTION       = 1
UNRESOLVED_DIRECTION_OR_EXECUTION    = 4
AMBIGUOUS_NO_DECISION                = 1

STOP_FIRST                           = 5
STOP recovered original TP1          = 1
STOP complete 48h windows             = 0
DIRECTION_FAILURE_CANDIDATE           = 0
PRODUCTION_PROMOTION                  = NO
```

### Confirmed repair candidate: SKLUSDT

`SKLUSDT` / `FAST_MOMENTUM` is the only current exact-plan row satisfying the
already-frozen repair rule:

```text
Track C lifecycle      = STOP_FIRST
original frozen TP1    = reached after stop
stop -> original TP1   = 975 minutes
post-stop MFE          = +39.950372% from frozen EPLR entry reference
classification         = REPAIR_LATE_OR_TIGHT_EXECUTION
```

Its frozen pre-outcome descriptors include:

```text
checkpoint_price                 = 0.00352
detection_executable_fill_price  = 0.00374
frozen EPLR entry reference      = 0.00403
checkpoint -> detection move     = +6.25%
EMA13 hold closed 15M / 5M       = 2 / 4
higher_low_5m_proxy              = true
observer_detection_age_min       = 8.968790
matrix matches                   = FAST_MOMENTUM, MEDIUM_MOMENTUM
```

These descriptors are **not** a promoted rule. The result establishes only
that SKL belongs in the entry/invalidation-geometry repair cohort; it does not
prove which single feature caused the failure.

### Remaining STOP rows

At the frozen observation time none of the five STOP rows had a complete
48-hour post-stop window.

```text
FETUSDT  post-stop MFE = +1.192564%  -> UNRESOLVED
FTTUSDT  post-stop MFE = +1.775081%  -> UNRESOLVED
ZENUSDT  post-stop MFE = +1.034186%  -> UNRESOLVED
SKLUSDT  original TP1 recovered      -> REPAIR candidate
SUSDT    post-stop MFE = +0.931770%  -> UNRESOLVED
```

The unresolved rows cannot be upgraded to direction failures before their
existing 48-hour windows complete.

### Early Setup V1.1 remains independent

The runtime precheck still showed zero clean post-cutover V1.1 registrations.
No V1.1 historical backfill was performed and no Track C row was relabeled as
V1.1 forward evidence.

Therefore:

```text
TRACK_D_PROFILE_CLASSIFIER_CREATED = NO
EARLY_SETUP_V1_1_BACKFILL          = NO
DIRECTION_FAILURE_PROMOTION        = NO
ENTRY_POLICY_CHANGE                = NO
INVALIDATION_POLICY_CHANGE         = NO
```

## Evidence artifacts

```text
preregister dataset SHA =
222bd67d91ed708a720e771969f75c5a4c8eecbf87cd5be55a06e46ba8058d61

preregister file SHA =
4846621744d6ce43d721ff52b81c89f44155449bcbc8f72252901cffea261ddd

score dataset SHA =
fcc35aa66c3d5067fa1993904f5428ce2c9a04ea96cb52c26f1d311837d59dcd

score file SHA =
d242409a94a98e4f675017e6637275bc32c9ea78407d16e90b995fd4e62bb6ac
```

## Track D boundary

```text
TRACK_D_STATUS = COMPLETE_PARTIAL_48H_MATURITY
CONFIRMED_EXECUTION_REPAIR_CANDIDATES = 1
UNRESOLVED_STOP_ROWS = 4
DIRECTION_FAILURE_CANDIDATES = 0
PRODUCTION_REPAIR = NO
RUNTIME_DEPLOY = NO
NEW_SHADOW = NO
```

The next legal maturity operation is to re-evaluate the four unresolved STOP
rows after their already-frozen 48-hour windows finish, using the same policy
and no threshold changes. That future maturity operation is separate from this
completed Track D implementation.
