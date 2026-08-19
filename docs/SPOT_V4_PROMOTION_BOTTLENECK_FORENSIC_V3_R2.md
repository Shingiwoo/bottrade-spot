# Spot V4 Promotion Bottleneck Forensic V3 R2

Status: **RESEARCH / FORENSIC ONLY / NO STRATEGY CHANGE**

R2 repairs the remaining methodology defect exposed by the first R1 VPS run. R1 correctly stopped field-wise tracker merging, but it still treated historical max-move values and legacy pre-+4 generation counts as identity checks. The R1 run demonstrated that those values are not stable identity keys for the current tracker/detector implementation.

## Exact frozen primary identity

R2 freezes the already-selected historical primary cohort by exact tracker observation identity:

```text
TUTUSDT  TUTUSDT:20260805T2200Z
REDUSDT  REDUSDT:20260806T0200Z
LAUSDT   LAUSDT:20260806T0600Z
XAIUSDT  XAIUSDT:20260805T1600Z
```

A primary observation must resolve exactly once through the canonical `tracker_rows()` path, must remain one intact tracker row, and must expose `first_4pct_at`. If an exact ID cannot be resolved, R2 fails closed.

R2 does **not** select an episode because its current `max_forward_return_pct` happens to resemble an old outcome. Outcome is future information and is no longer an identity selector.

## Legacy reconciliation is diagnostic only

The earlier forensic notes recorded:

```text
symbol   historical max-move reference   legacy pre-+4 generation reference
TUT      ~11.10%                         5
RED      ~28.36%                         5
LA       ~18.16%                         12
XAI      ~6.01%                          9
```

The R1 VPS run showed that the exact/coherent rows and the current generation detector can disagree with those references. For example, TUT exact identity resolved to the expected observation but the current detector produced four pre-+4 generations rather than five; RED's exact observation currently reports a materially different tracker max-move field.

Therefore R2 records both quantities under `legacy_reconciliation` but explicitly marks:

```text
generation_count_is_identity_gate = false
historical_max_move_is_identity_gate = false
```

A mismatch is evidence that historical definitions or mutable tracker outcomes require separate reconciliation. It is **not** permission to switch episodes and is **not** a reason to invalidate an exact cohort identity.

## Causal boundary remains strict

R2 retains the R1 causal boundary:

- generation trigger must be `<= first_4pct_at`;
- CURRENT/DYNAMIC acceptance must also occur `<= first_4pct_at`;
- later acceptance is excluded from trigger attribution and READY counts;
- later candles may be used only for ordered outcome replay after a candidate already existed before the boundary.

This keeps post-outcome data from influencing candidate selection.

## Strategy invariants

R2 changes no production behavior:

```text
EXECUTION_EFFECT       = NONE
PRODUCTION_GATE_CHANGE = NO
THRESHOLD_CHANGE       = NO
COHORT_RESET           = NO
ROOM_MINIMUM_CHANGE    = NO
RISK_POLICY_CHANGE     = NO
SMC_POLICY_CHANGE      = NO
ANTI_CHASE_CHANGE      = NO
LIVE_ORDER_CHANGE      = NO
FAIR_COLLECTOR_RESET   = NO
```

The H1 dynamic-HL comparator and H2 trigger-component formula are reused unchanged from V3. R2 changes only cohort identity and forensic interpretation.

## VPS execution safety

The forensic script may return non-zero when identity cannot be established. The operator wrapper must capture that code as diagnostic data and **must not propagate it as the SSH shell exit status**. VPS verification commands for this research branch therefore end successfully at the shell level after printing `R2_EXIT_CODE`, regardless of forensic PASS/FAIL, so a deliberate fail-closed result does not terminate the SSH session.
