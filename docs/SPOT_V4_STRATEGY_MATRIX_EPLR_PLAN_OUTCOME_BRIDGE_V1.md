# Spot V4 — Strategy Matrix Exact EPLR Plan–Outcome Bridge V1

Status: **COMPLETE / EXACT EPLR BRIDGE PASS / PARTIAL 24H HORIZON / NO PROMOTION**

Date: 2026-09-20

Base Git:

```text
main@299f5a4f8226aa1fa5a461a6c99241071b4b7158
```

## Purpose

P2 V3.2 proved that Strategy Matrix planner plans cannot be scored from the
Early Entry detection-movement outcome:

```text
P3/P4 planner identities = EPLR-*
legacy planner outcomes  = EPL-*

exact EPLR lifecycle join = 0 / 37
```

Therefore:

```text
detection movement != frozen planner trade-plan outcome
```

V1 freezes an exact `EPLR-*` lifecycle contract before any market outcome is
opened.

## Frozen plan identity

Source is the outcome-free P2 V3.1 fixture:

```text
dataset SHA =
21258bccf31bbcf079bec7edd07302f628b67ea24b3f51e8af6e8db7c02770ee

fixture SHA =
064c3f6b8e0d6292a2392988424eb828401fb5f1a9a693b4440ddc6437f631b8
```

Every V3.1 planner row is verified against the exact persisted planner artifact
named by V3.1:

```text
planner rows                 = 37
planner_file_sha256 parity   = 37 / 37
plan_sha256 parity           = 37 / 37
unique EPLR identity         = 37 / 37
```

Frozen entry types:

```text
CURRENT_PRICE     = 19
PENDING_PULLBACK  = 8
PENDING_RETEST    = 10
```

Frozen lanes:

```text
FAST    = 19
MEDIUM  = 14
SWING   = 4
```

## Planner-admissible cohort

An exact-plan outcome can be recorded for all 37 as research diagnostic
evidence, but an outcome must not retroactively make a blocked planner
executable.

The planner-admissible cohort is frozen to:

```text
entry_plan_state = WAITING_FOR_FILL
evidence_missing = []
p4_reviewable    = true
route_state      = P4_SHADOW_INTAKE_REVIEWABLE
full_plan_integrity_pass = true
```

Result before outcomes:

```text
planner-admissible = 10
diagnostic-only    = 27

EVIDENCE_MISSING  = 26
WAITING_FOR_FILL  = 11
```

One `WAITING_FOR_FILL` row is not planner-admissible because the SWING timing
evidence remains incomplete. It is not silently accepted.

## Frozen settlement contract

Observation horizon:

```text
interval = closed Binance Spot 5M
horizon  = 24 hours from plan_frozen_at
bars     = open_time strictly after plan_frozen_at
```

The 24h window is an evidence horizon, not a universal trade timeout and not a
claim that SWING must finish within 24h.

Entry authority remains the frozen EPLR plan:

```text
CURRENT_PRICE:
  first post-plan observation at/below frozen ceiling

PENDING_PULLBACK:
  first post-plan touch of frozen entry reference

PENDING_RETEST:
  first post-plan retest/touch of frozen entry reference
```

Lifecycle rules are frozen before outcome:

```text
invalidation before pending fill
  -> INVALIDATED_UNFILLED

entry + invalidation in same 5M bar
  -> AMBIGUOUS_ENTRY_INVALIDATION_SAME_BAR

fill bar
  -> never used as TP/SL/MFE/MAE evidence

after fill:
  TP1 and stop same 5M bar
    -> AMBIGUOUS_TP1_STOP_SAME_BAR

  stop first
    -> STOP_FIRST

  TP1 first
    -> TP1_FIRST
```

Entry, invalidation and targets are always the frozen `EPLR-*` levels.

```text
TARGET_RECOMPUTE_FROM_FILL = NO
STALE_DETECTION_TARGET     = NO
LEGACY_EPL_OUTCOME_REUSE   = NO
```

When a 24h horizon completes without fill:

```text
NO_FILL_HORIZON
```

This is not counted as a trade loss.

When a filled plan remains non-terminal at 24h:

```text
FILLED_HORIZON
```

This also remains non-decisive. In particular, a SWING nonterminal at 24h is
not relabeled as failure.

For still-open horizons, current lifecycle evidence is stored as
`NO_FILL_YET` or `WINDOW_OPEN` and remains non-final.

## Success criterion for Track C

Track C does **not** have a win-rate promotion gate.

Its acceptance is data-integrity oriented:

```text
37 / 37 exact EPLR identity coverage
no EPL namespace substitution
frozen plan levels preserved
correct unfilled/fill ordering
same-bar ambiguity retained
planner-admissible cohort separated from blocked diagnostics
no outcome feedback into plan selection
```

Win rate, PF or expectancy must not be inferred from the 27 blocked plans or
from still-open horizons.

## Preregistration artifact

```text
research/fixtures/
spot_v4_strategy_matrix_eplr_plan_outcome_bridge_v1_preregister.json

semantic SHA =
dea3dcf10b56c6e3c8b4bfa596a9844c961a3b3fb9529514dd497a9fe982e0f8

file SHA =
b88e2924c48dbe71ff49c79f7aec805fec1faf6ce2c3b73ba1fb8223f9c8c1e9
```

