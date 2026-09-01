# Spot V4 Target Intelligence V2.1 — Namespaced Feature Plumbing V6.1

## Status

GIT PREPARED / NOT DEPLOYED

## Baseline reconciliation

Canonical Git PAPER at:

```text
e309d2a68893f25236268b184fa107cf2fd5ad9f
```

was behind the currently validated runtime PAPER.

Validated runtime PAPER:

```text
001d98e6b0f433a0185f11d7022ec77e956f0f28af2ed31836ac35dcd8a808f1
```

Runtime-vs-Git forensic proved that the runtime contains validated
scheduler point-in-time observability, evaluation throughput observability,
Dynamic Multi-TP V5.1, and READY persistence bridge V5.2 that were absent
from the Git copy.

The first commit in this branch therefore reconciles the validated runtime
PAPER owner into Git before applying V6.1.

## V6.1 purpose

Persist Target Intelligence V2 features under the isolated namespace:

```text
target_intelligence_v2_features
```

The namespace contains:

```text
ATR15M
ATR15M percentage
full point-in-time support/resistance
observed_at
source provenance
```

The current V1 target engine continues consuming the legacy
`support_resistance` field unchanged.

## Counterfactual evidence

```text
SNAPSHOT_PAIR_COUNT=102

ATR_POSITIVE_COUNT=102/102
SNR_AVAILABLE_COUNT=102/102
FRAME_ERROR_COUNT=0

V1_GEOMETRY_CHANGED_IF_FULL_SNR_INJECTED=13
V1_TP1_DRIFT_COUNT=0

DECISION:
FULL S/R MUST NOT REPLACE LEGACY SUPPORT_RESISTANCE.
```

## V8 acceptance

```text
LEGACY_SUPPORT_RESISTANCE_INVARIANT=PASS
FULL_SNR_NAMESPACE=PASS
ATR15M_NAMESPACE=PASS

LIVE_NAMESPACE_PROPAGATION=PASS
LIVE_TOP_LEVEL_ATR_NOT_INJECTED=PASS

V1_TARGET_GEOMETRY_INVARIANT=PASS
V1_NAMESPACE_IGNORED=PASS

PAPER_NAMESPACE_PROJECTION=PASS
PAPER_NAMESPACE_CACHE_INDEPENDENT=PASS
PAPER_LEGACY_SNR_NOT_PROJECTED=PASS
PAPER_TP1_UNCHANGED=PASS

V2_NAMESPACE_ADAPTER=PASS
V2_FULL_SNR_CONSUMABLE=PASS
V2_ATR_CONSUMABLE=PASS
V2_TP1_PRESERVED=PASS
```

## Hashes

```text
R4=de34301999e16067603ac945938a17a8c22b89be39f5225cdc3f8c0be28fadcb
LIVE=ecd846d8b485f8045fcda3c02b9400773381c5b785da55e6ecc9b6c85c17839b
PAPER=3d0403d0a4d93caf56370f5f2793c95a005f1c409c544593981ddb61eb462ee7
```

## Explicit non-changes

```text
TP1_POLICY_CHANGE=NO
ROOM_4PCT_CHANGE=NO
READY_QUALIFICATION_CHANGE=NO
RISK_CHANGE=NO
SL_CHANGE=NO
SMC_CHANGE=NO
ANTI_CHASE_CHANGE=NO
SCHEDULER_CHANGE=NO
LIVE_ORDER_CHANGE=NO
HISTORICAL_FROZEN_MUTATION=NO
```

## Active owner relationship

```text
runtime spot_v4_paper_rearm_rc1.py
        |
        +-- DEFAULT_GIT_ROOT=/home/bottrade-spot-sync
                |
                +-- spot_v4_live_rearm_shadow_v1.py
                        |
                        +-- R4 evaluator
```

Therefore deployment must keep Git R4/LIVE and runtime copies in parity.
