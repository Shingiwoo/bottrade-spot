# Spot V4 — Fresh Rotation Room Semantics Regression Fix V1

**Status:** PASS_PRODUCTION  
**Date:** 2026-09-23  
**Release:** `SPOT_V4_FRESH_ROTATION_ROOM_SEMANTICS_FIX_V1`

## Defect

Fresh Rotation V1.2 reintroduced a historical semantic error:

```text
room_to_30d_high < 4% -> Stage-1 hard reject
```

The canonical Spot V4 support/resistance contract had already separated these
concepts:

```text
room distance            = observational
room_distance_hard_gate  = false
S/R hard gate            = INSIDE_ACTIVE_RESISTANCE_ONLY
TP1 minimum              = max(4%, 2R)
```

Therefore the Fresh Rotation rule incorrectly reused the TP1 floor as a
discovery room threshold and could discard breakout/reclaim/continuation
candidates before the strategy pipeline evaluated them.

## Fix

Fresh Rotation now:

- never rejects solely because `room_to_30d_high_pct < 4`;
- treats distance to the prior 30D high as ranking/context only;
- uses continuous room scoring with no 4% threshold;
- emits explicit 30D-high context labels instead of `ROOM_GE_4PCT`;
- exposes `room_distance_hard_gate=false` and
  `room_tp1_semantic_link=false`;
- exposes Stage-1 and 1H-flow pass rates;
- identifies Stage 2 as a capacity-selection/enrichment pool, not a hard gate;
- emits `LOW_COVERAGE` when fewer than requested Top-N candidates survive;
- never relaxes thresholds merely to fill Top-N.

The monitor labels the funnel as:

```text
UNIVERSE
PREFILTER
D1/4H QUALIFIED
1H FLOW POOL
TOP ROTATION
```

and labels room as `Room (obs)`.

## Safety boundaries

```text
Canonical READY mutation   = NO
Paper mutation             = NO
Telegram mutation          = NO
BE mutation                = NO
Live-order change          = NO
Automatic threshold relax  = NO
```

This release changes Fresh Rotation discovery admission only by removing an
incorrect hard rejection. It does not promote Fresh Rotation to READY authority.

## Binance documentation check

Current official Binance Spot documentation was checked before implementation.
Exchange-side filters such as PRICE_FILTER, LOT_SIZE, MIN_NOTIONAL and NOTIONAL
remain BE/execution feasibility concerns. This release does not change order
placement or exchange filter handling.

## Required validation

Before production cutover:

```text
room <4% positive control survives Stage 1
ROOM_GE_4PCT absent
room hard gate absent
refresh scanner blob parity
Python compile
presentation JavaScript syntax
frozen/current scanner dry-run
Unified BS natural-cycle acceptance
BE enabled timers = 0
```

Production exact-SHA and deployment receipt are appended only after acceptance.


## Pre-deploy validation — 2026-09-23

Exact branch sources were staged on the production host without mutating the
active runtime.

```text
PYTHON_COMPILE                  = PASS
ROOM_SEMANTICS_TESTS            = 3/3 PASS
JAVASCRIPT_SYNTAX               = PASS
SCANNER_BLOB                    = db86f95bc72702f8dbd6bd46509c0a80d396d65c
REFRESH_BLOB                    = 3862bfa2678bc4cba18bf0c8e14982cbf705a695
APP_JS_BLOB                     = daea3cbaf13b179a44d44299b8814338f09f6d04
INDEX_HTML_BLOB                 = 5e8863e935bbdbd35d999253f983fad15ea8d545
```

Temporary live-market scanner dry-run:

```text
CANONICAL_UNIVERSE              = 399
PREFILTER                       = 270
D1_4H_QUALIFIED                 = 43
STAGE2_ENRICHMENT_SELECTED      = 43
FLOW_QUALIFIED                  = 19
TOP_N                           = 10
STAGE1_PASS_RATE_PCT            = 15.9259
FLOW_PASS_RATE_PCT              = 44.186
COVERAGE_STATUS                 = NORMAL_COVERAGE
ROOM_DISTANCE_HARD_GATE         = FALSE
ROOM_TP1_SEMANTIC_LINK          = FALSE
SUB4_ROOM_POOL_COUNT            = 3
```

The three live dry-run pool rows below demonstrate that sub-4% distance to the
prior 30D high no longer causes Stage-1 rejection:

```text
PARTIUSDT   room=2.6923%
LUNCUSDT    room=1.9417%
UUSDT       room=0.0900%
```

This is discovery evidence only; it does not imply those symbols are Canonical
READY or recommended entries.


## Production core activation — 2026-09-23

Implementation PR #245 was squash-merged and the exact source was deployed to
the active Spot runtime.