Pre-outcome tests:

```text
6 / 6 PASS
git diff --check = PASS
```

## Safety

```text
AUTHORITY               = RESEARCH_ONLY
OUTCOME_SOURCE_READ     = NO
MARKET_OUTCOME_READ     = NO
SELECTION_USES_OUTCOME  = NO
RUNTIME_MUTATION        = NO
READY_MUTATION          = NO
TELEGRAM_MUTATION       = NO
PAPER_EXECUTION_MUTATION= NO
BE_MUTATION             = NO
LIVE_ORDER_CHANGE       = NO
NEW_SHADOW              = NO
```

The next legal operation is settlement of this exact frozen EPLR manifest
against bounded public 5M market data.


## Frozen settlement result

The preregistration above was committed first:

```text
38a7b161954b22451e9a21182acc30238930e0a8
```

Only afterward was public Binance Spot 5M settlement opened once at:

```text
observed_at = 2026-09-20T04:56:18Z
```

Exact bridge integrity:

```text
EPLR identity coverage        = 37 / 37
market fetch errors           = 0
legacy EPL outcome reuse      = NO
detection movement reuse      = NO
frozen target recompute       = NO
```

Horizon maturity at the frozen observation:

```text
24h complete = 26
24h open     = 11
```

### All 37 frozen plans

These numbers include blocked and non-reviewable plans and therefore are
diagnostic, not planner performance:

```text
TP1_FIRST                         = 10
STOP_FIRST                        = 17
AMBIGUOUS_ENTRY_INVALIDATION      = 1
NO_FILL_HORIZON                   = 6
FILLED_HORIZON                    = 1
WINDOW_OPEN                       = 2

decisive                          = 27
TP1_FIRST / decisive              = 37.037037%
```

The 37-plan percentage must not be presented as Strategy Matrix win rate
because 27 plans were not planner-admissible at freeze time.

### Planner-admissible cohort

Only the 10 pre-outcome `P4_SHADOW_INTAKE_REVIEWABLE` plans are the
planner-admissible cohort:

```text
rows                               = 10
filled                             = 9
TP1_FIRST                          = 4
STOP_FIRST                         = 5
AMBIGUOUS_ENTRY_INVALIDATION       = 1
decisive                           = 9
TP1_FIRST / decisive               = 44.444444%

24h complete                       = 7
24h open                           = 3
```

The three still-young plans are not automatically unresolved:

- one already reached `TP1_FIRST`;
- one already reached `STOP_FIRST`;
- one hit entry and invalidation in the same closed 5M bar and remains
  `AMBIGUOUS_ENTRY_INVALIDATION_SAME_BAR`.

No post-outcome rule was added to resolve the ambiguity.

### Lane/cell diagnostics

Across all 37 frozen plans:

```text
FAST_MOMENTUM
  7 TP1 / 11 STOP
  decisive TP1 rate = 38.888889%

MEDIUM_MOMENTUM
  1 TP1 / 3 STOP
  decisive TP1 rate = 25.000000%

MEDIUM_TREND_FOLLOWING
  2 TP1 / 3 STOP
  decisive TP1 rate = 40.000000%

SWING_MOMENTUM
  decisive = 0
  NO_FILL_HORIZON = 3
  WINDOW_OPEN = 1
```

These cell summaries include diagnostic-only plans and are not promotion
scores. In particular, the 24h SWING non-fill/open states are not classified
as losses.

### Diagnostic-only rows

The 27 plans frozen as blocked/non-reviewable still produced market-path
evidence:

```text
TP1_FIRST = 6
STOP_FIRST = 12
other/nonterminal = 9
```

This evidence does not rehabilitate those plans. A favorable later path cannot
erase `EVIDENCE_MISSING`, room/risk blockers, or missing timing evidence that
existed when the plan was frozen.

## Track C verdict

The namespace/identity defect identified by V3.2 is now closed at the research
evidence layer:

```text
BEFORE
  EPLR planner rows = 37
  exact EPLR outcomes = 0

NOW
  exact EPLR lifecycle coverage = 37 / 37
```

This bridge result does not authorize a strategy change. The admissible cohort
is only 10 rows / 9 decisive outcomes and its observed TP1-first rate is
44.44%, so no production conclusion is drawn.

```text
TRACK_C_STATUS             = COMPLETE_EXACT_BRIDGE_PASS
24H_HORIZON_STATUS         = PARTIAL_26_COMPLETE_11_OPEN
PLANNER_ADMISSIBLE_ROWS    = 10
PLANNER_ADMISSIBLE_DECISIVE= 9
PRODUCTION_PROMOTION       = NO
RUNTIME_MUTATION           = NO
RUNTIME_DEPLOY             = NO
NEW_SHADOW                 = NO
```

The already-frozen score may be revisited later only to mature the 11 open
horizons under the same policy. It must not be retuned.

## Score artifact

```text
research/fixtures/
spot_v4_strategy_matrix_eplr_plan_outcome_bridge_v1_score.json

semantic SHA =
4996e33294fcd573fbb548d5bc94d178d4f7825ba32c4fdec889ddc4d92da160

file SHA =
fb20b4133c31d929cc6b18904923e4067605aaf2a501e19194a3f75463c37f64
```
