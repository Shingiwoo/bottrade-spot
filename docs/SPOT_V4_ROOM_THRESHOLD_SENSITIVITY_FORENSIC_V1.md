# Spot V4 Room Threshold Sensitivity Forensic V1

Status: **RESEARCH / FORENSIC ONLY / NO ACTIVE THRESHOLD CHANGE**

This forensic follows the validated `SPOT_V4_PROMOTION_BOTTLENECK_FORENSIC_V3_R2` exact-identity replay. The user-proposed question is whether the current 4% room minimum should be tested against 3% and 2%. This tool answers that as a counterfactual sensitivity study only; it does not mutate production configuration or active PAPER.

## Why this is not a blind `4 -> 3 -> 2` string replacement

The current room contract has two layers:

1. `support_resistance.recompute_support_resistance()` computes nearest-resistance room and `room_gate_pass` against `SNR_MIN_ROOM_TO_RESISTANCE_PCT` (4% in the current configuration). If there is no active resistance, the authoritative S/R contract treats room as passing even though `nearest_resistance_room_pct` is `None`. If price is inside an active resistance zone, room fails.
2. `GENERATION_REARM_V2` consumes an adapter-normalized room payload and also requires a numeric room value unless an open-room adapter maps the no-resistance case to the policy-equivalent minimum.

The validated R2 output contains many `ROOM_PCT_REQUIRED` blockers. Source inspection shows a potential adapter mismatch: `_room_for_rearm()` recognizes open room only from a `room_state` string, while the current S/R output exposes `room_gate_pass`, `nearest_resistance`, `inside_active_resistance`, and `nearest_resistance_room_pct`, but does not visibly emit that `room_state` field. Therefore a source S/R pass with no numeric nearest-resistance room can become `ROOM_PCT_REQUIRED` downstream.

V1 separates this adapter issue from threshold sensitivity so lowering the threshold cannot accidentally mask an implementation defect.

## Inputs

The tool consumes a completed R2 JSON report and fails closed unless:

- model is `SPOT_V4_PROMOTION_BOTTLENECK_FORENSIC_V3_R2`;
- primary identity integrity passed;
- frame error list is empty;
- TUT, RED, LA, and XAI are present.

No Binance refetch is required. Exact R2 generation and ordered replay evidence are reused.

## Counterfactual policies

Default thresholds:

```text
4.0%  baseline sensitivity
3.0%  moderate relaxation
2.0%  stress relaxation
```

For each accepted CURRENT generation:

- all non-room blockers are preserved;
- room provenance blockers such as recompute-required, generation mismatch, and pre-trigger evidence remain fail-closed;
- `ROOM_PCT_REQUIRED` is removed only when the source room contract already says `room_valid=True` while numeric room is absent;
- a numeric `ROOM_BELOW_MIN:x<4` can clear only when `x >= tested threshold`;
- `ROOM_INVALID_CURRENT_GENERATION` clears only when the source contract already passes without numeric room or the numeric room passes the tested threshold;
- zero room is never rescued by 2%/3% and therefore safely keeps inside-resistance-like cases blocked.

The result is called `threshold_only_candidate`, not canonical READY. The tool creates no READY and does not rewrite source `strategy_ready_executable_shadow`.

## Candidate selection and outcome

Generation-level sensitivity is reported for every accepted generation. For symbol-level outcome comparison, the earliest qualifying generation is selected by acceptance timestamp without using future outcome. Its existing ordered TP1 replay state is then summarized as `TP1_FIRST`, `STOP_FIRST`, or other replay state.

Primary exact false-negative cohort and latest coherent controls are reported separately. Controls are pressure indicators, not equivalent positive/negative labels.

## Interpretation

The key comparison is not merely candidate count:

```text
4% corrected-adapter baseline
vs
3% incremental primary recovery and control pressure
vs
2% incremental primary recovery and control pressure
```

A useful threshold relaxation would need to add materially more primary recovery than control pressure and preserve acceptable ordered TP1/STOP quality. If most improvement already appears at the corrected 4% baseline, the root issue is adapter semantics rather than the 4% threshold itself. If 3% adds clean TP1-first primary cases with limited control pressure, 3% becomes the preferred next shadow candidate. If only 2% adds recovery but also materially increases control pressure or STOP_FIRST outcomes, 2% should be rejected.

## Invariants

```text
READ_ONLY                    = TRUE
EXECUTION_EFFECT             = NONE
PRODUCTION_GATE_CHANGE       = NO
THRESHOLD_CHANGE             = NO
ROOM_THRESHOLD_ACTIVE_CHANGE = NO
ACTIVE_PAPER_CHANGE          = NO
LIVE_ORDER_CHANGE            = NO
FAIR_COLLECTOR_RESET         = NO
```

No promotion decision should be made from software tests alone. The VPS replay against the exact validated R2 artifact is the required evidence.
