# Spot V4 TP1 Causal Observability V1

Status: FORWARD OBSERVABILITY / EXECUTION_EFFECT=NONE

## Purpose

Build point-in-time features at the first TP1 event so Profile Exit Policy A/B/C/D/E/G can later be selected causally rather than from hindsight outcome labels.

This layer does not mutate strategy qualification, READY, entry geometry, risk, TP ladder, paper execution, Telegram, or live orders.

## Native structure provenance

Every new eligible paper signal may carry `structure_provenance` with:

- first_choch_tf / at / price / level / event_id
- first_bos_tf / at / price / level / event_id
- entry_trigger_tf / entry_trigger_type
- secondary_configured_tf
- secondary_confirmation_tf / type / at / price
- waited_for_secondary_confirmation
- structure_provenance_complete
- missing_provenance_fields / provenance_errors

Configuration is not counted as confirmation. All structural timestamps must be <= decision_at.

### CONTINUATION_V4 contract

The canonical generation detector is closed-candle and uses a 5m breakout trigger. `structure_valid` also requires 15m EMA13 acceptance. Therefore forward provenance records:

- entry_trigger_tf = 5m
- entry_trigger_type = CLOSED_5M_BREAKOUT
- secondary_configured_tf = 15m
- secondary_confirmation_tf = 15m when the acceptance is actually present
- secondary_confirmation_type = EMA13_15M_ACCEPTANCE
- waited_for_secondary_confirmation = true

No 1h confirmation is invented. Statistics about 1h BOS/confirmation must come from native provenance, not chart inference.

The SMC evaluator now retains the already-computed point-in-time `internal_execution` (5m) and `setup_structure` (15m) event channels. The feed serializes them through the structure provenance builder. Qualification scores/gates are unchanged.

### Identity bridge

Legacy CONTINUATION_V4 predates the FAST/MEDIUM/SWING matrix and entry planner identity fields. To make the causal dataset usable without pretending these fields were historically native:

- lane = FAST
- lane_source = LEGACY_CONTINUATION_TF_CONTRACT_BRIDGE_V1
- lane_native = false
- entry_type = CURRENT_PRICE
- entry_type_source = LEGACY_CONTINUATION_ACCEPTANCE_BRIDGE_V1
- entry_type_native = false

The lane bridge follows the deployed timeframe contract: 5m entry trigger with 15m setup/confirmation. Entry type follows the generation-acceptance geometry, where entry_reference is frozen at the accepted generation rather than a future pending retest.

MACRO_SCALP_V1 records:

- lane = FAST
- lane_source = MACRO_SCALP_STRATEGY_CONTRACT_V1
- lane_native = true
- entry_type = CURRENT_PRICE
- entry_type_source = MACRO_SCALP_FORWARD_FILL_CONTRACT_V1
- entry_type_native = true

## TP1 causal feature snapshot

The immutable TP1 sidecar freezes only information with source timestamp <= TP1_AT, including:

- lane + strategy
- Rise Profile
- entry type
- time_to_TP1
- pre-TP1 MAE/MFE and R multiples
- path efficiency
- relative strength vs BTC
- volume persistence/decay
- BTC event-time context
- USDT.D event-time context
- remaining room / next resistance
- CHoCH/BOS provenance
- EMA acceptance
- momentum velocity/decay/exhaustion

Existing snapshots are reused before any market fetch. `NATIVE_FORWARD` requires an explicit activation watermark and skips TP1 events before it.

## USDT.D event-time join

The TP1 sidecar now consumes the existing causal archive:

`research/spot_v4_macro_context_v1/usdt_d_history.jsonl`

Join contract:

- latest sample with sample_at <= TP1_AT
- max sample age = 15 minutes
- future samples are excluded
- stale samples fail closed
- delta 15m, 1h, and 4h are computed from historical samples at or before the relevant lookback target
- detection-time USDT.D is never substituted for TP1-time evidence

Historical QKC positive control (TP1 2026-09-08T05:22:00Z) resolved a sample at 05:17:19.875233Z, age 4.668746 minutes, with future_leakage=false.

## Forward activation

Forward watermark:

`2026-09-08T07:59:03Z` / `2026-09-08 14:59:03 WIB`

At the data audit around 08:57 UTC:

- total paper signals: 64
- decisions after watermark: 1
- TP1 events after watermark: 0
- native-forward TP1 snapshots: 0

Therefore the dataset is NOT sufficient to train or promote TP1 Exit Policy Selector V2.

## P2 data-readiness gate

Do not train/publish a causal selector from the forward cohort until all of these are met:

1. Native-forward TP1 snapshots >= 60 for an initial model-development pass.
2. At least 3 chronological evaluation windows with >= 15 TP1 events each.
3. `future_leakage_detected = false` for 100% of accepted snapshots.
4. Core causal completeness >= 98%.
5. Structure provenance completeness >= 95% for signals whose producer exposes native structural events.
6. Lane and entry type present for 100% of newly produced CONTINUATION_V4 and MACRO_SCALP_V1 signals, with provenance indicating native vs bridge mapping.
7. USDT.D TP1-time availability >= 95%; missing/stale samples remain explicit, never imputed from future/detection data.
8. Comparison remains against both A=100/0/0 and B=60/20/20, using walk-forward evaluation.

These are research readiness gates, not production promotion criteria. Promotion requires additional forward shadow evidence and stable risk-adjusted uplift.

## Safety invariants

- READY mutation: NO
- Strategy mutation: NO
- Paper execution mutation: NO
- Telegram mutation: NO
- Live order change: NO
- Exit policy mutation: NO
- Market Intelligence restart: NO
- Futures mutation: NO
