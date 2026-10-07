# Spot V4 — Global Taxonomy V2 — T8 Historical Sector Replay — 2026-10-07

Status: **SOURCE T8 PASS / REAL 278-DAY REPLAY PASS / DETERMINISTIC / EXHAUSTIVE FALSE**

## Purpose

T8 replays Capital Rotation sector metrics with the audited Global Taxonomy V2 primary taxonomy while preserving historical market-data causality.

T8 does **not** claim that the October 2026 taxonomy was known in January 2026. The taxonomy is frozen once for the replay and applied retrospectively to symbols that were actually active at each historical snapshot.

## Semantics

```text
MARKET DATA
snapshot T
→ only candles closed at/before T
→ active_at_snapshot derived from historical data
→ future_outcome_read = FALSE

TAXONOMY
T6 canonical primary-only taxonomy
→ freeze taxonomy version + SHA256
→ filter members to active symbols at T
→ PRIMARY membership only
→ SECONDARY = context only
→ explicit exclusions removed from breadth
→ BTC external anchor excluded from sector breadth

TAXONOMY_APPLICATION_MODE
= FROZEN_RETROSPECTIVE_CANONICAL_PRIMARY_ONLY

TAXONOMY_POINT_IN_TIME_CLAIMED
= FALSE
```

This distinction prevents a false historical-validity claim because canonical row `valid_from` currently reflects the October 2026 taxonomy snapshot.

## Data gate

Before broad replay, T8 audits existing canonical history manifests for:

```text
1D
1H
```

For every requested symbol it checks:

- manifest exists;
- interval is correct;
- partitions are structurally valid;
- row count matches first/last candle span;
- no gap between adjacent partitions;
- no overlap between adjacent partitions;
- referenced normalized partition file exists.

Missing history before a symbol's first available/listing candle is **not** treated as a gap.

T8 does not download everything again. A real gap must be handled by differential backfill outside this audit.

## Historical denominator

At every snapshot T:

```text
historically active current-universe symbols
→ explicit exclusions removed
→ active anchor-only symbols removed
→ frozen PRIMARY membership filtered to active symbols
→ sector denominator
```

Required invariants:

```text
PRIMARY_DOUBLE_COUNT = 0
SECONDARY_USED_IN_BREADTH = FALSE
EXCLUDED_IN_PRIMARY = 0
ANCHOR_IN_PRIMARY = 0
HISTORICAL_UNCLASSIFIED = 0
```

The existing Capital Rotation sector-map engine then computes breadth, leader density, RS and sector state from the causal historical memory snapshot.

## Determinism

Each day emits a stable SHA256 over sector metrics. Re-running the same frozen taxonomy and same market history must produce the same fingerprint.

Future candles appended after snapshot T must not alter the fingerprint for T.

## Fixture validation

```text
T8 targeted fixtures = 7 PASS
```

Covered:

- T6 taxonomy hash freeze;
- primary-only membership;
- secondary no-double-count;
- pre-listing symbol exclusion at earlier snapshots;
- explicit exclusion handling;
- future-row invariance;
- deterministic sector-metric fingerprint;
- retrospective-taxonomy disclosure;
- manifest pre-listing semantics;
- real partition-gap detection;
- missing-manifest fail-closed behavior.

Existing Capital Rotation replay regression also remains:

```text
Capital Rotation replay V1 = 3 PASS
```

## Real source preview baseline

Using current source inputs:

```text
T2 = 397 / 397
T3 = 397 / 397
T45 resolved = 405 / 405
T45 classified = 390
T45 excluded = 15

T6 primary members = 390
T6 primary double-count = 0
T6 secondary used in breadth = FALSE
T6 sectors = 20
T6 sectors with primary members = 19
```

## Authority boundary

```text
decision_authority  = NONE
execution_effect    = NONE
taxonomy_exhaustive = FALSE

READY_MUTATION      = NO
PAPER_MUTATION      = NO
TELEGRAM_MUTATION   = NO
BE_MUTATION         = NO
LIVE_ORDER_CHANGE   = NO
NEW_SCHEDULER       = NO
```

## Real replay result

The correct audit denominator is the frozen T1 active universe, not the broader Capital Rotation historical control universe.

```text
FROZEN_T1_ACTIVE_UNIVERSE = 405
BTC_EXTERNAL_RS_ANCHOR    = 1
HISTORY_SERIES_AUDITED    = 406

1D_MANIFESTS              = 406 / 406 PASS
1H_MANIFESTS              = 406 / 406 PASS
PARTITION_GAPS            = 0
MISSING_MANIFESTS         = 0
OVERLAPS                  = 0
MISSING_PARTITION_FILES   = 0

REPLAY_START              = 2026-01-01
REPLAY_END                = 2026-10-05
REPLAY_DAYS               = 278

JAN_01_ACTIVE             = 372
JAN_01_PRIMARY            = 368
OCT_05_ACTIVE             = 405
OCT_05_PRIMARY            = 390

HISTORICAL_UNCLASSIFIED_MAX     = 0
HISTORICAL_MARKET_NO_LOOKAHEAD  = TRUE
FUTURE_OUTCOME_READ_ANY         = FALSE
TAXONOMY_FROZEN_SINGLE_VERSION  = TRUE
TAXONOMY_POINT_IN_TIME_CLAIMED  = FALSE
```

Replay fingerprint:

```text
46f56ee986541c525edcf70dec4c6b8a12fb33a04ce294c59fad15f1521922e3
```

A second full 278-day run produced the exact same fingerprint.

## Validation closure

```text
T8 targeted fixtures                       = 7 PASS
T6 + T7 + Capital Rotation + T8 targeted  = 39 PASS
Full Global Taxonomy + Capital Rotation    = 396 PASS / 1 SKIP
Real 1D/1H manifest audit                  = PASS
Real 278-day replay                        = PASS
Determinism rerun                          = PASS
```

T8 is complete. Next is T9 negative controls.

T8 passing alone still does not set `taxonomy_exhaustive=true`. T10 owns that final gate after T9 passes.
