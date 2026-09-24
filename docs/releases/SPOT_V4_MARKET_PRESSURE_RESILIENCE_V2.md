# Spot V4 — Market Pressure Resilience V2

**Status:** PASS_PRODUCTION_ACTIVATION
**Date:** 2026-09-24
**Scope:** Unified BS Market Context research telemetry only

## Objective

Replace the old USDT.D opposition-oriented research question:

```text
market opposition -> should this signal be blocked?
```

with:

```text
market pressure -> how does this coin respond?
```

BTC and USDT.D are therefore not promoted as a blanket hard gate.

## V2 model

```text
BTC return + USDT.D trend
        ↓
market pressure by timeframe
        ↓
coin return + coin-vs-BTC relative strength
        ↓
coin response under pressure
        ↓
resilience / leadership class
```

Timeframes:

```text
5M  = PRIMARY / earliest response
15M = tactical confirmation
1H  = context confirmation
```

5M is intentionally added for earlier discrimination. It comes from the
existing 5M candle fetch already used by Market Context, so V2 adds no
per-symbol Binance request.

## Risk-off observation

A timeframe is described as `RISK_OFF` when:

```text
BTC return < 0
AND USDT.D trend = UP
```

The coin response is then classified from synchronized causal returns:

```text
RISING_AGAINST_PRESSURE
HOLDING_AGAINST_PRESSURE
DECLINING_LESS_THAN_BTC
TRACKING_BTC
UNDERPERFORMING_BTC
```

Research score weights:

```text
5M  = 50%
15M = 30%
1H  = 20%
```

These weights are descriptive/ranking hypotheses, not admission thresholds.

Result classes:

```text
COUNTER_MARKET_LEADER
DEFENSIVE_OUTPERFORMER
RELATIVE_OUTPERFORMER
MARKET_FOLLOWER
UNDERPERFORMER
NOT_TESTED_RISK_OFF
```

All raw BTC, USDT.D, coin return and coin-vs-BTC values are retained beside
the class so later evaluation is not dependent on labels alone.

## V1 closeout

Immediately before V2 implementation, V1 evidence was:

```text
observed_at             = 2026-09-24T07:20:40.438593Z
forward signals         = 74
causal eligible         = 73
terminal eligible       = 28
classes                 = ALIGNED 11 / IMMATURE 1 / MIXED 37 / NEUTRAL 25
automatic promotion     = false
```

V1 is frozen before its old 30-terminal promotion review. This is a semantic
replacement, not a failed promotion decision.

V2 uses a separate state root and first-run activation watermark:

```text
research/spot_v4_market_pressure_resilience_evidence_v2
historical_backfill = false
```

The old V1 evidence files remain untouched for audit history.

## Predeploy validation

```text
PYTHON_COMPILE                    = PASS
DETERMINISTIC_CLASSIFIER_ASSERTS = PASS

STAGED_LIVE_COPY:
opportunities                     = 69
context_complete                  = 69/69
5M relative-strength fields       = 69/69
market_pressure_resilience        = 69/69
hard_gate                         = false 69/69
primary_timeframe                 = 5m 69/69
production_state_mutation         = NO
```

The staged run used a copied USDT.D history and temporary state root.

## Safety

```text
HARD_GATE                 = NO
RANKING_HINT_ONLY         = YES
USED_FOR_DECISION         = NO
DECISION_AUTHORITY        = NONE
STRATEGY_MUTATION         = NO
PROFILE_MUTATION          = NO
ENTRY_MUTATION            = NO
QUALIFICATION_MUTATION    = NO
READY_MUTATION            = NO
TARGET_MUTATION           = NO
PAPER_MUTATION            = NO
TELEGRAM_MUTATION         = NO
BE_MUTATION               = NO
LIVE_ORDER_CHANGE         = NO
NEW_TIMER                 = NO
ADDITIONAL_SHADOW_WORKLOAD= NO
```

## Official exchange contract check

Binance Spot market-data documentation was rechecked before implementation.
Spot kline/candlestick data continues to support 5m, 15m and 1h intervals.
V2 does not add order endpoints or exchange execution behavior.

## Deployment gate

Production deployment must preserve exact Git/runtime blob parity for:

- causal Market Context;
- Unified Market Context;
- Unified BS runner;
- V2 evidence collector.

