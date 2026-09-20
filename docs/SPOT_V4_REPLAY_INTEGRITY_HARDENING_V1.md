# Spot V4 — Replay Integrity Hardening V1

Status: **RESEARCH REPLAY INTEGRITY PASS / NO RUNTIME MUTATION**

Date: 2026-09-18

Baseline:

```text
main@0e44089847a331d40bebfffb23d48e0ce27375f9
```

## 1. Defect

P2 holdout recovery exposed a historical scoring-integrity defect.

The old research client path could do:

```text
requested endTime = decision + 24h
        ↓
Binance request may return the currently open kline
        ↓
klines_to_frame(..., as_of=requested endTime)
        ↓
future requested end becomes the candle-closure authority
```

That is incorrect when the replay itself is running before the requested future
end.

A request boundary is not evidence that the returned candle had closed at the
actual replay observation time.

## 2. Binance Spot contract checked

Official Binance Spot API documentation was re-checked before this repair.

`GET /api/v3/klines` accepts `startTime` and `endTime`, and each response
row separately includes a **kline close time**.

Therefore the replay contract must keep three concepts separate:

```text
request endTime
!=
replay observation time
!=
kline close time
```

The repair does not change Binance execution behavior or any exchange order
logic.

## 3. Integrity contract

All new replay scoring using this guard must freeze one explicit observation
timestamp:

```text
observed_at = fixed once per replay
```

Outcome scoring requires:

```text
decision_at + outcome_horizon <= observed_at
```

Otherwise:

```text
OUTCOME_HORIZON_INCOMPLETE
→ FAIL CLOSED
→ no outcome market-data request
```

All kline access through the research guard is additionally bounded by:

```text
effective_end = min(requested_end, observed_at)

returned candle eligible only when:
close_time <= observed_at
```

## 4. Implementation boundary

Runtime market-data code is intentionally unchanged.

No mutation was made to:

```text
screener_v33/client.py
strategy qualification
HH/HL / SMC
READY
Telegram
paper execution
live execution
BE authority
```

Research-only additions:

```text
research/spot_v4_replay_integrity_guard_v1.py
research/spot_v4_entry_plan_quality_p0_candidate_v4_manifest_runner_v2.py
```

Research integration:

```text
research/spot_v4_entry_plan_quality_p0_replay_v2.py
```

The old recovered Candidate V4 source and manifest runner V1 remain unchanged so
their P2 generator/holdout provenance hashes remain valid.

## 5. Candidate V4 Manifest Runner V2

V2 preserves the exact recovered Candidate V4 planner:

```text
recovered.replay_v4()
```

and adds only:

```text
explicit --observed-at
full horizon completeness gate
ClosedCandleClient
close_time <= observed_at
```

Safety:

```text
PLANNER_LOGIC_CHANGE      = NO
SELECTION_USES_OUTCOME    = NO
CLOSED_CANDLE_GUARD       = YES
COMPLETE_HORIZON_REQUIRED = YES
```

## 6. P0 Replay V2 hardening

`spot_v4_entry_plan_quality_p0_replay_v2.py` now freezes one observation
timestamp at replay start or accepts explicit `--observed-at`.

Each signal:

```text
decision
→ verify 24h horizon complete at replay_observed_at
→ wrap client with closed-candle guard
→ construct causal entry plan
→ score only closed market data
```

If the horizon is incomplete, the row becomes integrity FAIL and the market
data client is not called for outcome replay.

## 7. Validation

Unit/regression:

```text
Replay integrity guard tests
P0 Replay V2 tests
Candidate V4 recovery tests
P2 Profile Characterization V2 tests

total = 20 / 20 PASS
```

Historical fully elapsed smoke:

```text
window               = 2026-09-07 .. 2026-09-18
replay_observed_at   = 2026-09-19T12:00:00Z
rows                 = 102
integrity PASS       = 102
integrity FAIL       = 0
closed_candle_guard  = true
complete_horizon     = required
```

Snapshot:

```text
3a7217d51f3d25d268d8a88298027f5b789a2cb3eddd742cdd06c09b3171c7f4
```

This smoke result is an integrity check, not a new profile-performance claim.

## 8. Historical Candidate V4 note

The original P2 generator recovery remains:

```text
plan-selection parity = 99 / 99
outcome-score parity  = 97 / 99
```

The two score-only MINA differences remain disclosed historical evidence. This
repair does not rewrite or normalize that artifact.

## 9. Replay governance rule

For all new Spot historical replay:

```text
1. pre-register cohort
2. freeze repo/policy/manifest
3. freeze replay observed_at
4. require full outcome horizon before scoring
5. use only candles with close_time <= observed_at
6. fail closed when horizon incomplete
7. only then inspect outcome
```

Do not use requested future `endTime` as proof of candle closure.

## 10. P2 status after P2.1

P2 profile status is unchanged:

```text
CONFIRMED_HL_BOS_CONTINUATION
holdout routed            = 3
successor TP1             = 3 / 3
minimum routed sample     = 5

P2_HOLDOUT_STATUS         = HOLD_SAMPLE
P3_IMPLEMENTATION_ALLOWED = NO
```

P2.1 closes replay integrity only. It does not promote P3.

Next gate:

```text
P2.2
→ pre-register a separate independent historical cohort
→ use the frozen profile and closed-candle-safe runner
→ accumulate at least 2 additional routed profile cases
```

## 11. Safety

```text
AUTHORITY                = RESEARCH_ONLY
RUNTIME_SOURCE_MUTATION  = NO
STRATEGY_MUTATION        = NO
READY_MUTATION           = NO
TELEGRAM_MUTATION        = NO
PAPER_EXECUTION_MUTATION = NO
LIVE_ORDER_CHANGE        = NO
BE_AUTHORITY_CHANGE      = NO
SERVICE_RESTART          = NO
RUNTIME_DEPLOY           = NO
```


## P2.2 use of the integrity guard

The first post-hardening independent evidence cohort is pre-registered for
18 September UTC. It must use Manifest Runner V2 and an explicit observation
cutoff no earlier than 2026-09-20T00:00:00Z.

This is the first cohort for which the full-horizon / closed-candle contract is
mandatory from preregistration onward.


## Target-geometry integrity follow-up — 2026-09-20

Closed-candle integrity is necessary but not sufficient. A successor/rearm entry is a new plan candidate and must carry target geometry anchored to that entry.

```text
new successor entry
→ structural invalidation
→ structural risk
→ successor target ladder

baseline TP from an older plan
must not score
a later successor entry
```

For the current Spot research contract:

```text
successor_tp1_distance_pct = max(4%, 2 * successor_structural_risk_pct)
```

Historical corrections should rescore frozen plan artifacts. If plan selection is rerun instead, the exact original observation cutoff and transitive dependencies must also be reproduced.
