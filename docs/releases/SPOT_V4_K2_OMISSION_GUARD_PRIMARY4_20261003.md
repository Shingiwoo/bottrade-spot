# Spot V4 — K2 Omission Guard + Primary Four Selector

Status: **IMPLEMENTED IN SOURCE / PREDEPLOY VALIDATED**  
Date: **2026-10-03**

## Scope

K2 consumes the K1 candidate reconciliation union and adds presentation-only
shortlist semantics.

```text
TARGET_SLOTS = 4
PADDING_WEAK_CANDIDATES = NO
OMISSION_GUARD = ACTIVE
NEW_TRADE_SCORE = NO
```

Eligible presentation states are:

```text
PRIORITY_NOW
NEAR_ENTRY
REENTRY_WATCH
qualified WATCH_BUILDING
```

The selector excludes invalid, extended/chase, stale/superseded and history-only
rows from Primary-4. Market-mover-only WATCH rows cannot fill a slot without an
exact current opportunity and current Canonical Plan context.

Ordering is deterministic semantic lexicographic ordering, not a confidence or
trade score:

```text
disposition
→ current READY
→ Fast Strength presence
→ Fresh Rotation presence
→ Pure BS presence
→ Early Evidence presence
→ source ranks as tie-breakers
→ symbol/opportunity stable tie-break
```

Every protected candidate not selected receives an explicit
`exclusion_reason`. Qualified candidates beyond capacity receive
`EXCLUDED_PRIMARY4_CAPACITY`.

When fewer than four candidates qualify, remaining slots are emitted as:

```text
state = EMPTY
reason = NO_QUALIFIED_CURRENT_CANDIDATE
```

No weak candidate is promoted merely to fill a visual slot.

## Deterministic regression

The frozen ONE/SAND/GLMR/AI fixture proves:

```text
ONE  = CURRENTLY_INVALID        → excluded
SAND = CAPTURED_BUT_EXTENDED    → excluded
GLMR = REENTRY_WATCH            → selected
AI   = HISTORY_ONLY             → excluded

selected = 1
empty slots = 3
```

## Live-data predeploy validation

Read-only execution against current VPS data:

```text
protected rows = 88
target slots = 4
selected = 4
omitted without reason = 0

#1 GUNUSDT  NEAR_ENTRY
#2 EDUUSDT  NEAR_ENTRY
#3 BICOUSDT NEAR_ENTRY
#4 GTCUSDT  NEAR_ENTRY
```

Current reconciliation examples during the validation snapshot:

```text
ONEUSDT  CAPTURED_BUT_EXTENDED → excluded
SANDUSDT NEAR_ENTRY            → capacity exclusion at this snapshot
GLMRUSDT CAPTURED_BUT_EXTENDED → excluded
AIUSDT   WATCH_BUILDING market-mover-only → excluded
```

These live states are dynamic and are not used as frozen test expectations.

## Validation

```text
PY_COMPILE = PASS
K1 + K2 ASSERT TESTS = 10/10 PASS
ONE/SAND/GLMR/AI REGRESSION = PASS
OMITTED_WITHOUT_REASON = 0
PRIMARY4_SLOTS = 4
NEW_SCORE = NO
```

## Safety

```text
DECISION_AUTHORITY = NONE
EXECUTION_EFFECT = NONE
CANONICAL_READY_MUTATION = NO
PAPER_MUTATION = NO
TELEGRAM_MUTATION = NO
BE_MUTATION = NO
NEW_SCHEDULER = NO
NEW_MARKET_FETCH = NO
```

K2 only changes the Web presentation read model. K3 owns Live UI rendering and
window-aware grouping.