The first natural post-deploy cycle must show V2 Market Context output and a
fresh V2 no-backfill activation watermark before this release is closed.


## Production activation — PASS

Implementation PR #279 was squash-merged and deployed from exact SHA:

```text
DEPLOY_SHA                         = d81a64eee157dcd1bdfe203e8022ac76651cbd5d
RUNTIME_BLOB_PARITY                = 4/4 PASS
PYTHON_COMPILE                     = PASS
SERVICE_RESTART                    = NO
MANUAL_UNIFIED_BS_CYCLE            = NO
```

The first natural post-deploy Unified BS cycle ran:

```text
START_UTC                          = 2026-09-24T07:25:08Z
EXIT_UTC                           = 2026-09-24T07:28:55Z
RESULT                             = success
EXIT_STATUS                        = 0
```

Market Context acceptance:

```text
SCHEMA_VERSION                     = 1.3.0
CONTEXT_ROWS                       = 69
CONTEXT_COMPLETE                   = 69/69
COIN_RET_5M_PRESENT                = 69/69
COIN_VS_BTC_5M_PRESENT             = 69/69
MARKET_PRESSURE_RESILIENCE_PRESENT = 69/69
PRIMARY_TIMEFRAME                  = 5m
HARD_GATE_FALSE                    = 69/69
USED_FOR_DECISION_FALSE            = 69/69
LEGACY_WOULD_BLOCK_TRUE            = 0
```

At the acceptance snapshot, all 69 rows were in 5M `RISK_ON` pressure
(`BTC up + USDT.D down`). V2 therefore correctly emitted:

```text
resilience_class                   = NOT_TESTED_RISK_OFF 69/69
5M response                        = RISK_ON_NOT_RESILIENCE_TEST 69/69
```

This is expected: V2 does not fabricate resilience strength when the
`BTC down + USDT.D up` test condition is absent.

The new evidence cohort activated naturally at:

```text
V2_ACTIVATION_AT                   = 2026-09-24T07:28:55.473396Z
BASELINE_SIGNAL_IDS                = 177
NO_BACKFILL                        = true
FORWARD_SIGNALS_AT_ACTIVATION      = 0
AUTOMATIC_PROMOTION                = false
HARD_GATE                          = false
```

The V1 collector is no longer called by Unified BS. Its final frozen state is:

```text
V1_FINAL_OBSERVED_AT               = 2026-09-24T07:20:40.438593Z
V1_FORWARD_SIGNALS                 = 74
V1_CAUSAL_ELIGIBLE                 = 73
V1_TERMINAL                        = 28
V1_CLASSES                         = ALIGNED 11 / IMMATURE 1 / MIXED 37 / NEUTRAL 25
V1_PROMOTION_DECISION              = NONE
```

Safety acceptance:

```text
READY_REGISTRY_BEFORE              = 189
READY_REGISTRY_AFTER               = 189
READY_COUNT_DRIFT                  = 0
MARKET_CONTEXT_READY_MUTATION      = false
MARKET_CONTEXT_BE_MUTATION         = false
MARKET_CONTEXT_LIVE_ORDER_CHANGE   = false
FINAL_QUALIFICATION_BE_MUTATION    = false
FINAL_QUALIFICATION_LIVE_CHANGE    = false
STRATEGY_MUTATION                  = NO
PROFILE_MUTATION                   = NO
ENTRY_POLICY_CHANGE                = NO
QUALIFICATION_POLICY_CHANGE        = NO
TARGET_POLICY_CHANGE               = NO
NEW_TIMER                          = NO
ADDITIONAL_SHADOW_WORKLOAD         = NO
```

Deployment closeout receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_MARKET_PRESSURE_RESILIENCE_V2-d81a64ee/closeout.receipt.txt

SHA256 =
a2e2e75ce25d490b0e1b18b0a12723e85906fb3a0339d14966c3b6624b42764f
```

Final production verdict:

```text
FINAL_STATUS = PASS_MARKET_PRESSURE_RESILIENCE_V2_PRODUCTION
```


## Propagation repair / fresh cohort V2.1 — 2026-09-25

Runtime audit found that the V2 classifier remained healthy in Unified Market Context,
but the Canonical READY safe-market-context whitelist omitted
`market_pressure_resilience`.

Observed defect before repair:

```text
Unified Market Context rows                    = 68
market_pressure_resilience present upstream    = 68/68

