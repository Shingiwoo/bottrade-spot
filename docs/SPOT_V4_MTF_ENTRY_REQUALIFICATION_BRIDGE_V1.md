# Spot V4 MTF Entry Requalification Bridge V1

## Purpose

Close the deterministic gap between `MTF_LIFECYCLE_V2` and the existing V4 entry planner without granting the MTF bridge independent READY or execution authority.

```text
DETEKSI AWAL
  -> PEMANTAUAN
  -> MTF ENTRY_CANDIDATE
  -> V4 requalification
  -> existing safety/confirmation gates
  -> downstream shadow/paper qualification when all gates pass
```

## Accepted MTF evidence

The bridge accepts only an active, non-terminal `ENTRY_CANDIDATE` whose latest stage is `ENTRY_REFINEMENT_15M` or `W3_ENTRY_CANDIDATE`. Default candidate age is bounded to 90 minutes. Evidence must causally precede the V4 decision time; future evidence is rejected.

## Authority boundary

The bridge may requalify `trigger_valid` and reconstruct structural target geometry, but it cannot create canonical READY, bypass persistent continuation acceptance, change position ownership, or issue live orders.

The following remain independent gates/authorities:

- support validity and maturity;
- structural risk and stop safety;
- SMC direction;
- data freshness;
- anti-chase;
- current active-resistance containment;
- downstream canonical READY ownership;
- BE/exchange execution authority.

## Room/target policy — current contract

The previous bridge coupled finite room to TP1 2R and could reject a candidate when finite resistance distance was smaller than the constructed TP1 edge. That is no longer the admission contract.

Current policy:

```text
TARGET_AWARE_POLICY=MTF_TARGET_AWARE_ENTRY_GEOMETRY_V2
ROOM_GATE_POLICY=INSIDE_ACTIVE_RESISTANCE_ONLY
ROOM_DISTANCE_HARD_GATE=FALSE
```

Structural risk still constructs TP1 at 2R for the counterfactual plan. Finite resistance distance remains recorded as telemetry:

```text
FINITE_ROOM_MISSING_OBSERVATIONAL
FINITE_ROOM_BELOW_TP1_2R_OBSERVATIONAL
FINITE_ROOM_COVERS_TP1_2R
OPEN_ROOM_NO_ACTIVE_RESISTANCE
```

But finite distance alone does not block requalification.

`INSIDE_ACTIVE_RESISTANCE` remains a hard block. Textual failures containing `INSIDE_ACTIVE_RESISTANCE` are never stripped even if a separate finite-room field appears favorable.

The bridge no longer manufactures a legacy 4% proxy for open room or for finite room below historical thresholds. `nearest_resistance_room_pct` preserves the actual observed value.

## Discovery bridge

Active candidates may be prioritized into the existing bounded V4 scan universe, including symbols not yet prioritized by the legacy discovery lane. The scan cap remains unchanged. A bounded pre-candidate lookback is used so V4 can reconstruct causal generations; outcome data is not used for candidate selection.

## Telegram contract

No new Telegram READY authority is created. `ENTRY_CANDIDATE` remains monitoring/research evidence until downstream qualification completes.

## Safety

```text
EXECUTION_EFFECT=NONE
LIVE_ORDER_CHANGE=FALSE
RISK_POLICY_CHANGED=FALSE
SUPPORT_POLICY_CHANGED=FALSE
SMC_POLICY_CHANGED=FALSE
ANTI_CHASE_POLICY_CHANGED=FALSE
PERSISTENT_ACCEPTANCE_POLICY_CHANGED=FALSE
```

The parity change removes stale finite-distance hard gates only. It does not weaken active-resistance containment or downstream execution controls.
