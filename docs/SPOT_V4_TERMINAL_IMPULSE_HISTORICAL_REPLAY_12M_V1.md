# SPOT V4 TERMINAL IMPULSE HISTORICAL REPLAY 12M V1

## Objective

This is a research-only, resumable 12-month historical replay for the frozen
terminal-impulse deceleration features. It asks whether the current Spot V4
high-mover continuation pipeline would have produced point-in-time accepted /
research-executable generations across a much larger historical sample, and
whether the frozen terminal features separate subsequent success from failure.

This is not a production backtest switch. The current engine explicitly rejects
`run_full_scan(... historical=True)`, so V1 preserves that invariant and
orchestrates existing point-in-time research/evaluation functions instead of
patching production full-scan behavior.

## Safety invariants

V1 is fixed to:

- `READ_ONLY = True`
- `EXECUTION_EFFECT = NONE`
- `PRODUCTION_GATE_CHANGE = NO`
- `THRESHOLD_CHANGE = NO`
- `COHORT_RESET = NO`
- `ROOM_THRESHOLD_RECOMMENDATION = KEEP_4PCT`
- `PRODUCTION_CHANGE_RECOMMENDATION = NO`
- `RESEARCH_DECISION = HISTORICAL_EVIDENCE_ONLY_NO_POLICY_DECISION`

It does not write active paper/runtime state, does not call Telegram/executor,
does not alter risk/SMC/chase/room policy, and does not reset the FAIR collector.
The explicit `--research-root` must be outside active runtime/state paths.

## Temporal separation

Default interval:

- start: `2025-08-19T14:31:19.632524+00:00`
- end exclusive: `2026-08-19T14:31:19.632524+00:00`

The end boundary equals the genuine forward-shadow cutover. Historical evidence
therefore remains strictly before the independent forward experiment.

## Frozen terminal feature contract

V1 imports the exact forward-shadow feature contract. Expected lineage hash:

`3a4735a6a3a079076c12920a661bd7325d3aeaf9c032fc1609fe4aa498b16643`

Primary features:

- `ratio_3_to_12 = displacement_3bar_atr / displacement_12bar_atr`
- `ratio_6_to_12 = displacement_6bar_atr / displacement_12bar_atr`

Secondary features:

- `gap_12_minus_3 = displacement_12bar_atr - displacement_3bar_atr`
- `gap_12_minus_6 = displacement_12bar_atr - displacement_6bar_atr`

Feature values are calculated only after historical candidate selection and
persistent acceptance. They never influence discovery, acceptance, room/risk/
SMC/chase gates, READY replay, or outcome resolution.

V1 performs no threshold sweep, classifier training, aggregate-score fitting, or
best-cutoff search.

## Universe semantics

On the first invocation, V1 freezes the currently active Binance Spot USDT
universe (excluding the same configured excluded bases). Every resumed batch
uses that immutable denominator; a listing/delisting while the replay is running
cannot silently change the experiment.

Historical pre-listing exclusion is inferred from 1h kline availability. A
frozen symbol with fewer than 25 closed historical 1h bars at a checkpoint is
not historically available at that checkpoint.

Important limitation: a symbol that traded historically but was already delisted
before the V1 universe freeze is absent. The report therefore explicitly carries
`survivorship_bias_risk = true`. V1 must not pretend that current exchangeInfo is
a complete point-in-time listing manifest.

## Point-in-time ticker reconstruction

The historical 24h ticker proxy matches the existing `ticker_from_history`
semantics:

- require 25 closed 1h candles;
- prior reference = first close;
- current price = latest close;
- quote/base volume, trade count, high and low = following 24 candles;
- no future candle is visible.

The 1h history is cached once per symbol. Discovery uses a compiled rolling
series so the same 24h statistics are not recomputed from scratch at every
15-minute checkpoint.

## From ±500 coins to candidate episodes

At each historical checkpoint V1 reconstructs the available frozen universe and
uses existing contracts to compute:

1. dynamic Main admission;
2. gainer diagnostic selection;
3. gainer persistence;
4. leader-rotation discovery;
5. Pump universe/candidate membership.

The default `HIGH_MOVER` research scope starts terminal-impulse episodes only
from `GAINER_DIAGNOSTIC` and `LEADER_ROTATION`. This is intentional: the terminal
impulse hypothesis is a high-mover continuation hypothesis, while routine Main
liquidity membership could keep hundreds of symbols continuously open and would
mix unrelated setups into this study.

