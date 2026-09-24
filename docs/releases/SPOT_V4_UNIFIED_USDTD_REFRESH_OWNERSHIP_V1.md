# Spot V4 — Unified USDT.D Refresh Ownership V1

**Status:** IMPLEMENTATION CANDIDATE  
**Date:** 2026-09-23

## Root cause

The earlier telemetry-gate repair prevented stale USDT.D from globally blocking
otherwise complete Market Context, but did not move the USDT.D producer into
Unified Market Context ownership.

Legacy topology:

```text
legacy Macro Context timer
→ usdt_d_history.jsonl
→ Unified Market Context read-only consumer
```

After the legacy timer was retired, the consumer remained alive but the series
stopped at:

```text
2026-09-22T17:23:42.983088Z
```

The last history file had 7,089 valid rows. New Unified Market Context cycles
therefore reported `CAUSAL_SAMPLE_STALE`.

This is a producer-ownership defect, matching the class of defect previously
fixed in `bottradefuture`.

## Repair

Unified Market Context now owns one USDT.D refresh per cycle:

```text
Unified BS
→ Unified Market Context
→ refresh_usdt_d_history()
→ append one causal point
→ derive local 5M / 15M / 1H / 4H / 1D
→ build Market Context
```

No independent USDT.D timer is required.

## Provider policy

```text
PRIMARY   = CoinPaprika public
FALLBACK  = CoinGecko /global
LKG       = persisted local causal history
```

Runtime predeploy provider probe:

```text
CoinPaprika /global          = HTTP 403
CoinPaprika /tickers/usdt    = HTTP 403
CoinGecko /global keyless    = HTTP 200
CoinGecko Demo API key       = NOT_CONFIGURED
```

CoinGecko key support is implemented through backend environment variables:

```text
COINGECKO_DEMO_API_KEY
COINGECKO_API_KEY
```

Until a key is configured, successful keyless fallback is explicitly marked:

```text
credential_mode = KEYLESS_COMPAT
```

## Multi-timeframe context

One provider point is persisted. Timeframes are derived locally:

```text
5M   = early transition
15M  = tactical direction
1H   = confirmation
4H   = regime
1D   = macro regime
```

A timeframe becomes ready only when history is continuous near that lookback.
The current ~29h producer gap cannot be bridged by one new point.

Expected maturity after activation:

```text
immediate       = current USDT.D FRESH, frames IMMATURE
~5–15m          = 5M ready
~15–25m         = 15M ready
~1h             = 1H ready
~4h             = 4H ready
~24h            = 1D ready / FULL
```

## Shadow quality classifier

Every Market Context row receives non-authoritative evidence:

```text
ALIGNED
NEUTRAL
MIXED
IMMATURE
UNAVAILABLE
STRONG_OPPOSITION
```

Initial LONG strong-opposition hypothesis requires:

```text
USDT.D 15M UP
AND USDT.D 1H UP
AND BTC WEAK/STRESS
AND coin-vs-BTC RS UNDERPERFORMING
```

This is shadow evidence only:

```text
decision_authority = NONE
ready_mutation     = false
execution_effect   = NONE
automatic_promotion = false
```

## Historical causal replay

The replay joined all existing Signal Dev records to:

- immutable decision-time BTC context;
- immutable decision-time relative strength;
- USDT.D history filtered strictly to samples at-or-before decision time.

Result before activation:

```text
SIGNAL_DEV_RECORDS        = 102
CAUSAL_USDTD_ELIGIBLE     = 0
CAUSAL_USDTD_UNAVAILABLE  = 102
TERMINAL_ELIGIBLE         = 0
```

The existing canonical signal cohort cannot validate USDT.D quality because the
collector had already stopped before those decisions. No stale sample was
promoted to fresh evidence.

## Predeploy validation

```text
EXACT_BRANCH_STAGE_PARITY       = 7/7 PASS
PYTHON_COMPILE                  = PASS
DETERMINISTIC_ASSERTIONS        = 7/7 PASS
LIVE_PROVIDER_COPY_SMOKE        = PASS
LONG_GAP_CONTINUITY_GUARD       = PASS
STAGED_PHASE2_E2E               = PASS

STAGED_OPPORTUNITIES            = 70
STAGED_CONTEXT_COMPLETE         = 70/70
STAGED_USDTD_AVAILABLE          = 70/70
STAGED_USDTD_GATE_APPLIED       = 0
STAGED_USDTD_MATURITY           = IMMATURE 70/70
STAGED_SHADOW_LABEL             = IMMATURE 70/70
```

Provider copy-smoke appended one fresh point to a copied 7,089-row history and
correctly refused to declare any timeframe ready across the long gap.

## Forward evidence

The Unified BS cycle also runs:

```text
SPOT_V4_USDTD_SHADOW_QUALITY_EVIDENCE_V1
```

First activation creates a no-backfill forward watermark. Historical and
post-activation evidence are reported separately.

Promotion review requires at minimum:

```text
terminal forward sample >= 30
historical/forward interpretation consistent where historical coverage exists
false rejection of TP1 winners measured explicitly
automatic promotion = false
```

Validation continues toward 50–100 terminal rows after any explicit promotion
decision.

## Safety

```text
USDTD_POLICY                    = NOT_APPLIED_TELEMETRY_ONLY_V1
ENTRY_THRESHOLD_CHANGE          = NO
QUALIFICATION_CHANGE            = NO
READY_CHANGE                    = NO
TARGET_CHANGE                   = NO
PAPER_SIGNAL_MUTATION           = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
LEGACY_USDTD_TIMER_ENABLE       = NO
HISTORICAL_BACKFILL             = NO
```


## Shadow cohort boundary correction

Before production closeout, shadow evidence reporting was corrected so the two
evaluation cohorts are mutually exclusive:

```text
historical_causal_replay = decision_at < activation_at
forward_shadow           = decision_at >= activation_at
```

No signal, READY, market context, or trading behavior changes. This fixes only
research-report cohort accounting.

Staged production replay after the correction:

```text
historical signals       = 103
historical causal fresh  = 0
forward signals          = 38
forward causal eligible  = 37
forward terminal eligible= 8
cohort partition         = PASS
```
