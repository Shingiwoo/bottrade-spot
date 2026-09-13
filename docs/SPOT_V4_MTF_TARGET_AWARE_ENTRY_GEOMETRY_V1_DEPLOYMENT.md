# SPOT V4 MTF Target-Aware Entry Geometry V1 — Deployment Evidence

## Deployment identity

```text
MODEL=MTF_TARGET_AWARE_ENTRY_GEOMETRY_V1
BRIDGE=SPOT_V4_MTF_ENTRY_REQUALIFICATION_BRIDGE_V1
FEATURE_PR=63
FEATURE_MERGE_SHA=092142dd9f860cfd285a81e007c735136b21bbb3
READY_RECOMPUTE_PR=65
READY_RECOMPUTE_MERGE_SHA=3375ab833b00aedb26dd4cd05899a0900e17e9aa
CURRENT_MAIN_AT_EVIDENCE=6e0af9b51e9e44bb62b64aa678a977862ff0e5e4
BRIDGE_SCHEMA_VERSION=1.1.1
```

The migration is scoped to `MTF_LIFECYCLE_V2` `ENTRY_CANDIDATE` requalification only. Legacy/non-MTF continuation retains the existing fixed 4% contract.

## Runtime parity

```text
BRIDGE_GIT_BLOB=7bd77cb520270be81ae7774775f3866a32c33a86
BRIDGE_RUNTIME_BLOB=7bd77cb520270be81ae7774775f3866a32c33a86
BRIDGE_RUNTIME_SHA256=5840c32300aabf55cd814c62c8467d176fb6338aacb6f50f1a8bbaa877dc57ed
BRIDGE_PARITY=PASS
LIVE_REARM_GIT_BLOB=b99de69f53299c7f10a765cd95d5d7cc75778ed3
LIVE_REARM_RUNTIME_BLOB=b99de69f53299c7f10a765cd95d5d7cc75778ed3
LIVE_REARM_RUNTIME_SHA256=de0cbd0e372ac77997fcf3d71ec0becc56e978d038c8f8c0237bf2da32abd6a7
LIVE_REARM_PARITY=PASS
```

Deployment receipt: `/mnt/spot/ext/tmp/spot_v4_mtf_target_aware_entry_geometry_3375ab83.deploy.receipt.txt`.

## Target-aware MTF geometry

For a causally valid MTF-V2 `ENTRY_CANDIDATE`:

```text
structural_risk_pct = (entry - invalid_below) / entry * 100
required_tp1_edge_pct = structural_risk_pct * 2R
TP1 = entry + (entry - invalid_below) * 2
finite-room PASS = nearest active resistance room >= required_tp1_edge_pct
```

Open room remains eligible. Inside-resistance, missing structural geometry, and finite room that cannot support 2R fail closed.

The downstream generation-rearm contract still exposes a fixed-4% numeric room field. For MTF-only setups that pass target-aware geometry with actual finite room below 4%, a labelled compatibility adapter may present `4.0` to that legacy numeric interface while preserving actual room and required room in provenance. Global fixed-4% constants are not changed and the adapter is never applied to non-MTF generations.

## Autonomous owner evidence

Evidence file: `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_d4e10t2c8_final_runner/completion-20260913T075001Z-464563.json`.

Observed at `2026-09-13T07:50:15.322821+00:00`:

```text
BRIDGE_SCHEMA_VERSION=1.1.1
ACTIVE_ENTRY_CANDIDATE_COUNT=3
UNIVERSE_ADDED_COUNT=3
TRIGGER_REQUALIFIED_COUNT=1
READY_QUALIFIED_COUNT=0
AUTHORITY=TRIGGER_REQUALIFICATION_ONLY
```

This proves the autonomous owner loaded bridge schema 1.1.1, admitted active MTF entry candidates into the bounded V4 universe, and performed causal requalification. `READY_QUALIFIED_COUNT=0` is a cohort result, not a deployment failure: final persistent-acceptance, support, risk/SL, SMC, freshness and anti-chase gates remain authoritative.

A later autonomous cycle at `2026-09-13T09:15:15.217089+00:00` still reported schema `1.1.1`, zero runtime errors and zero active MTF candidates at that exact cycle; no READY was fabricated from an empty cohort.

## Safety invariants

```text
SCOPE=MTF_LIFECYCLE_V2_ENTRY_CANDIDATE_ONLY
LEGACY_FIXED4_GLOBAL_CHANGE=NO
DIRECT_MTF_TO_READY=NO
CANONICAL_READY_OWNER=PRESERVED
PERSISTENT_ACCEPTANCE_RELAXED=NO
SUPPORT_MATURITY_RELAXED=NO
RISK_CAP_RELAXED=NO
STOP_SAFETY_RELAXED=NO
SMC_RELAXED=NO
DATA_FRESHNESS_RELAXED=NO
ANTI_CHASE_RELAXED=NO
TELEGRAM_TOPIC_CHANGE=NO
LIVE_ORDER_CHANGE=NO
```

The user-facing lifecycle remains `DETEKSI AWAL -> PEMANTAUAN -> MTF ENTRY_CANDIDATE -> canonical final qualification -> CANONICAL READY / SIGNAL ENTRY`. Target-aware geometry changes only the MTF TP1/room coupling; it does not convert an MTF candidate directly into Signal Entry.
