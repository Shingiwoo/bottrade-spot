# Spot V4 — Strategy Matrix Exact EPLR Plan–Outcome Bridge V1

Status: **PREREGISTERED / MARKET OUTCOME NOT OPENED / RESEARCH-ONLY**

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
