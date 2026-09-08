# SPOT V4 — PROFILE EXIT POLICY FORENSIC V1

Date: 2026-09-08

## Classification

- `RESEARCH_ONLY`
- `RETROSPECTIVE_FIRST`
- `NO_READY_MUTATION`
- `NO_PAPER_MUTATION`
- `NO_TELEGRAM_MUTATION`
- `NO_LIVE_ORDER_CHANGE`
- `NO_MARKET_INTELLIGENCE_RESTART`

## Baseline provenance

This research branch is based on the validated Entry Planner V1.1 lineage rather than the stale mutable VPS checkout.

- baseline branch: `fix/spot-v4-entry-planner-v11-terminal-freshness-v1`
- baseline branch head at research fork: `012f5d45acff0fd1cd4beeedf507299b7f9c4bc7`
- Entry Planner V1.1 source pin: `420e2ab3b5a4e8470e60057292f314bc14490d87`
- scheduler pin: `9349d01f554cee0e44e0827b625966bf24b2a0c7`
- runtime provenance manifest commit: `0819c828bb5d9fe9f0a63e18157d5aa9e8ca1371`
- provenance verdict: `PASS_AUDITABLE_RUNTIME_PROVENANCE`

The existing Strategy Matrix, Entry Planner V1/V1.1, Macro Scalp, READY, paper signal, Telegram lifecycle, and live-order block are not modified by this research.

## Objective

Determine whether Spot V4 should continue using one universal exit policy or whether different mature market-path characters justify different exit policies.

The research explicitly separates entry/direction failure (`STOP_FIRST`) from post-TP1 trade-management opportunity (`TP1_FIRST`). Direct failures remain in total PnL accounting, but A/B/C/D/E/G are forced to the same canonical stop outcome for those rows.

## Approved policy set

Only these policies are eligible:

- `A_FULL_TP1` = 100 / 0 / 0
- `B_60_20_20` = 60 / 20 / 20 — baseline comparator
- `C_50_20_30` = 50 / 20 / 30
- `D_40_30_30` = 40 / 30 / 30
- `E_30_30_40` = 30 / 30 / 40
- `G_ADAPTIVE_TP_LADDER` = equal-weight liquidation across frozen valid targets, maximum TP10

`F_20_20_60` is removed and must not appear in selector, oracle, reports, or tests.

For B–E, the structural stop stays active until TP2. Break-even activates only on the next bar after TP2. TP3+ may tighten the runner to the previous milestone on the next bar. Existing stop/lock wins over same-bar new target evidence.

## Management-independent movement labels

Labels come from raw 5m path plus frozen target geometry, not from old management outcomes.

Primary families:

- `DIRECT_FAILURE`
- `SHORT_CONTINUATION`
- `MULTI_STAGE_RUNNER`
- `SWING_DELAYED_RUNNER`
- `MAJOR_EXPANSION`

TP1-only paths are refined into:

- `TP1_ONLY_NO_FOLLOW_THROUGH_STOP_GIVEBACK`
- `TP1_ONLY_NO_FOLLOW_THROUGH_ENTRY_GIVEBACK`
- `TP1_ONLY_NO_FOLLOW_THROUGH_STALL`
- `TP1_ONLY_HOLDING_STRENGTH`

The split uses structural stop, entry, TP1, post-TP1 low and horizon-end close. This prevents the circular rule `old runner stopped -> market was TP1-only`.

## Raw path acquisition and denominator integrity

The exit forensic fetches only the required market path:

- `5m`
- paginated Binance historical klines
- trigger through 168h research horizon
- maximum 20,000 rows per symbol request

Every finalized/scored `TP1_FIRST` or `STOP_FIRST` settlement is an expected replay row. Missing rows must appear in `exclusions` with an explicit reason. Promotion review is blocked unless coverage is 100%.

## Causal selector

The first causal selector uses only fields available by TP1:

- frozen target profile
- frozen target depth
- time to TP1
- pre-TP1 MAE in R

Chronological split is 70% train / 30% holdout. Sparse cells use hierarchical shrinkage:

`full key -> profile/depth/speed -> profile/depth -> profile -> global`

Future-outcome movement labels are oracle/research labels only and are never legal production decision inputs.

## Oracle handling

`oracle_profile_policy` and `oracle_trade_policy` are hindsight-only ceilings. `DIRECT_FAILURE` is reported as `INVARIANT_CANONICAL_STOP`, not as a choice among A/B/C/D/E/G.

## Promotion rule

No policy is promoted by this task. At most, the report can recommend `CONTINUE_TO_FORWARD_PROFILE_EXIT_SHADOW_DESIGN` when:

- finalized/scored resolved coverage is 100%
- TP1 sample is at least 30
- profile oracle materially beats B
- chronological causal holdout also beats B
- frame errors/exclusions are zero or explicitly resolved

Otherwise the universal baseline remains unchanged.

## Safety boundary

This task must not mutate strategy thresholds, Entry Planner, READY, active paper settlements, Telegram lifecycle, paused Market Intelligence, Futures, or live Binance order capability.
