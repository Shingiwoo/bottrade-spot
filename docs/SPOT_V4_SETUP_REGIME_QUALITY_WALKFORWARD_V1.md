# SPOT V4 Setup / Regime Quality Walk-Forward V1

**Status:** `RESEARCH EXECUTION STARTED / NO PAPER OWNER CHANGE`

**Date:** 2026-09-15

**Parent audit:** `docs/SPOT_V4_SETUP_REGIME_QUALITY_AUDIT_V1.md`

## Objective

Execute the mandatory temporal walk-forward validation before any setup/regime quality policy is allowed to affect canonical PAPER READY.

The target question is whether an interpretable ex-ante setup/regime quality layer can reduce bad-regime losses out of sample while preserving enough continuation / major-mover recall to improve fee-sensitive expectancy.

## Ownership

```text
BOTTRADE-SPOT (BS)
  owns setup/regime quality and the complete trading plan

BOTTRADE-EXECUTE (BE)
  remains unchanged
  executes only the plan authorized by BS
```

## Frozen historical baseline

Corrected causal replay baseline from `SPOT_V4_FULL_HISTORY_CAUSAL_REPLAY_V1`:

```text
baseline entries = 3,465
Initial          = 1,338
Continuation     = 2,127
30/30/40 PF      = 1.331
30/30/40 expectancy = +0.3448% / attempt
10bps/side fee-sensitive net = +501.793 pct-points
```

The aggregate edge is regime-unstable; three of five temporal shards were negative after fee sensitivity.

## Walk-forward contract

```text
TRAIN A       -> TEST B
TRAIN A+B     -> TEST C
TRAIN A+B+C   -> TEST D
TRAIN A+B+C+D -> TEST E
```

Cohorts remain the corrected causal shards already frozen by the full-history replay:

```text
A = Aug-13 08:20 UTC -> Aug-21 00:00 UTC
B = Aug-21 00:00     -> Aug-28 00:00 UTC
C = Aug-28 00:00     -> Sep-04 00:00 UTC
D = Sep-04 00:00     -> Sep-10 00:00 UTC
E = Sep-10 00:00     -> Sep-14 03:10 UTC
```

## Causality rules

```text
NO threshold tuning on TEST shard
NO outcome field in decision input
NO future universe membership
NO future candle / pivot leakage
NO fitting on the row being evaluated
NO BLOCKED=LOSER shortcut
NO obsolete ROOM_INVALID negative label
NO Rise Profile hard routing shortcut
NO historical order-book reconstruction when snapshots do not exist
```

Any reconstructed historical feature must be computed from information available at the decision timestamp and labelled as replay evidence. Native forward PQR and reconstructed replay evidence must not be silently conflated.

## Candidate feature surface

V1 remains deliberately interpretable:

```text
SETUP IDENTITY
  entry type / archetype
  strategy family
  mode / lane

STRUCTURE / EXECUTION QUALITY
  15M owner state
  trigger freshness
  support maturity
  risk geometry
  anti-chase / prior move consumed
  SMC direction / readiness

REGIME
  BTC stress / 1H / 4H direction
  relative strength vs BTC
  macro / USDT.D context only when causally available

PERSISTENCE
  EMA hold
  scan/rank persistence
  volume acceleration

LOCATION
  active resistance / HTF location
  TP1 distance remains semantically separate from resistance room
```

## Decision states under evaluation

```text
PASS
WATCH
WAIT_RETEST
SKIP_CURRENT_GENERATION
```

`SKIP_CURRENT_GENERATION` is generation-scoped and must not kill a lineage without independent structural invalidation.

## Evaluation metrics

The acceptance decision must use economic and recall metrics, not hit-rate alone:

```text
fee-sensitive net expectancy
profit factor
trade count / coverage
Initial vs Continuation contribution
bad-regime loss reduction
major-mover / continuation recall
SL-first then later continuation count
consecutive-loss / concentration diagnostics
```

A policy that improves headline PF only by deleting nearly all attempts is not acceptable.

## Binance source recheck

Before this research branch was opened, current Binance Developer documentation was rechecked. Spot exchange metadata/filters remain exchange/execution constraints, while kline market data remains the causal OHLCV source. Binance also now exposes a separate Stocks Trading market-data API (`/sapi/v1/equity/market/exchangeInfo`) for US-equity symbols. This reinforces the architectural requirement that non-crypto instruments must not be silently treated as ordinary crypto universe members; however asset-universe classification is a separate admission/data-integrity task and is not being mixed into walk-forward threshold fitting.

## Runtime evidence recheck

The frozen PAPER runtime remains untouched. Runtime research evidence is still available, including the pre-READY quality/CQMI and independent Never-READY outcome paths. The mutable VPS checkout was found on the old `fix/spot-v4-macro-scalp-observer-rejection-v1` branch and must not be used as the implementation base for this research.

## Promotion boundary

This branch does not grant PAPER READY authority.

Required progression remains:

```text
walk-forward dataset
-> prior-only calibration
-> immutable per-test policy artifact
-> out-of-sample result
-> acceptance/rejection
-> isolated incremental-owner shadow (only if accepted)
-> forward PAPER evidence
-> controlled canonical PAPER cutover (only after separate approval/evidence)
```

## Safety declaration

```text
DOC_IMPACT=DOC_ONLY_AT_BRANCH_START
STRATEGY_CHANGE=NO
READY_POLICY_CHANGE=NO
ENTRY_BEHAVIOR_CHANGE=NO
EXIT_BEHAVIOR_CHANGE=NO
PAPER_EXECUTION_CHANGE=NO
BE_CHANGE=NO
TELEGRAM_CHANGE=NO
RUNTIME_CHANGE=NO
LIVE_ORDER_CHANGE=NO
```
