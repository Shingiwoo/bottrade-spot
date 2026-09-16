# Spot V4 — Planner Causal Geometry Audit V1

Status: implementation candidate; research/observability only. No planner-policy, READY/PAPER/LIVE, Telegram, or BE authority change.

## Purpose

After P3 → P4 timing continuity was restored, the forward SYNUSDT route reached P4 with valid timing and then stopped at the independent planner gate:

```text
P4_SHADOW_INTAKE_WAIT_PLANNER_EVIDENCE
TARGET_RISK_OWNER_BLOCKED:INSIDE_ACTIVE_RESISTANCE
```

The planner decision itself is not changed by this work. The goal is to make the blocker causally auditable without mutating the existing immutable Planner Evidence Refresh V1.2 plan attempt.

## Forensic result before implementation

Forward identity:

```text
symbol       = SYNUSDT
signal_id    = MSP-SO-b096cf78e3954de159ed1a37
detection_id = DET-6f8a4d6a7c9d89bf199dab01
cell         = FAST_MOMENTUM
lane         = FAST
strategy     = MOMENTUM
decision_at  = 2026-09-15T12:56:02.189239Z
entry        = 0.08099
provenance   = 355691871f1c5db30255e95db7062238b4df84ff8dec9e51a32da298ca7c3e00
```

Exact signal-time replay through the pinned Planner Evidence Refresh V1.2 stack reproduced the persisted geometry hash:

```text
13feec2d517263e35c3942f9d1ba935a434654ab049414f6628828b0818f4dd3
```

Closed-candle bounds at that decision were:

```text
5m  latest close = 2026-09-15T12:54:59.999Z
15m latest close = 2026-09-15T12:44:59.999Z
1h  latest close = 2026-09-15T11:59:59.999Z
4h  latest close = 2026-09-15T11:59:59.999Z
1d  latest close = 2026-09-14T23:59:59.999Z
```

All are at or before `decision_at`; no future candle was used.

The current merged point-in-time S/R engine selected:

```text
zone_id       = 15m:RESISTANCE:PIVOT+ROLE_REVERSAL:75:0.0813362962963
timeframe     = 15m
method        = PIVOT+ROLE_REVERSAL
bottom        = 0.08054992
top           = 0.08177310
entry         = 0.08099
state         = ACTIVE
available_at  = 2026-09-15T01:44:59.999Z
last_touch_at = 2026-09-15T12:29:59.999Z
strength      = 65.8
accepted_retest = true
maturity_pass   = true
```

Therefore the entry is inside that active resistance zone.

A read-only counterfactual with zone merging disabled also remained blocked by individual active zones, including:

```text
5m PIVOT resistance
bottom = 0.08087675
top    = 0.08100950

15m PIVOT resistance
bottom = 0.08054992
top    = 0.08110288
```

Thus the blocker is not caused by overlap-merging inflation.

## Existing policy remains authoritative

`SPOT_V4_TP1_ROOM_DECOUPLING_V1` already removed finite resistance-room distance as a hard gate. The retained policy remains:

```text
TP1 minimum distance >= 4%        = canonical TP policy
finite room to resistance < 4%   = observational only
inside active resistance         = hard structural block
```

This implementation does not reintroduce room-distance coupling and does not relax `INSIDE_ACTIVE_RESISTANCE`.

## New audit artifact

`research/spot_v4_planner_causal_geometry_audit_v1.py` runs only for exact P3 PASS/P4-shadow-eligible routes whose immutable Planner Evidence Refresh V1.2 plan contains:

```text
TARGET_RISK_OWNER_BLOCKED:INSIDE_ACTIVE_RESISTANCE
```

It then replays the same pinned Planner Evidence Refresh V1.2 stack at the exact native-signal `decision_at` and requires the replayed geometry SHA256 to equal the persisted planner geometry SHA256.

For a confirmed block the immutable evidence records:

- exact detection/signal/symbol/cell/lane/strategy/provenance identity;
- signal and geometry cutoff timestamps;
- persisted plan SHA and geometry SHA;
- S/R engine policy and room-gate policy;
- blocking `zone_id`, timeframe, method, bottom/top/base price;
- zone origin/availability/last-touch timestamps;
- state, mitigation, strength, touches, sweeps, retest and maturity state;
- exact entry-vs-zone containment and distance to both zone boundaries;
- causal timestamp checks;
- no-mutation and BE-authority flags.

A mismatch produces `CAUSAL_BLOCK_CONTRADICTION` and audit integrity `FAIL`; it does not rewrite the plan or promote the route.

## Scheduler ordering

`spot_v4_p3_p4_shadow_intake_run_v1_4.sh` preserves one existing cadence:

```text
Planner Refresh V1.2
→ Timing Refresh V1.1
→ P4 Bridge V1.2
→ Planner Causal Geometry Audit V1
```

The audit runs after P4 has persisted its state, so the audit cannot change that P4 decision. A contradiction returns non-zero only to expose scheduler-health failure.

## Binance Spot compatibility

The current official Binance Spot REST documentation continues to define `GET /api/v3/klines`; supported intervals include `5m`, `15m`, `1h`, and `4h`. This audit does not add a new exchange endpoint and uses the existing Planner Evidence Refresh market-data path and signal-time cutoff.

## Safety contract

```text
EXECUTION_EFFECT                  = NONE
PRODUCTION_MUTATION               = false
STRATEGY_MUTATION                 = false
READY_MUTATION                    = false
PAPER_EXECUTION_MUTATION          = false
TELEGRAM_MUTATION                 = false
LIVE_ORDER_CHANGE                 = false
CANONICAL_READY_ELIGIBLE          = false
READY_ALLOWED                     = false
BE_AUTHORITY                      = NO_CHANGE
HISTORICAL_BACKFILL               = false
HISTORICAL_STRUCTURE_RECONSTRUCTION = false
```

## Pre-merge validation

A temporary byte-identical staging of the branch observer passed Python compilation and pure regression probes for:

- causal inside-resistance confirmation;
- geometry-hash mismatch contradiction;
- zone availability after cutoff contradiction;
- entry outside the claimed blocking zone contradiction.

A live read-only probe wrote only to `/tmp` and returned:

```text
integrity           = PASS
confirmed_count     = 1
contradiction_count = 0
state_counts        = {CAUSAL_BLOCK_CONFIRMED: 1, SKIP_UPSTREAM_NOT_P3_PASS: 9}
SYN blocking TF     = 15m
SYN blocking zone   = 15m:RESISTANCE:PIVOT+ROLE_REVERSAL:75:0.0813362962963
SYN geometry SHA    = 13feec2d517263e35c3942f9d1ba935a434654ab049414f6628828b0818f4dd3
```

Temporary validation files were removed after the probe.

This is provenance/observability evidence only; it is not a claim about future returns or a reason to weaken the planner risk gate.
