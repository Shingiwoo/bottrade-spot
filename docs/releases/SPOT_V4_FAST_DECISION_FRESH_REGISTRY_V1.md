# Spot V4 FAST Decision Fresh Registry V1

Status: **IMPLEMENTED IN GIT / RUNTIME DEPLOY PENDING**

Date: 2026-09-29

## Scope

This repair closes the bounded Sonar decision-coverage gap between Canonical FAST READY and the FAST Strength-First PAPER gate without increasing `MAX_SYMBOLS_PER_CYCLE=6` or weakening any quality threshold.

Before this repair, `spot_v4_sonar_entry_decision_v1/latest.json` contained only the decisions evaluated in the current bounded cycle. A valid decision could therefore disappear from the PAPER consumer solely because the next cycle allocated the six Sonar slots to other symbols, causing `SONAR_DECISION_MISSING`.

## Phase-1 changes

### Fresh Decision Registry

The Sonar Entry Decision runner now writes:

```text
research/spot_v4_sonar_entry_decision_v1/
├─ latest.json
├─ state.json
├─ events.jsonl
└─ fresh_registry.json
```

`fresh_registry.json` merges the current decision snapshot with prior per-symbol decisions only while each row's own `evaluated_at` remains within the existing 120-second freshness limit.

Retaining a row does **not** refresh its timestamp. Registry refresh time cannot make a stale decision fresh.

### FAST-strength episode identity

Sonar Fast Qualification now propagates the active FAST-strength ingress identity into the decision row:

```text
episode_id
episode_seq
episode_started_at
observed_at
ingress_path
reason_codes
```

The Sonar decision stable key includes `fast_strength_episode_id`. A new FAST-strength episode therefore rolls the Sonar `decision_id` even if action/mode/lane/qualification status are unchanged.

The PAPER gate consumes the current FAST-strength ingress snapshot and fails closed when an identified decision belongs to a different FAST-strength episode.

The binding becomes:

```text
READY generation_id
+ FAST-strength episode_id
+ Sonar decision_id
```

### PAPER consumer

The canonical Signal Dev PAPER runner consumes `fresh_registry.json` first and uses `latest.json` only as transitional fallback when the registry has no rows.

Current FAST-strength ingress is supplied to the admission gate for exact episode comparison.

## Invariants preserved

```text
MAX_SYMBOLS_PER_CYCLE = 6
HOT_SLOTS             = 4
FAIRNESS_SLOTS        = 2

RS_THRESHOLD_CHANGE   = NO
FLOW_THRESHOLD_CHANGE = NO
ANTI_CHASE_CHANGE     = NO
RESISTANCE_BYPASS     = NO
MEDIUM_CHANGE         = NO
SWING_CHANGE          = NO
BE_CHANGE             = NO
LIVE_ORDER_CHANGE     = NO
```

This phase does **not** implement `FAST_READY_PENDING_DECISION` or change slot allocation. Those remain Phase 2.

## Acceptance criteria

Phase 1 code acceptance:

- a rotated-out decision remains consumable only while row age <=120 seconds;
- a retained registry row preserves its original `evaluated_at`;
- changing FAST-strength episode rolls the decision identity;
- matching READY generation + current FAST episode + fresh decision can admit;
- FAST episode mismatch fails closed;
- current FAST episode with missing decision episode identity fails closed;
- PAPER consumes the fresh registry and current FAST ingress.

Runtime acceptance is still pending because the SentinelX control-plane host was offline during this repair session. No runtime deploy is claimed until exact-SHA parity and natural-cycle evidence are collected.

## Next phase

Phase 2 remains:

```text
FAST READY
+ active current FAST-strength episode
+ no fresh exact Sonar decision
→ FAST_READY_PENDING_DECISION
→ bounded priority allocation
```

The six-symbol maximum remains unchanged unless later evidence proves capacity itself is the bottleneck.
