# SPOT V4 Persistent Lifecycle Policy V5

Status: **development / shadow semantics only**.

## Decision from V1-V4 research

The promotion/re-arm research produced three negative policy findings and one
positive architectural finding:

- replacing canonical READY geometry with later persistent acceptance degraded
  TP1 quality;
- additive acceptance-created READY also degraded TP1 quality;
- relaxing TRIGGER, ROOM or RISK is not supported by the cohort;
- persistent acceptance is still useful for keeping a continuation opportunity
  alive between structural generations.

The final risk-only geometry audit showed:

```text
RISK_ONLY_GENERATIONS=9
MATERIAL_GT_1P0=6
MODERATE_0P25_TO_1P0=3
NARROW_OR_EPSILON=0
SELECTOR_INVARIANT_VIOLATIONS=0
```

Therefore SPOT V4 locks the current risk cap, room gate, trigger contract, SMC
and anti-chase rules. Persistent acceptance becomes a **lifecycle/ranking
signal**, not a READY override.

## Canonical-safe state model

```text
STRUCTURE FORMING
        ↓
PERSISTENT ACCEPTANCE
        ↓
canonical risk / room / support / chase check
        │
        ├─ fail → WATCH_BLOCKED_SAFETY_GEOMETRY
        │
        └─ pass
             ↓
          SMC check
             │
             ├─ pending → WATCH_ACCEPTED_CONFIRMATION_PENDING
             │
             └─ pass
                  ↓
             final trigger missing
                  ↓
             ARMED_WAIT_FINAL_TRIGGER
                  ↓
             canonical final trigger + existing READY invariants
                  ↓
             CANONICAL_READY
```

Persistent acceptance **never creates READY**.

A prior terminal outcome may start another generation, but that generation must
re-run the unchanged canonical safety and trigger checks.

## Family arbitration

All generations remain in research history, while one effective active
generation is exposed per symbol/family.

Priority is:

1. `CANONICAL_READY`
2. `ARMED_WAIT_FINAL_TRIGGER`
3. `WATCH_ACCEPTED_CONFIRMATION_PENDING`
4. `WATCH_BLOCKED_SAFETY_GEOMETRY`
5. `WATCH_STRUCTURE_FORMING`
6. `TERMINAL_WAIT_REARM`

A later acceptance timestamp cannot displace an earlier canonical READY.

## Safety invariants

```text
ACCEPTANCE_CREATED_READY_COUNT=0
CANONICAL_READY_PRESERVED=TRUE
RISK_POLICY_CHANGE=NO
ROOM_POLICY_CHANGE=NO
TRIGGER_POLICY_CHANGE=NO
SMC_POLICY_CHANGE=NO
CHASE_POLICY_CHANGE=NO
EXECUTOR_CHANGE=NO
```

The policy is implemented in:

```text
screener_v33/spot_v4/promotion.py
scripts/spot_v4_persistent_lifecycle_audit_v5.py
```

The V5 audit runner explicitly prepends its Git checkout root to `sys.path`.
This is required while the active v3.3.35 runtime remains separate and does not
yet contain the V4 package.  `V4_CODE_SOURCE=GIT_CHECKOUT` is printed in the
audit output so runtime evidence cannot silently come from an older package.

It remains read-only until a later canonical V4 integration review. The current
v3.3.35 168-hour acceptance is not reset by this work.