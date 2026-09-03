# Spot V4 Strategy Matrix Shadow V1

## Purpose

`SPOT_V4_STRATEGY_MATRIX_SHADOW_V1` is a research-only classifier built on the
existing `BUY_ALL_DETECTION` denominator, Early Entry point-in-time features,
and exact `detection_id` Macro Context joins.

It does **not** create READY, paper trades, Telegram entry messages, stops,
targets, or Binance orders.

The matrix is:

```text
FAST
├─ BREAKOUT
├─ PULLBACK
├─ MOMENTUM
└─ REVERSAL / EXHAUSTION

MEDIUM
├─ BREAKOUT
├─ PULLBACK
├─ MOMENTUM
├─ TREND FOLLOWING
└─ REVERSAL / EXHAUSTION

SWING
├─ BREAKOUT
├─ PULLBACK
├─ MOMENTUM
├─ TREND FOLLOWING
└─ REVERSAL / RECLAIM
```

There is intentionally **no FAST TREND FOLLOWING** cell.

## Evidence basis

The initial hypotheses are based on the forward BUY_ALL cohort observed before
this implementation.  At the time of design, the notable directional evidence
was:

- `BTC_NEUTRAL_USDTD_FALLING` had better +4/+8/+20 forward hit rates than the
  corresponding rising-USDT.D cohort.
- Strong 4h relative strength versus BTC separated larger forward movers more
  clearly than the existing filtered Early Entry lane.
- Longer EMA13 15m persistence helped continuation-like precision but was not
  safe as a universal gate because some major movers had short persistence.
- `higher_low_5m_proxy` was supportive, but weak as a standalone major-mover
  discriminator.
- The existing `FILTERED_EARLY_ENTRY` lane reduced MAE but missed the observed
  +20%/+50% BUY_ALL winners, so it must not be treated as a universal strategy.

These are research hypotheses, not calibrated production thresholds.

## Causality contract

Eligibility uses only frozen fields from:

```text
spot_v4_early_entry_shadow_v1/registrations/<detection_id>.json
spot_v4_macro_context_v1/registrations/<detection_id>.json
```

Outcome information from Early Entry `current/` is attached only **after** a
cell has already been selected from ex-ante evidence.  The policy evaluator has
no MFE/MAE/outcome arguments.

```text
OUTCOME_USED_FOR_SELECTION = NO
OUTCOME_SELECTION_FEEDBACK = FORBIDDEN
```

## Under-specified cells

The following cells are registered but deliberately fail closed to
`EVIDENCE_MISSING` in V1:

```text
FAST_REVERSAL_EXHAUSTION
MEDIUM_REVERSAL_EXHAUSTION
SWING_REVERSAL_RECLAIM
```

Current Early Entry/Macro Context data does not contain an explicit enough
causal reversal/exhaustion/reclaim contract to justify inventing a proxy.
Future versions should add real CHoCH/reclaim/exhaustion evidence first.

## Policy roles

### FAST

FAST does not require long EMA15 persistence.

- `FAST_BREAKOUT`: previous-1h-high proximity + 1h relative strength.
- `FAST_PULLBACK`: near-EMA13 5m geometry + short persistence + 1h relative
  strength.
- `FAST_MOMENTUM`: strong 1h and 4h relative strength while above EMA13.

### MEDIUM

- `MEDIUM_BREAKOUT`: 15m persistence + previous-4h-high proximity + 4h RS.
- `MEDIUM_PULLBACK`: 15m persistence + near-EMA13 geometry + 4h RS.
- `MEDIUM_MOMENTUM`: 1h/4h RS + positive 1h return.
- `MEDIUM_TREND_FOLLOWING`: persistent EMA15 hold + strong 4h RS.

### SWING

- `SWING_BREAKOUT`: longer persistence + 4h-high proximity + 4h RS.
- `SWING_PULLBACK`: longer persistence + deeper near-EMA zone + 4h RS.
- `SWING_MOMENTUM`: persistent setup + very strong 4h RS + positive 4h return.
- `SWING_TREND_FOLLOWING`: long persistence + strong 4h RS + positive 4h
  return.

Macro regime and higher-low are annotations/overlays in V1, not universal hard
gates.

## Runtime output

Default output:

```text
/home/coin_screener_v4_0_0_rc1_1/research/
  spot_v4_strategy_matrix_shadow_v1/latest_summary.json
```

Each cycle reports:

- BUY_ALL control hit rates;
- exact Macro Context join count;
- qualified counts per matrix cell;
- post-selection +4/+8/+20/+50 hit rates per cell;
- median MFE/MAE per cell;
- overlap distribution between cells;
- recent non-terminal active matches;
- explicit `EVIDENCE_MISSING` cells.

## Mutation contract

```text
EXECUTION_EFFECT=NONE
PRODUCTION_MUTATION=NO
STRATEGY_MUTATION=NO
READY_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
MARKET_FETCH=NO
```

The next decision is evidence-driven: compare each cell against the BUY_ALL
control and determine whether the family captures a distinct forward-mover
population before any strategy is admitted to common paper lifecycle.