```text
DEPLOY_SHA                       = c2d2af434ec93c8e8fcf809c988e1329282077fc
SCANNER_BLOB                     = db86f95bc72702f8dbd6bd46509c0a80d396d65c
REFRESH_BLOB                     = 3862bfa2678bc4cba18bf0c8e14982cbf705a695
RUNTIME_BLOB_PARITY              = 2/2 PASS
NATURAL_UNIFIED_BS_CYCLE         = PASS
UNIFIED_BS_EXIT                  = 0

PRODUCTION_SCHEMA_VERSION        = 1.2.0
PRODUCTION_UNIVERSE              = 397
PRODUCTION_PREFILTER             = 268
PRODUCTION_D1_4H_QUALIFIED       = 42
PRODUCTION_FLOW_QUALIFIED        = 19
PRODUCTION_TOP_N                 = 10
PRODUCTION_STAGE1_PASS_RATE_PCT  = 15.6716
PRODUCTION_FLOW_PASS_RATE_PCT    = 45.2381
PRODUCTION_COVERAGE_STATUS       = NORMAL_COVERAGE

ROOM_DISTANCE_POLICY             = OBSERVATIONAL_RANKING_ONLY
ROOM_DISTANCE_HARD_GATE          = FALSE
ROOM_TP1_SEMANTIC_LINK           = FALSE
LOW_COVERAGE_THRESHOLD_RELAXATION= FALSE
PRODUCTION_SUB4_ROOM_POOL_COUNT  = 3

CANONICAL_READY_COUNT            = 4
PHASE10C_ELIGIBLE_COHORT         = 82
PHASE10C_CONVERTED_READY         = 0
PHASE10C_AUTOMATIC_PROMOTION     = FALSE
BE_ENABLED_TIMERS                = 0
```

Observed sub-4% room examples in the production candidate pool:

```text
PARTIUSDT  2.6923%
LUNCUSDT   1.9417%
UUSDT      0.0900%
```

These rows prove that the erroneous 4% discovery rejection is no longer active.
They remain discovery observations, not entry recommendations.

Core deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_FRESH_ROTATION_ROOM_SEMANTICS-c2d2af43/deploy.receipt.txt
```

### Presentation cutover boundary

The canonical presentation release directory is root-owned. SentinelX has no
sudo permission and therefore did not mutate the existing immutable release.
The UI source changes are merged and prevalidated, but the atomic presentation
release/symlink cutover is explicitly pending one root command:

```text
sudo bash /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/\
SPOT_V4_FRESH_ROTATION_ROOM_SEMANTICS-c2d2af43/root-ui-cutover.sh
```

The script verifies exact Git blobs, switches the `presentation/current` symlink atomically, restarts only `fresh-rotation-web.service` so Uvicorn reloads the new release, performs HTTP/API acceptance, and rolls back the symlink plus presentation service automatically if acceptance fails. Unified BS and Signal Dev are not restarted.

Current release status:

```text
FINAL_STATUS = PASS_CORE_AND_UI_CUTOVER
```


### First root cutover attempt

The first root cutover attempt correctly rolled back with:

```text
ERROR=HTTP_UI_ACCEPTANCE_FAILED_ROLLED_BACK
```

Root cause: Uvicorn had imported the prior release at process start, so changing
the symlink without restarting the presentation service left the old static
module path active in memory.

The root script was corrected to restart only
`fresh-rotation-web.service` after the atomic symlink switch and to restart the
old release during rollback if acceptance fails. The root command path is
unchanged.


### Final presentation cutover — PASS

The subsequent root cutover switched the canonical presentation symlink to:

```text
/home/coin_screener_v4_0_0_rc1_1/presentation/releases/
c2d2af434ec93c8e8fcf809c988e1329282077fc
```

The presentation-only service restart caused one transient initial connection
failure while Uvicorn was starting. The service then became healthy.

The original acceptance script still asserted Fresh Rotation schema `1.2.0`.
By the time of final UI cutover, Discovery Observability V1 had already
canonically advanced the Fresh Rotation snapshot to schema `1.3.0`, so that
stale assertion terminated the script after the successful symlink switch and
service restart.

Direct post-cutover verification proved the presentation itself was healthy:

```text
CURRENT_PRESENTATION            = c2d2af434ec93c8e8fcf809c988e1329282077fc
HTTP_UI_MARKERS                 = PASS
API_SCHEMA                      = 1.3.0
UI_STATUS                       = FRESH
TOP_N                           = 10
ROOM_DISTANCE_HARD_GATE         = FALSE
ROOM_TP1_SEMANTIC_LINK          = FALSE
LOW_COVERAGE_THRESHOLD_RELAX    = FALSE
EVIDENCE_WRITE_STATUS           = PASS
UNIFIED_BS_RESTART              = NO
SIGNAL_DEV_RESTART              = NO
```

The root acceptance script was then corrected so API schema validation uses
exact current schema `1.3.0`, API validation failures execute rollback, an
idempotent rerun preserves the true prior release as rollback target, and the
presentation health loop tolerates normal process startup latency.

Final receipts:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_FRESH_ROTATION_ROOM_SEMANTICS-c2d2af43/deploy.receipt.txt

/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_FRESH_ROTATION_ROOM_SEMANTICS-c2d2af43/ui-cutover.receipt.txt
```

Final release status:

```text
FINAL_STATUS = PASS_CORE_AND_UI_CUTOVER
```
