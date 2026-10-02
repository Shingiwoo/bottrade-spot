# Spot V4 — P1.1R / P1.2R Evidence Semantics Repair V2

Status: **SOURCE COMPLETE / EVIDENCE-ONLY / PENDING EXACT-SHA RUNTIME CUTOVER**
Date: **2026-10-02**
Roadmap: `docs/plans/SPOT_V4_PRIMARY_OBJECTIVE_RESEARCH_ROADMAP_V1_20261002.md`

## Scope

This repair implements the bounded evidence fixes required before P1.3:

```text
P1.1R = actual-fill capture semantics
P1.2R = exact decision reconciliation
```

It does not change canonical admission, READY, PAPER position management,
Telegram, BE, or LIVE-order behavior.

## P1.1R — actual-fill capture

The existing immutable-plan outcome remains untouched for audit compatibility.
The forward-quality artifact now adds:

```text
planned_entry
actual_fill
fill_vs_planned_entry_pct
planned_tp1
tp1_remaining_from_actual_fill_pct
structural_invalidation_from_actual_fill_pct
minimum_capture_floor_pct
minimum_capture_floor_met_at_fill
plan_geometry_consumed_at_fill
post_fill_tp1_hit
```

Aggregate `actual_fill_capture` separately reports realistic remaining capture
from the PAPER fill. A plan-target touch is therefore no longer implicitly
treated as equivalent to +4% capturable move from actual fill.

This observer is descriptive only. It does not reject or reprice a plan.

## P1.2R — exact decision reconciliation

False-negative registration remains immutable.

New registrations retain:

```text
classification
initial_classification
initial_decision_id
initial_decision_action
registration_at
```

The analysis layer adds a separate overlay:

```text
analysis_classification
reconciled_decision_status
reconciled_decision_id
reconciled_decision_action
reconciled_at
decision_latency_from_registration_seconds
```

Reconciliation key is exactly:

```text
generation_id + fast_strength_episode_id
```

Guards:

```text
symbol-only rebind                    = forbidden
immutable registration rewrite       = forbidden
outcome fields used for reconciliation = false
pre-registration decision             = rejected
ambiguous exact key                    = unresolved
```

Legacy `classification` and legacy summaries remain available. Horizon
summaries additionally expose `by_analysis_classification` for corrected
research interpretation.

## Validation

Isolated source validation on control-plane:

```text
focused regression = 19 / 19 PASS
same-symbol different-generation reconciliation = BLOCKED / PASS
immutable initial classification = PRESERVED / PASS
actual-fill consumed geometry case = PASS
outcome feedback to reconciliation = NONE
```

Official Binance Spot account/order documentation was checked on 2026-10-02.
This repair does not add or alter Binance requests; PAPER fill evidence remains
internal research evidence.

## Authority boundary

```text
DECISION_AUTHORITY = NONE
EXECUTION_EFFECT = NONE
ADMISSION_CHANGE = NO
QUALITY_THRESHOLD_CHANGE = NO
READY_MUTATION = NO
PAPER_MANAGEMENT_CHANGE = NO
TELEGRAM_MUTATION = NO
BE_MUTATION = NO
LIVE_ORDER_CHANGE = NO
NEW_SCHEDULER = NO
NEW_MARKET_REQUEST = NO
```

## Next

After exact-SHA production parity and first natural-cycle acceptance:

```text
P1.1R/P1.2R = COMPLETE
P1.3 = PRIMARY consumed-plan STOP forensic
P1.4 = continue to >=30 resolved 6h
```


## Runtime closeout — 2026-10-02

```text
FINAL_STATUS = PASS_P1_EVIDENCE_SEMANTICS_R2_EXACT_SHA_CUTOVER
DEPLOY_SHA   = 85c4dc75f9d9d1ffe0b5da5b8e85d77c2dad7e4c
focused regression = 19/19 PASS
runtime source parity = 3/3 PASS
runtime py_compile = PASS
service restart = NO
scheduler change = NO
```

First natural Signal Dev cycle:

```text
evaluated_at = 2026-10-02T04:48:46.216292Z

FAST Admission schema = 1.2.0
actual-fill rows = 49
median fill markup = +2.137735%
median TP1 remaining from fill = +2.172473%
capture floor >=4% = 12 / 49
plan geometry consumed at fill = 4 / 49
reported TP1 = 31
reported TP1 with >=4% remaining from fill = 5

FAST False-Negative schema = 1.2.0
registered = 4120
exact reconciled decisions = 5
legacy DECISION_MISSING = 1881
analysis DECISION_MISSING = 1876
symbol-only rebind = false
outcome fields in reconciliation = false
```

The five exact reconciliations prove the overlay is operating prospectively
without rewriting historical registration classification.

P1 status after runtime acceptance:

```text
P1.1R = COMPLETE / ACTIVE EVIDENCE
P1.2R = COMPLETE / ACTIVE EVIDENCE
P1.3  = NEXT — PRIMARY consumed-plan STOP forensic
P1.4  = KEEP_SHADOW; resolved 6h = 0 / 30
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_P1_EVIDENCE_SEMANTICS_R2-85c4dc75-20261002T044814Z/deploy.receipt.json
```

Authority remains unchanged: no admission threshold change, READY mutation,
PAPER-management mutation, Telegram mutation, BE mutation, or LIVE-order change.