`FULL_DISCOVERY` is available as an explicit sensitivity mode; it additionally
starts episodes from `MAIN_CORE` and `PUMP`. Discovery scope is immutable within
one research root.

## Gainer persistence parity

The production persistence helper rewrites its store each invocation. Replaying
~12 months at 15-minute intervals would create unnecessary disk amplification.
V1 uses an in-memory implementation of the same fields/equations (rank,
consecutive scans, gap, change acceleration, price return and bounded history).
Unit tests compare it directly with the production helper for identical input
observations.

## Episode coalescing

Expensive 5m/15m/1h/4h generation evaluation is performed per bounded discovery
episode rather than every checkpoint.

Defaults:

- checkpoint interval: 15 minutes;
- close episode after 90 minutes without selection;
- maximum episode span: 72 hours.

Episode IDs are deterministic hashes of symbol, temporal identity and discovery
sources.

## Existing V4 gates are reused

For every episode V1 reuses existing research logic:

- `detect_generation_triggers_full_horizon`
- `find_persistent_acceptance`
- `_generation_at_acceptance`
- `evaluate_generation`

Thus the accepted generation is evaluated with the existing room/risk/SMC/chase
and target geometry. The terminal feature is an observer only.

`strategy_ready_executable_shadow` is the research replay's equivalent of the
candidate having passed those existing V4 research executability gates. It does
not create a canonical production READY signal.

## Outcomes

Two outcome families are deliberately kept separate.

### +4% terminal research proxy

At acceptance, V1 freezes entry and structural invalidation and resolves the same
proxy used by the forward terminal experiment:

- `TARGET4_FIRST`
- `INVALIDATION_FIRST`
- `BOTH_SAME_BAR`
- non-binary/no-event states within the fixed 24h horizon.

### Existing canonical TP1 replay

The established generation evaluator also contributes its ordered TP1 result,
including `TP1_FIRST` and `STOP_FIRST` when available.

The final report therefore provides both:

- +4% proxy precision;
- canonical TP1 precision.

They are not merged into one denominator.

## What the report measures

Overall:

- generation count;
- persistent acceptance count;
- research-executable count;
- symbol diversity and maximum symbol concentration;
- `TARGET4_FIRST` / `INVALIDATION_FIRST` counts and precision;
- `TP1_FIRST` / `STOP_FIRST` counts and precision.

Temporal stability:

- Q1, Q2, Q3 and Q4 chronological slices;
- the same precision/count metrics in each slice.

Frozen feature diagnostics on research-executable binary +4% outcomes:

- class coverage;
- class median;
- predeclared-direction pairwise AUC for the four frozen ratio/gap features.

Risk directions are fixed before replay:

- lower ratio3/12 = higher failure risk;
- lower ratio6/12 = higher failure risk;
- higher gap12-3 = higher failure risk;
- higher gap12-6 = higher failure risk.

## Resumable phases

`preflight`
: Freeze/validate contract and universe. No historical evaluation.

`cache`
: Fetch the next bounded symbol batch into `cache_1h/*.csv.gz`.

`discover`
: Requires the complete frozen-universe cache. Reconstruct admission/discovery
  history and deterministic episodes.

`evaluate`
: Evaluate the next bounded episode batch and append generation rows.

`report`
: Requires all episodes to be evaluated. Build final historical report.

`status`
: Print resumable progress.

Artifacts under the explicit research root:

- `state.json`
- `cache_1h/<SYMBOL>_1h.csv.gz`
- `episodes.json`
- `discovery_metrics.json`
- `gainer_persistence_rebuild.json`
- `rows.jsonl`
- `report.json`

A capped smoke-validation run must use a different research root from the final
12-month replay because universe and replay contract are immutable.

## Validation boundary

Before launching the full 12-month workload, VPS validation must verify:

1. exact remote/local SHA;
2. only this script, test and document differ from the parent;
3. `py_compile` clean;
4. targeted tests with warnings as errors;
5. full repository regression with warnings as errors;
6. frozen terminal feature contract hash;
7. bounded historical smoke run in an isolated validation root;
8. active forward-shadow timer remains untouched;
9. active runtime/paper/FAIR state remains untouched.

Even if the final historical precision is high, V1 itself never recommends a
production threshold. A production/paper-policy experiment may only be designed
after this historical evidence and the independent strictly-later forward cohort
are both available and directionally consistent.
