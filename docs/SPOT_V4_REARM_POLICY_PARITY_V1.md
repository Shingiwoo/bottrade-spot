# SPOT V4 Rearm / Requalification Policy Parity V1

Date: 2026-09-16

## Scope

This repair aligns fresh-generation Rearm and MTF requalification with the current Planner/Promotion room semantics without changing canonical READY or BE execution authority.

Branch:

```text
fix/rearm-policy-parity-v1
```

Code paths:

```text
screener_v33/spot_v4/generation_rearm_v2.py
screener_v33/spot_v4/mtf_entry_requalification_bridge_v1.py
```

Regression paths:

```text
tests/test_spot_v4_generation_rearm_v2.py
tests/test_spot_v4_rearm_policy_parity_v1.py
tests/test_spot_v4_persistent_promotion_policy_v5.py
```

## Root cause

Planner/Promotion had already moved to an inside-active-resistance structural hard gate, while two older paths still encoded finite resistance distance as an admission veto:

```text
generation_rearm_v2:
  finite room < 4% -> hard block

MTF requalification:
  finite room < constructed TP1 2R edge -> hard block
```

This could cause a valid fresh generation to inherit an obsolete geometry policy even though the prior blocked generation itself remained correctly immutable.

## Repaired contract

```text
OLD GENERATION
  -> remains immutable / historical
  -> never revived

FRESH GENERATION
  -> requires different generation ID
  -> requires evidence newer than prior block
  -> requires fresh structure/base
  -> requires EMA13 persistence / continuation acceptance
  -> revalidates support, risk, stop, SMC, freshness, anti-chase and CVD
  -> requires fresh S/R evidence
  -> hard blocks only active-resistance containment for room semantics
```

Room semantics:

```text
finite resistance distance -> observational
legacy 4% minimum          -> observability reference only
TP1 2R construction        -> preserved
INSIDE_ACTIVE_RESISTANCE   -> hard block preserved
```

## Legacy compatibility evidence

Read-only runtime audit across retained S/R snapshots:

```text
TOTAL_REVIEWED_SNAPSHOT_ROWS=956
INSIDE_ACTIVE_RESISTANCE_COUNT=371
INSIDE_WITH_ROOM_ZERO=371
INSIDE_WITH_POSITIVE_ROOM=0

LEGACY_ROOM_GATE_FALSE_NOT_INSIDE_COUNT=303
LEGACY_FALSE_NOT_INSIDE_WITH_POSITIVE_ROOM=303
LEGACY_FALSE_NOT_INSIDE_WITH_ZERO_OR_MISSING_ROOM=0
```

Compatibility rule:

```text
legacy room_valid=false + positive finite room
  -> finite-distance observation, not containment

legacy room_valid=false + zero/missing room + no explicit containment marker
  -> fail closed as ROOM_STATE_UNVERIFIED_CURRENT_GENERATION
```

This preserves fail-closed behavior where legacy payloads cannot prove that an entry is outside active resistance.

## Test environment

The runtime venv initially had application dependencies but no pytest. A direct pytest install into the runtime venv was attempted and rejected by filesystem permissions; no sudo/root escalation was used.

Pytest was instead installed into a writable staging-only target and invoked with the existing runtime Python/dependencies through `PYTHONPATH`.

```text
PYTEST_VERSION=9.1.1
RUNTIME_VENV_WRITE=NO
SERVICE_RESTART=NO
SYSTEMD_MUTATION=NO
CRON_MUTATION=NO
```

Selected policy-parity pytest result:

```text
24 passed
0 failed
```

Tracked broader Rearm/MTF regression result:

```text
51 passed
0 failed
```

Additional direct regression harness result before pytest installation:

```text
33 passed
0 failed
```

## Exact source parity

Staging source hashes before Git tree construction:

```text
generation_rearm_v2.py
  SHA256=dae8f44dcc298f69c07bb077b834372fedf384848a03fda3e17ca12cfbd2e93a
  GIT_BLOB=ed6aed0f2e21ec880737434453f17e7c300187a6

mtf_entry_requalification_bridge_v1.py
  SHA256=ac5f25b4efe14349d6c85f29cab6f2042f7bb2a1c8ca311560bdf331870df67d
  GIT_BLOB=b63319b8de7007736e02f79f08158f8edefaa9d9
```

Regression blobs:

```text
test_spot_v4_generation_rearm_v2.py
  GIT_BLOB=8c9315b1763ef1a74c6792d176f095f5ee7615e9

test_spot_v4_persistent_promotion_policy_v5.py
  GIT_BLOB=7875f4125a994c304c30e9b1cef8d6476b64e1b9

test_spot_v4_rearm_policy_parity_v1.py
  GIT_BLOB=d1ecc6e0a9d4ad6c037f67d32aebacd2d1406a96
```

## Explicit non-changes

```text
CANONICAL_READY_AUTHORITY_CHANGE=NO
LIVE_ORDER_CHANGE=NO
BE_AUTHORITY_CHANGE=NO
RISK_CAP_CHANGE=NO
STOP_SAFETY_CHANGE=NO
SMC_POLICY_CHANGE=NO
SUPPORT_MATURITY_CHANGE=NO
ANTI_CHASE_CHANGE=NO
PERSISTENT_ACCEPTANCE_CHANGE=NO
OLD_GENERATION_REVIVAL=NO
SERVICE_RESTART=NO
```

## Deployment gate

Source merge alone is not sufficient. Runtime deployment must preserve exact Git/runtime blob parity, back up replaced files, run policy probes before and after cutover, and record a deployment receipt. Post-deploy documentation must record the merged SHA, runtime hashes, validation result and downstream authority status.
