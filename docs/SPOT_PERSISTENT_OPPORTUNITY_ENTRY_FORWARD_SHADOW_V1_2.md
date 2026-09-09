# Spot V4 Persistent Opportunity Entry Forward Shadow V1.2

Status: **research-only / forward-only / no production mutation**

Model:

```text
SPOT_V4_PERSISTENT_OPPORTUNITY_ENTRY_FORWARD_SHADOW_V1_2
```

## Why V1.2 exists

V1 created the persistent-opportunity forward shadow. V1.1 corrected three
Early Entry observer features before any forward sample entered the cohort:

- previous 1H/4H high ownership;
- strict EMA13 hold;
- latest-low higher-low proxy.

A second pre-sample audit found one more material feature-owner mismatch:
V1.1 calculated 1H/4H returns from one closed 1H/4H candle, while the frozen
`SPOT_V4_MACRO_CONTEXT_SHADOW_V1` owner calculates all return horizons from
closed 5M bars.

V1.2 therefore replaces the return/relative-strength observer with exact owner
semantics before scheduled forward sampling begins.

## Exact return contract

Using only closed 5M candles available at observation time:

```text
15m return = latest closed 5m / close 3 bars earlier - 1
1h return  = latest closed 5m / close 12 bars earlier - 1
4h return  = latest closed 5m / close 48 bars earlier - 1
```

The same horizons are calculated independently for the coin and `BTCUSDT`.
Relative strength is then:

```text
RS_15M = coin_ret_15m - BTC_ret_15m
RS_1H  = coin_ret_1h  - BTC_ret_1h
RS_4H  = coin_ret_4h  - BTC_ret_4h
```

No 1H/4H candle-return substitution is permitted.

## Structural feature contract carried from V1.1

```text
previous_1h_high = max(high of last 12 closed 5m bars)
previous_4h_high = max(high of last 48 closed 5m bars)
EMA13 hold        = consecutive close >= EMA13
higher_low_5m     = latest 5m low > immediately previous 5m low
```

## Entry Engine V2 shadow policy carried unchanged

High confidence requires all three existing Strategy Matrix cells:

```text
FAST_MOMENTUM
MEDIUM_MOMENTUM
MEDIUM_BREAKOUT
```

No Strategy Matrix threshold is changed.

`MEDIUM_MOMENTUM` V1.1 remains the structural invalidation owner.
The existing `INITIAL_IMPULSE_15M` risk cap remains hard at 4%.
Canonical 4% room remains telemetry/context only for this research shadow.
It does not change production ROOM behavior.

## Forward-only contract

The first V1.2 invocation creates a new activation watermark.

```text
HISTORICAL_BACKFILL = FALSE
```

Only detections after that watermark may open a V1.2 lineage. Once opened, the
symbol continues to be rescanned even if no new detection arrives, allowing
multi-day dormant/requalification behavior such as the VET 13→19 August fixture.

Candidate selection never consumes future outcome. After registration is frozen,
closed 1M candles are used only to attach the research outcome:

```text
+4% target
vs
frozen structural invalidation
within 24h
```

## V1 and V1.1 cohort handling

V1 was retired before any forward sample after an Early Entry feature-parity
mismatch was found.

V1.1 was also kept unscheduled and had zero forward samples when the Macro
Context horizon mismatch was found. V1.2 receives a new watermark so its
prospective denominator is uncontaminated by either predecessor.

## Runtime activation — 9 September 2026

Deployed research code source:

```text
SOURCE_GIT_SHA=785074f4965c038a2cdd5f5240b2ea8d5a619e8e
ACTIVATION_WATERMARK=2026-09-09T08:58:06.437036Z
```

GitHub CI for that exact source commit:

```text
Spot Opportunity Recall V1 run 34331548305 = SUCCESS
Documentation Sync run 34331548226 = SUCCESS
```

Runtime Git-blob parity:

```text
persistent engine V1 = 79879b836cde3995c2ae29cbe6e22857a14c4d5e
forward shadow V1    = 34b07db8f995162fd54df4b0dd80033c2265eef7
forward shadow V1.1  = 80e399e7309ef1abfad44a26530736b855b3dc6d
forward shadow V1.2  = c87b9d5dd807881134fdd5a6a1829bbdb9069202
RUNTIME_HASH_PARITY  = PASS
```

A runtime numerical parity check used VETUSDT at
`2026-09-09T08:57:11.762031Z`. All six compared Macro Context values matched
exactly with zero delta:

```text
coin_ret_15m = delta 0.0
coin_ret_1h  = delta 0.0
coin_ret_4h  = delta 0.0
RS_15M       = delta 0.0
RS_1H        = delta 0.0
RS_4H        = delta 0.0
```

The second manual V1.2 cycle returned:

```text
PASS_FORWARD_SHADOW_CYCLE
error_count=0
seeded_opportunity_count=0
indexed_opportunity_count=0
new_candidate_count=0
```

Zero seeded candidates at activation is intentional: no historical backfill is
allowed. The 5-minute scheduler is installed under marker
`SPOT_V4_PERSISTENT_OPPORTUNITY_ENTRY_FORWARD_SHADOW_V1_2`.

Runtime receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/
spot_v4_persistent_opportunity_entry_forward_shadow_v1_2/deployment_receipt.json
```

No service was restarted. Futures jobs were not modified.

## Safety contract

```text
READ_ONLY_RESEARCH = TRUE
EXECUTION_EFFECT = NONE
READY_MUTATION = FALSE
STRATEGY_MUTATION = FALSE
PAPER_MUTATION = FALSE
TELEGRAM_MUTATION = FALSE
LIVE_ORDER_CHANGE = FALSE
ROOM_THRESHOLD_CHANGE = FALSE
RISK_CAP_CHANGE = FALSE
STRATEGY_MATRIX_THRESHOLD_CHANGE = FALSE
SELECTION_USES_OUTCOME = FALSE
```

This artifact cannot authorize canonical READY or production cutover by itself.
