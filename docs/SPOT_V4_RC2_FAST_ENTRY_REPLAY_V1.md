# SPOT V4 RC2 Fast-Entry Replay V1

## Status

```text
STATUS                 = ACTIVE SHADOW / RESEARCH
MODEL                  = SPOT_V4_RC2_FAST_ENTRY_REPLAY_V1
EXECUTION_EFFECT       = NONE
STRATEGY_CHANGE        = NO
COHORT_RESET           = NO
LIVE_ORDER_CHANGE      = NO
PRODUCTION_GATE_CHANGE = NO
```

This replay is a successor-design diagnostic for the existing V4 RC1 paper cohort. It does not mutate the active runtime, canonical READY, Telegram, paper execution, or live-order safety.

## Why this replay exists

The validated V1 timing forensic showed that simply replacing the RC1 confirmation with a universal lower-timeframe EMA rule would be unsafe:

- the six existing `TP1_FIRST` winners are preservation controls;
- two `STOP_FIRST` signals already proved that the original TP1 was reached after the stop and therefore require an entry-timing / invalidation-geometry repair analysis;
- a rising EMA13 hold of four bars was very common on 1m and was not discriminative by itself;
- 3m hold-4 existed in repair cases but also in unresolved STOP cases;
- older EMA holds can be stale relative to the structural generation.

Therefore this replay does not make `4x1m` or `4x3m` a global READY rule.

## Required provenance

The replay requires the persisted V1 forensic artifact:

```text
/mnt/spot/ext/replay/spot_v4_entry_timing_forensic_v1.json
```

It fails closed if the file is absent or its model is not `SPOT_V4_ENTRY_TIMING_FORENSIC_V1`. V1 classifications are used only to define preservation/repair control groups; they are not used to select a fast candidate timestamp.

## Candidate policies

The replay evaluates two bounded fast paths:

```text
FAST_1M_HOLD4_W15
  4 closed 1m bars above a rising EMA13
  acceptance must occur within 15 minutes after the same raw structural trigger

FAST_3M_HOLD4_W30
  4 closed 3m bars above a rising EMA13
  acceptance must occur within 30 minutes after the same raw structural trigger

FAST_EARLIEST_1M3M
  earliest qualified candidate from the two policies
  selected by timestamp only, never by future TP/SL outcome
```

The structural anchor is the latest raw trigger before the actual frozen RC1 READY that already contains confirmed higher-low/pullback evidence. The legacy 5m/15m persistent EMA hold is deliberately not required for this anchor because that timing component is what the replay is testing. Future outcome is never used to choose the anchor.

This avoids both failure modes:

```text
arbitrary old EMA hold                  -> rejected as stale/unbound
new raw trigger without higher-low      -> rejected as structurally incomplete
```

## Existing safety recomputation

A fast EMA acceptance is only a timing primitive. The candidate still has to pass the existing point-in-time research geometry at the proposed earlier timestamp:

```text
fresh structural higher-low / pullback evidence
breakout level still accepted
volume acceleration requirement
existing anti-chase limit
current Spot S&R / minimum room
accepted execution support
structural invalidation / stop
mode risk cap
SMC direction gate
plan completeness / RR semantics
```

The replay uses the existing V4 research evaluator to recompute the plan. It deliberately does not mark the legacy 5m/15m persistent-hold contract as satisfied.

## Winner-preservation gate

The existing RC1 winner path is the control, not disposable evidence.

A fast policy is rejected for successor design if it takes over an observed RC1 `TP1_FIRST` case and converts that same case into `STOP_FIRST` in the point-in-time replay:

```text
winner_regression_stop_count > 0
→ REJECT_FAST_POLICY_WINNER_REGRESSION
```

A positive repair signal is:

```text
RC1 classification = REPAIR_LATE_OR_TIGHT_EXECUTION
fast candidate      = qualified ex ante
fast replay outcome = TP1_FIRST
winner stop regression = 0
```

This is still research evidence, not automatic promotion.

## Direction failure remains separate

Fast timing does not solve wrong-direction signals. Direction rejection remains a separate successor requirement.

V1 only classifies a stopped case as a candidate direction failure after its bounded post-stop observation window is complete. A future decision gate must use pre-entry point-in-time negative evidence such as fresh bearish structure, failed reclaim, SMC conflict, or forward-captured microstructure. Hindsight outcome labels are never valid READY inputs.

## Market Intelligence boundary

Historical exact order-book, CVD, trade-flow, cross-venue, or spot/perp microstructure is not reconstructed from OHLCV. The replay records:

```text
historical_market_intelligence_exact = false
```

If Market Intelligence is used by a later RC2 paper candidate, its evidence must be captured timestamped in forward operation and integrated as timing / quality confirmation rather than as an invented historical feature.

## Run command

After checking out the reviewed branch/SHA:

```bash
GIT=/home/bottrade-spot-sync
RUNTIME=/home/coin_screener_v4_0_0_rc1_1
PY="$RUNTIME/.venv/bin/python"

mkdir -p /mnt/spot/ext/replay

"$PY" "$GIT/scripts/spot_v4_rc2_fast_entry_replay_v1.py" \
  --git-root "$GIT" \
  --runtime-root "$RUNTIME" \
  --v1-report /mnt/spot/ext/replay/spot_v4_entry_timing_forensic_v1.json \
  --output /mnt/spot/ext/replay/spot_v4_rc2_fast_entry_replay_v1.json
```

The default comparison horizon is 48 hours. The script is read-only with respect to the active runtime.

## Promotion boundary

This branch does not authorize an RC2 cutover. A successor PAPER specification may be prepared only after the replay demonstrates that an ex-ante fast policy repairs timing cases without observed winner regressions and after any separate wrong-direction rejection logic is supported by point-in-time evidence.

Live-money execution remains blocked regardless of replay results.
