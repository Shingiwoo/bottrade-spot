# SPOT V4 Live Rearm Shadow V1

## Purpose

`SPOT_V4_LIVE_REARM_SHADOW_V1` is the forward challenger stream for V4 dev.5.
It exists to apply the V4 improvements that already passed regression and
historical positive-control work **now**, while v3.3.35 remains the production
control.

The design deliberately avoids the failure mode where V4 is improved in code but
all new evidence is still generated only by the old v3.3.35 READY decision.

## Source separation

```text
v3.3.35 forward high-mover tracker
        |
        | symbol discovery only
        v
V4 live generation/rearm engine
        |
        +-- fresh closed-candle generations
        +-- persistent continuation acceptance
        +-- generation-scoped blocker reset
        +-- fresh room recomputation (minimum remains 4%)
        +-- unchanged risk / SMC / anti-chase geometry
        |
        v
V4 WATCH -> V4 ARMED -> V4 SHADOW READY
        |
        v
pre-outcome immutable freeze
        |
        v
separate settlement / MFE / MAE / PnL evidence
```

v3.3.35 `READY_SIGNAL`, mutable v3 blocker state, and paper outcome are not used
to qualify V4.

## Production safety

```text
V3335_PRODUCTION_CONTROL=UNCHANGED
V3335_CANONICAL_READY_USED_FOR_V4_QUALIFICATION=FALSE
V3335_BLOCKER_USED_FOR_V4_QUALIFICATION=FALSE
V4_EXECUTION_EFFECT=NONE
PAPER_EXECUTOR_CHANGED=FALSE
ROOM_MINIMUM_CHANGED=FALSE
RISK_POLICY_CHANGED=FALSE
SMC_POLICY_CHANGED=FALSE
ANTI_CHASE_POLICY_CHANGED=FALSE
```

The v3 tracker is retained as a discovery/resource-priority feed because the
completed 168h audit showed the dominant failure was promotion/rearm rather than
a total inability to discover high movers.  V4 scans from its own immutable
cutover or first discovery time; it does not wait for v3 READY.

## Forward integrity

The installer creates `CUTOVER_AT` once and never rewrites it.  The stream
refuses stale qualified candidates older than the configured forward-freeze
window (default 12 minutes).  This prevents historical/backfill candidates from
entering the genuinely-forward denominator.

One active frozen V4 position per symbol is allowed.  After the latest shadow
position is finalized, a later fresh generation can create a new V4 candidate.
This preserves second-impulse/post-terminal rearm without overlapping one family
with multiple active plans.

## Storage

Active V4 live state:

```text
/home/coin_screener_v3_3_35_package/research/spot_v4_live_rearm_shadow_v1/
```

Files include:

```text
CUTOVER_AT
CUTOVER_LOCK.json
stream_status.json
latest_states.json
events.jsonl
ready_feed.json
frozen/
settlements/
latest_summary.json
stream.log
```

Cron staging is restricted to `/mnt/spot/ext/tmp`.  Retained crontab backups are
written to `/mnt/spot/backup/config`.  The installer does not use `/tmp` or
`/root`.

## Cadence

The live challenger runs every 5 minutes.  It does not full-scan the complete
exchange universe.  It follows a bounded active high-mover universe from the
forward discovery journal and rebuilds V4 decisions from closed-candle market
data.

Default limits:

```text
ACTIVE_HOURS=8
MAX_SYMBOLS=60
MAX_CANDIDATE_AGE_MINUTES=12
ACCEPTANCE_WINDOW_MINUTES=180
SETTLEMENT_INTERVAL_MINUTES=15
HORIZON_HOURS=168
```

## Telegram visibility

Stage changes `V4_WATCH`, `V4_ARMED`, and `V4_SHADOW_READY` can be sent through
the existing Spot Telegram credentials without changing production Telegram
state.  Routing precedence:

```text
SPOT_V4_SHADOW_TELEGRAM_BOT_TOKEN
TELEGRAM_BOT_TOKEN / TELEGRAM_SPOT_BOT_TOKEN / TELEGRAM_TOKEN

SPOT_V4_SHADOW_TELEGRAM_CHAT_ID
TELEGRAM_CHAT_HM_CONTINUATION / TELEGRAM_CHAT_HM_EARLY_WATCH / TELEGRAM_CHAT_ID

SPOT_V4_SHADOW_TELEGRAM_THREAD_ID
TELEGRAM_THREAD_V4_SHADOW / TELEGRAM_THREAD_HM_CONTINUATION / TELEGRAM_THREAD_HM_EARLY_WATCH
```

`SPOT_V4_SHADOW_TELEGRAM_ENABLED=0` disables V4 Telegram while keeping the
forward evidence stream active.  Stage events remain append-only in
`events.jsonl`.

## Installation

After checking out the audited SHA on the VPS:

```bash
cd /home/bottrade-spot-sync

TARGET="/home/coin_screener_v3_3_35_package"
PY="$TARGET/.venv/bin/python"

"$PY" -W error::DeprecationWarning -m pytest -q \
  tests/test_spot_v4_live_rearm_shadow_v1.py

"$PY" -W error::DeprecationWarning -m pytest -q

/usr/bin/bash scripts/install_spot_v4_live_rearm_shadow_cron_v1.sh
/usr/bin/bash scripts/run_spot_v4_live_rearm_shadow_v1.sh
```

The first manual cycle should be inspected before relying on cron health.

## Health checks

```bash
STATE="/home/coin_screener_v3_3_35_package/research/spot_v4_live_rearm_shadow_v1"

cat "$STATE/stream_status.json"
tail -n 100 "$STATE/stream.log"
tail -n 20 "$STATE/events.jsonl"
crontab -l | sed -n '/BEGIN SPOT_V4_LIVE_REARM_SHADOW_V1/,/END SPOT_V4_LIVE_REARM_SHADOW_V1/p'
```

Expected safety lines from a healthy cycle:

```text
READ_ONLY=TRUE
V3335_CANONICAL_READY_USED_FOR_V4_QUALIFICATION=FALSE
V4_GENERATION_REARM_ENABLED=TRUE
FROZEN_REJECTED_COUNT=0
SETTLEMENT_ERROR_COUNT=0
FRAME_OR_SYMBOL_ERROR_COUNT=0
PRODUCTION_GATE_CHANGE=NO
```

A zero READY count is not itself an operational failure.  Frame errors, freeze
rejections, cutover mutation, or package-resolution errors are failures.

## Decision clock

This live stream starts the real V4 decision clock.  Historical replay is no
longer the primary evidence generator.  The forward gate remains:

```text
FINALIZED_SCORED >= 50
NET_WIN_RATE >= 65%
PROFIT_FACTOR >= 2.0
NET_RESULT > reference/current management
```

If the first 50 genuinely-forward V4 candidates fail, at most one bounded
correction cycle should be allowed.  The project must not continue as an
unbounded observation program.
