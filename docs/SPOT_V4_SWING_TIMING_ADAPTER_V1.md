# Spot V4 SWING Timing Adapter V1

## Status

```text
MODEL=SPOT_V4_SWING_TIMING_ADAPTER_V1
SCOPE=RESEARCH_SHADOW_ONLY
EXECUTION_EFFECT=NONE
READY_ALLOWED=false
CANONICAL_READY_ELIGIBLE=false
LIVE_ORDER_CHANGE=NO
```

This adapter closes the SWING-specific P4 timing gap without reusing the FAST/MEDIUM timing contract and without granting canonical READY or execution authority.

## Why a separate adapter exists

The existing FAST/MEDIUM paired timing research uses:

```text
15M structure owner
+ 5M execution refinement
+ 1H context non-blocking
```

SWING must not silently inherit that contract. Runtime evidence currently contains point-in-time 1H/4H macro and relative-strength context, but native structural event channels in `structure_provenance` are currently 5M/15M. V1 therefore does **not** claim or reconstruct 1H/4H CHoCH/BOS.

## V1 causal contract

```text
P2/P3 accepted SWING route
        ↓
exact signal + provenance identity
        ↓
point-in-time 1H/4H context
  - closed-bar cutoff must pre-exist detection/decision
  - coin 1H/4H return
  - relative strength vs BTC 1H/4H
  - macro/BTC context
        ↓
native closed 15M CHoCH → BOS
        ↓
native 5M or 15M trigger at/after 15M BOS
        ↓
SWING_TIMING_ENTRY_WINDOW_OPEN
        ↓
existing P4 Entry Planner evidence gate
        ↓
P4_SHADOW_INTAKE_REVIEWABLE only if planner is also complete
```

The adapter does not fetch market data and does not reconstruct missing structure from historical candles.

## Identity and provenance

A SWING route is accepted only when all of the following agree:

- `detection_id`;
- `signal_id`;
- symbol;
- `primary_cell` beginning with `SWING_`;
- P3 provenance SHA-256;
- native provenance schema `1.1.0`;
- `native_forward_observability=true`;
- `historical_reconstruction=false`;
- `selection_uses_outcome=false`.

Mismatches fail closed.

## HTF semantics

V1 deliberately calls 1H/4H data **context**, not structure.

Accepted HTF evidence is point-in-time context already frozen upstream, including:

```text
coin_closed_bar_cutoff_at
coin_ret_1h_pct
coin_ret_4h_pct
coin_vs_btc_1h_pct_points
coin_vs_btc_4h_pct_points
macro_regime
btc_stress_state
```

The HTF cutoff must not be after the SWING provenance decision, and where a detection timestamp exists it must not be after detection. A future native 1H/4H structure contract would require a separately reviewed version; V1 must not synthesize one.

## 15M structure and trigger

The adapter requires native 15M bullish CHoCH followed by native 15M bullish BOS, with strict causal ordering:

```text
15M CHOCH < 15M BOS <= native trigger <= provenance decision <= observation
```

The trigger timeframe must be `5m` or `15m`. If the trigger precedes the 15M BOS, the route remains waiting rather than being promoted.

## Fail-closed states

Expected waiting states include:

```text
UPSTREAM_BLOCKED
OUT_OF_SCOPE_NON_SWING
SWING_TIMING_WAIT_SIGNAL_ARTIFACT
SWING_TIMING_WAIT_NATIVE_PROVENANCE
SWING_TIMING_WAIT_HTF_CONTEXT
SWING_TIMING_WAIT_15M_STRUCTURE
SWING_TIMING_WAIT_NATIVE_TRIGGER
SWING_TIMING_WAIT_TRIGGER_AFTER_15M_STRUCTURE
SWING_TIMING_WAIT_SUPPORTED_TRIGGER_TF
```

Contract violations use `SWING_TIMING_REJECTED_*` states and make adapter integrity fail.

## P4 intake integration

`SPOT_V4_P3_P4_SHADOW_INTAKE_V1` consumes the adapter output only for SWING routes. It exact-matches:

```text
detection_id + signal_id + symbol + primary_cell + provenance_sha256
```

