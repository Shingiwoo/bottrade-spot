# SPOT V4 Target-Aware Room Shadow V1 — Deployment Evidence

## Deployment

```text
MODEL=SPOT_V4_TARGET_AWARE_ROOM_SHADOW_V1
SCHEMA_VERSION=1.0.0
FEATURE_MERGE_SHA=128fd5966a24b39c9d8d9e47a17ce09d5bfad66e
GIT_BLOB=01d1cac179b08d3840a3fd939811ba1283cfe4ea
RUNTIME_BLOB=01d1cac179b08d3840a3fd939811ba1283cfe4ea
RUNTIME_PARITY=PASS
EXECUTION_EFFECT=NONE
```

Runtime path:

```text
/home/coin_screener_v4_0_0_rc1_1/app/screener_v33/spot_v4/target_aware_room_shadow_v1.py
```

Receipt:

```text
/mnt/spot/ext/tmp/spot_v4_target_aware_room_shadow_128fd596.deploy.receipt.txt
```

## Initial read-only cohort comparison

The first bounded comparison used the existing pre-READY quality evidence without mutating any production state.

```text
EVALUATED_PRE_READY=1831
VALID_GEOMETRY=1503
PASS_BOTH=214
BLOCK_BOTH=1247
WOULD_RESCUE_FIXED4=31
WOULD_REJECT_FIXED4=11
OPEN_ROOM_DEFER_TARGET_CONSTRUCTION=179
ROOM_SUPPORTS_MIN_RR=66
ROOM_CANNOT_SUPPORT_MIN_RR=1258
```

Interpretation:

- the data does **not** support replacing 4% with another fixed percentage;
- 31 valid-geometry observations were blocked by the fixed 4% rule even though finite resistance room could support the existing 2R minimum under their structural stop;
- 11 valid-geometry observations passed fixed 4% but would fail a risk-normalized 2R room requirement because their structural stops were wider;
- therefore a target/risk-aware room policy can be both less restrictive for tight-risk setups and more restrictive for wide-risk setups;
- these are classification counts, not outcome/performance evidence and not authorization to promote the policy.

## Safety invariants

```text
PRODUCTION_MIN_ROOM_PCT=4.0_UNCHANGED
PRODUCTION_PUMP_TP1_MIN_PCT=4.0_UNCHANGED
READY_MUTATION=NO
RISK_CHANGE=NO
SMC_CHANGE=NO
ANTI_CHASE_CHANGE=NO
TELEGRAM_CHANGE=NO
LIVE_ORDER_CHANGE=NO
```

The active fixed production room/TP1 gates remain unchanged until forward outcome evidence supports a separately versioned production migration.

## Next evidence gate

The `WOULD_RESCUE_FIXED4` and `WOULD_REJECT_FIXED4` cohorts must be joined to causal outcomes and compared on TP1-first, direct-SL, MFE, MAE, expectancy, entry timing and profile/strategy before any canonical policy change.
