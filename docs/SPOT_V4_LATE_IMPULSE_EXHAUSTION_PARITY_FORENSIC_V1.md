# SPOT V4 Late Impulse / Exhaustion Parity Forensic V1

## Status

Research-only forensic. No production policy change.

Model:

`SPOT_V4_LATE_IMPULSE_EXHAUSTION_PARITY_FORENSIC_V1`

The study follows the rejected OOS result from
`SPOT_V4_RESISTANCE_LADDER_MOMENTUM_SCORE_V1`. That score reached the 65% target
inside calibration but collapsed to AUC 0.50 and baseline precision on the 26-row
OOS set. The next question is therefore narrower: are the high-score failures
already recognizable by existing late/chase/freshness/exhaustion semantics?

## Inputs

Two pinned read-only reports are required:

1. `SPOT_V4_RESISTANCE_LADDER_MOMENTUM_SCORE_V1`
2. `SPOT_V4_RESISTANCE_LADDER_CLEARANCE_FORENSIC_V1`

The score report supplies the chronological OOS split and ordered
`TARGET4_FIRST` / `INVALIDATION_FIRST` labels. The ladder report supplies exact
source blockers and room provenance that the score report intentionally did not
copy.

Rows are joined by exact:

- symbol;
- generation number;
- normalized accepted-at timestamp.

A missing join fails closed as a row error.

Expected OOS contract from the pinned score report:

- OOS resolved generations: 26;
- TARGET4_FIRST: 14;
- INVALIDATION_FIRST: 12.

## No new score

This study does **not** fit weights or search thresholds. The previous linear
momentum-capacity score is treated as rejected by OOS.

`ladder_momentum_score >= 60` is retained only as a descriptive subset to inspect
the most obvious false positives. It has no gate effect.

## Existing blocker parity

`source_blockers` are not recomputed. They are grouped diagnostically into:

- trigger;
- freshness/staleness;
- chase/too-far/overextension;
- exhaustion/post-pump/retrace/climax;
- room/resistance;
- SMC/direction;
- risk/stop;
- support/maturity;
- volume.

The existing late-impulse source family is the union of freshness, chase, and
exhaustion blocker families.

## Production impulse-phase parity

At every exact OOS acceptance timestamp the forensic fetches only closed
5M/15M/1H candles and calls the existing production function:

`recent_impulse_phase(df_15m)`

The current production stale-continuation contract is reconstructed using the
same configured boundaries:

- phase must be `INITIAL_IMPULSE` or `ACTIVE_CONTINUATION`;
- episode must be active;
- `bars_since_peak <= MAIN_CONTINUATION_MAX_BARS_SINCE_PEAK`;
- `drawdown_from_peak_pct <= MAIN_CONTINUATION_MAX_DRAWDOWN_PCT`.

`bars_since_peak=0` is explicitly preserved as a valid fresh boundary.

The parity flag is true when either:

1. an existing source freshness/chase/exhaustion blocker was already present; or
2. the point-in-time production phase is stale; or
3. the production phase is post-pump retrace.

This parity flag is a forensic classifier only. It is not wired into READY.

## Additional point-in-time diagnostics

The report records, without creating a rule:

- 5M and 15M price distance from EMA13;
- 3/6/12-bar displacement in ATR units;
- distance from a recent local high;
- bars since the recent local high;
- latest upper-wick ratio and body ratio;
- latest volume relative to the prior-20 median;
- a descriptive `>=2.5x` volume-climax flag;
- production impulse percent;
- production bars since peak;
- production drawdown from peak.

All use closed candles at or before acceptance. No future outcome enters feature
construction.

## Group comparisons

Primary comparisons are:

- all 14 OOS TARGET4_FIRST rows;
- all 12 OOS INVALIDATION_FIRST rows.

Secondary diagnostics compare score>=60 subsets from those two groups. The
secondary subset cannot determine policy.

The report prints blocker-family prevalence, top exact blocker strings,
production stale/retrace prevalence, and medians for the point-in-time
microstructure diagnostics.

## Existing parity decision

The combined existing parity flag is evaluated as a *failure blocker*:

- precision: of flagged rows, how many are INVALIDATION_FIRST;
- failure capture: how many INVALIDATION_FIRST rows are flagged;
- winner block rate: how many TARGET4_FIRST rows would also be flagged.

Research labels:

`EXISTING_GATES_HAVE_USEFUL_EXHAUSTION_PARITY`

requires all of:

- invalidation precision >=65%;
- invalidation capture >=50%;
- winner block rate <=25%.

`PARTIAL_EXISTING_GATE_PARITY`

requires:

- invalidation precision >=60%;
- invalidation capture >=25%.

Otherwise:

`EXISTING_GATES_INSUFFICIENT_FOR_EXHAUSTION_PARITY`.

These thresholds classify evidence; they do not create a production gate.

## Decision tree after the run

If existing parity is useful, the next experiment is a counterfactual replay in
which room rearm/bypass research remains subordinate to the **existing**
execution gates. No new exhaustion engine should be built first.

If existing parity is insufficient, the next research step is to isolate
non-linear late-impulse features from the OOS failures and winners before any new
policy proposal. Weight tuning of `LADDER_MOMENTUM_SCORE_V1` remains rejected.

## Safety contract

The forensic must report:

- `read_only = true`;
- `execution_effect = NONE`;
- `production_gate_change = NO`;
- `threshold_change = NO`;
- active room threshold remains 4%;
- no risk policy change;
- no SMC policy change;
- no anti-chase policy change;
- no canonical READY creation;
- no full READY claim;
- no paper/live mutation;
- no FAIR collector reset.
