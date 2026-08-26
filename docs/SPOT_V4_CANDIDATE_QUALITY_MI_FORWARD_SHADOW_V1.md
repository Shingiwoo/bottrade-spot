# Spot V4 Candidate Quality + Market Intelligence Forward Shadow V1

## Purpose

This is a Spot-owned, research-only forward shadow that evaluates whether
already-available V4 ex-ante candidate quality features plus Market Intelligence
(MI) advisory evidence can separate later `TP1_FIRST` from `STOP_FIRST` outcomes.

It does **not** replace V4 structure, risk, room, SMC, anti-chase, lifecycle, or
READY ownership.

## Ownership boundary

```text
OWNER_REPOSITORY=bottrade-spot
MARKET_INTELLIGENCE_PROVIDER_MUTATION=NO
MARKET_INTELLIGENCE_COLLECTOR_MUTATION=NO
MARKET_FETCH=NO
READY_MUTATION=NO
RANKING_MUTATION=NO
EXECUTION_EFFECT=NONE
TELEGRAM_EFFECT=NONE
LIVE_ORDER_EFFECT=NONE
```

The shadow consumes three existing read-only evidence sources:

```text
Spot candidate feed:
/home/coin_screener_v4_0_0_rc1_1/paper/ready_feed.json

Spot immutable paper ledger:
/home/coin_screener_v4_0_0_rc1_1/paper/frozen/
/home/coin_screener_v4_0_0_rc1_1/paper/settlements/

Existing MI event-time annotations:
/home/market-intelligence-research/phase1/downstream_event_annotations_v1.jsonl
```

No Binance REST/WebSocket request is added.

## Forward-freeze contract

A Spot candidate is frozen before outcome evidence using exact `signal_id`,
`symbol`, `generation_id`, and `trigger_at` identity.  A candidate containing
outcome fields is rejected fail-closed.

The immutable candidate snapshot records the complete existing V4
`ex_ante_features` payload plus normalized quality fields, including:

```text
risk_pct
reward_pct
rr_tp1
ema13_hold_5m
ema13_hold_15m
ema13_hold_max
local_chase_pct
local_chase_limit_pct
chase_utilization
chase_headroom_pct
volume_accel
volume_accel_min
volume_accel_ratio
room_state
room_pct
room_minimum_pct
room_headroom_pct
open_room
support_mature
support_source
support_timeframe
smc_direction_pass
smc_structure_score
smc_execution_readiness_score
opposing_volume_contracting
trigger_valid
structure_valid
```

These fields are evidence only.  V1 does not introduce or tune thresholds.

## MI join contract

MI is joined only from the already-running Phase-1 event-time observer, using:

```text
consumer == SPOT
canonical_record_id == Spot signal_id
```

The overlay preserves event-time eligibility, availability/staleness, coverage,
flow state, early-pump/continuation/exhaustion scores, direction hint, and the
existing Phase-1 A/B group.

MI absence does not block Spot.  Missing MI remains an observable research
state.

## Outcome contract

Outcome is stored in a separate immutable overlay only after the canonical Spot
settlement for the same frozen Spot signal is finalized.  Candidate and MI
snapshots are never rewritten with later outcome information.

## State layout

```text
/home/coin_screener_v4_0_0_rc1_1/research/
  spot_v4_candidate_quality_mi_forward_shadow_v1/
    candidates/<signal-hash>.json
    mi/<signal-hash>.json
    outcomes/<signal-hash>.json
    latest_summary.json
```

## Q3 provenance

Historical Q1/Q2/Q3 work showed that raw dynamic-rearm recall alone did not meet
the desired precision.  Q3 justified forward observation of richer ex-ante
features only; it did not authorize a production strategy change.

Accordingly this V1 performs no feature threshold optimization, candidate
re-ranking, READY promotion, or trading action.

## Resource policy

The observer is designed to run as a short periodic one-shot process.  It reads
small existing Spot state files and the MI annotation journal, performs no market
fetch, and exits.  It must not create a second MI provider or duplicate Spot
indicator/replay computation.

## VPS activation acceptance — 2026-08-26

Activation completed successfully on the Spot VPS with the production V4 full
owner, FAIR shadow, Terminal Impulse forward shadow, and Market Intelligence
provider/observer left unchanged.

```text
SPOT_CQMI_ACTIVATION_R1=PASS
CQMI_TIMER=ACTIVE
PRODUCTION_V4=UNCHANGED
MARKET_INTELLIGENCE=UNTOUCHED
NEW_MARKET_FETCH=NO
READY_MUTATION=NO
RANKING_MUTATION=NO
EXECUTION_EFFECT=NONE
TELEGRAM_EFFECT=NONE
```

The first activation attempt failed only in its generated deployment wrapper.
The shell variable `STATE`, originally holding the absolute CQMI research state
path, was later reused while inspecting legacy systemd units and became the
literal value `inactive`.  That produced both an invalid relative
`ReadWritePaths=inactive` directive and `--state-dir inactive`; under the
read-only systemd sandbox, the observer then failed when attempting to create
`inactive/latest_summary.json`.

The R1 activation removed that variable collision from the deployed runner,
kept the hardened read-only sandbox, validated the source SHA and script hash
using read-only operations, and passed both host-side and hardened-systemd smoke
runs.  The observer remained bounded at roughly 50 MiB peak RSS during smoke.

The activation smoke had no READY row at that instant:

```text
READY_FEED_ROWS_SEEN=0
CANDIDATE_SNAPSHOT_COUNT=0
MI_OVERLAY_COUNT=0
OUTCOME_OVERLAY_COUNT=0
```

That is a zero-input observation, not an activation failure.  Forward evidence
begins only when new canonical Spot READY rows are observed after activation.