FAST/MEDIUM behavior is unchanged. If the adapter output is absent, the previous fail-closed state `P4_SHADOW_INTAKE_WAIT_SWING_TIMING_ADAPTER` remains valid. If the adapter exists but has not opened a causal SWING timing window, P4 reports `P4_SHADOW_INTAKE_WAIT_SWING_TIMING_EVIDENCE`.

A timing-open SWING route still must pass the existing Entry Planner evidence gate. The adapter cannot bypass missing invalidation or target evidence.

## Safety boundary

```text
PRODUCTION_MUTATION=NO
STRATEGY_MUTATION=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
SELECTION_USES_OUTCOME=NO
HISTORICAL_STRUCTURE_RECONSTRUCTION=NO
MARKET_FETCH=NO
COHORT_RESET=NO
WATERMARK_RESET=NO
```

P5 Rise Profile remains a separate downstream stage. This adapter does not use Rise Profile classifications to select SWING entries.

## Validation before deployment

Source validation requires:

1. targeted adapter and P4 integration tests pass;
2. current-runtime read-only probe passes;
3. Documentation Sync passes;
4. exact reviewed Git source/test blobs are revalidated;
5. deployment uses exact merged Git blobs;
6. runtime Git-blob/hash parity passes;
7. one autonomous cycle passes;
8. existing P4 planner/timing cohort watermarks remain unchanged.

Natural P4 reviewable evidence remains the acceptance gate for advancing beyond P4; implementation alone does not advance P5.

## Deployment evidence — 2026-09-11

Deployment completed after PR #26 merged at Git SHA `7f031f0da8f610d4416e38a4140a182e556efa2c`.

```text
PR=26
PR_HEAD_SHA=2346864554f0002ffcaa1cd94cef0baf21016753
MERGE_SHA=7f031f0da8f610d4416e38a4140a182e556efa2c
DOCUMENTATION_SYNC_RUN=156
DOCUMENTATION_SYNC=PASS

SWING_GIT_BLOB=3867624589c5039586cbc0e5f4bc4395a391b714
SWING_RUNTIME_BLOB=3867624589c5039586cbc0e5f4bc4395a391b714
SWING_RUNTIME_SHA256=cfb5feaac8130815a63313fbdf64c980405737e8beb49ae821cbeec5f60bed69
P4_GIT_BLOB=65f6827721648e6879871b24ad234a01c12e4115
P4_RUNTIME_BLOB=65f6827721648e6879871b24ad234a01c12e4115
P4_RUNTIME_SHA256=549d4afc3a36825c922275328b663922b6b8a4abbcf9968bbd8b8de7e8450701
SWING_TEST_GIT_BLOB=6c992caae7e82b0f2f210d7b18d53632b057e7b4
SWING_TEST_BYTE_PARITY=PASS
SWING_EXACT_TESTS=10_PASS
TARGETED_PREMERGE_TESTS=23_PASS
READ_ONLY_EXACT_SOURCE_PROBE=PASS
AUTONOMOUS_SCHEDULER_CYCLE=PASS

SCHEDULER_ORDER=P3_SLEEP59__MACRO_SLEEP70__SWING_SLEEP80__P4_SLEEP90
SWING_SCHEDULER_COUNT=1
P4_SCHEDULER_COUNT=1

AUTONOMOUS_SWING_OBSERVED_AT=2026-09-11T08:16:22.121263Z
AUTONOMOUS_SWING_STATE=UPSTREAM_BLOCKED
AUTONOMOUS_SWING_INTEGRITY=PASS
AUTONOMOUS_P4_OBSERVED_AT=2026-09-11T08:16:32.067207Z
AUTONOMOUS_P4_STATE=UPSTREAM_BLOCKED
AUTONOMOUS_P4_INTEGRITY=PASS

CURRENT_P3_P4_ELIGIBLE_COUNT=0
CURRENT_SWING_REVIEWABLE_COUNT=0
CURRENT_P4_REVIEWABLE_COUNT=0
P5_STATUS=BLOCKED_NOT_STARTED
FINAL_STATUS=DEPLOYED_SWING_TIMING_ADAPTER_V1_WAIT_NATURAL_P4_SAMPLE
```

Runtime receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_swing_timing_adapter_v1/deploy.receipt.20260911T081734Z.txt
```

No cohort reset, watermark reset, historical backfill, strategy/READY/PAPER/Telegram mutation, or Live-order change occurred during deployment. The next acceptance event must come from natural forward evidence.