V2 forward signals                             = 59
V2 causal eligible                             = 0
V2 causal unavailable                          = 59
terminal causal eligible                       = 0
```

The affected 59 rows are not reconstructed retrospectively. Their decision-time
Canonical READY plans are immutable and did not contain the V2 object.

Repair contract:

```text
Canonical READY schema                         = 2.1.1
new field                                      = market_context.market_pressure_resilience
classification logic change                    = NO
admission / qualification change               = NO
entry / target / exit change                   = NO
hard gate                                      = NO
used_for_decision                              = false
decision_authority                             = NONE
historical READY mutation                      = FORBIDDEN
```

A fresh no-backfill evidence epoch uses:

```text
research/spot_v4_market_pressure_resilience_evidence_v2_1
```

The prior root `spot_v4_market_pressure_resilience_evidence_v2` remains frozen
for audit history. The existing Unified BS timer continues to run the collector;
no timer, service, or additional shadow workload is added.

Production deployment and first natural-cycle acceptance are required before
this repair is closed.


## V2.1 propagation repair production activation — PASS

Implementation PR #318 was squash-merged and deployed from exact SHA:

```text
DEPLOY_SHA                         = d26720766d85366ab18cd0b878d6908ec73461a1
CANONICAL_READY_MODULE_BLOB        = ab7b76924d0ba287cff250e7d17cd24f9ea193f3
UNIFIED_BS_RUNNER_BLOB             = e01b4bf359ef0e8ac4e2891c853fb5bc9cb9a0fd
RUNTIME_BLOB_PARITY                = 2/2 PASS
PYTHON_COMPILE                     = PASS
SERVICE_RESTART                    = NO
NEW_TIMER                          = NO
NEW_SERVICE                        = NO
NEW_SHADOW                         = NO
```

The first natural post-deploy Unified BS cycle ran:

```text
START_UTC                          = 2026-09-24T22:35:00Z
EXIT_UTC                           = 2026-09-24T22:35:35Z
RESULT                             = success
EXIT_STATUS                        = 0
```

Fresh V2.1 evidence epoch activation:

```text
STATE_ROOT                         = research/spot_v4_market_pressure_resilience_evidence_v2_1
ACTIVATION_AT                      = 2026-09-24T22:35:35.026285Z
BASELINE_SIGNAL_IDS                = 236
FORWARD_SIGNALS_AT_ACTIVATION      = 0
CAUSAL_UNAVAILABLE_AT_ACTIVATION   = 0
NO_BACKFILL                        = true
AUTOMATIC_PROMOTION                = false
HARD_GATE                          = false
```

End-to-end propagation proof from the same natural cycle:

```text
signal_id                          = BSP-12356b208405896fe84f8177
symbol                             = CVCUSDT
ready_at                           = 2026-09-24T22:35:32.779152Z
READY contract                     = SPOT_V4_CANONICAL_BS_PLAN_READY_V1@2.1.1:CANONICAL_ACTIVE
READY market_pressure_resilience   = PRESENT
Signal Dev market_pressure         = PRESENT
source model                       = SPOT_V4_MARKET_PRESSURE_RESILIENCE_V2
resilience class                   = COUNTER_MARKET_LEADER
```

This CVC row predates the fresh evidence activation by approximately 2.25 seconds
and is therefore correctly part of the no-backfill baseline rather than the
forward cohort.

The pre-repair V2 evidence root remains frozen byte-for-byte:

```text
PRE_REPAIR_V2_LATEST_SHA256_BEFORE = 64abd377779e8975967739403633ec7c7d8109038c6895db92d6546e49769a6f
PRE_REPAIR_V2_LATEST_SHA256_AFTER  = 64abd377779e8975967739403633ec7c7d8109038c6895db92d6546e49769a6f
OLD_V2_UNCHANGED                   = true
```

Final repair verdict:

```text
FINAL_STATUS = PASS_MARKET_PRESSURE_PROPAGATION_V2_1_PRODUCTION
```

Forward evidence collection now proceeds only from post-activation Signal Dev
PAPER rows that already contain the immutable decision-time V2 payload.


Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_MARKET_PRESSURE_PROPAGATION_V2_1-d2672076/deploy.receipt.txt

SHA256 =
ba9ed9c727c78b4efced1520c56e1379886eb8a9f24d104445c4a9e0f5d4c07e
```
