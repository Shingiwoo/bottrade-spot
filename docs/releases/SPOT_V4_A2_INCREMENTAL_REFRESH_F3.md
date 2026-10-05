# SPOT V4 — F3 A2.1 Incremental Refresh V1

Date: 2026-09-25

Status: **DEPLOYED_RESEARCH_ONLY / SCHEDULER_ACTIVE / NATURAL_REFRESH_PASS**

Parent: A1 Analytical Horizon Contract + A2 Multi-Horizon Outcome Dataset V1.

## Purpose

A2 V1 was a one-off forward collection. F3 makes it refreshable approximately every 60 minutes without placing research work in the Unified BS critical path.

Required controls: single-instance lock, Nice, ionice, timeout, incremental cache, disk guard, and sequential Binance requests.

Failure semantics: a refresh error preserves the previous published A2 dataset; Unified BS and Signal Dev continue, while research consumers may mark A2 STALE.

## Incremental cache

The original cache could re-download the whole requested window when its right edge became stale. F3 changes this to cold-cache full requested window, then warm-cache missing left/right tails only. The already-covered middle range is not re-downloaded.

Internal historical gaps are never fabricated. A mature horizon with missing bars remains MATURE_INCOMPLETE.

## Incremental outcome rows

Each refresh takes the union of current canonical lane-valid READY anchors and previous A2 anchors. READY-feed compaction therefore cannot silently reset the research denominator.

A previous row with 7d.state=MATURE_COMPLETE and 7d.data_complete=true is preserved exactly. Other previous rows are recomputed from the incrementally extended cache; new READY anchors are appended.

If an existing signal_id changes opportunity/generation/plan hash/symbol/side/lane/ready timestamp/entry, F3 fails closed with IDENTITY_DRIFT.

## Resource controls

Defaults:

```text
single-instance flock = yes
process Nice = 10
systemd IOSchedulingClass = idle
CPUQuota = 20%
MemoryMax = 256M
internal runtime max = 840 sec
systemd TimeoutStartSec = 900 sec
minimum filesystem free = 120 GiB
Binance requests = sequential
request timeout = 15 sec
sleep between paginated requests = 0.05 sec
```

Timer:

```text
OnCalendar = *-*-* *:17:00
RandomizedDelaySec = 180
Persistent = false
```

This avoids a top-of-hour burst and avoids catch-up request storms after downtime.

## Binance semantics

F3 keeps the A2 Binance Spot public 1m kline source, bounded startTime/endTime, limit=1000 pagination, and IP request-weight discipline. Network/429 failures fail the refresh rather than fabricate outcomes.

## Verification

Targeted deterministic suite: existing A2 7 PASS + F3 5 PASS = **12 PASS**; Python compile PASS.

Coverage includes warm-cache tail-only fetch, zero-fetch for an already-covered window, new-anchor append, 7d-final preservation, previous-only denominator preservation, and identity-drift fail closed.

## Real Binance scratch acceptance

Baseline runtime before smoke: A2 136 rows; no A2 scheduler; filesystem free about 200 GiB.

The live READY feed advanced during the session. An isolated scratch refresh from a copy of production A2 state completed:

```text
source READY rows = 314
current eligible anchors = 160
previous A2 rows = 136
new anchors = 24
refreshed existing = 136
7d-final preserved = 0
output rows = 160
fetch errors = 0

FAST = 145
MEDIUM = 11
SWING = 4

runtime ~= 44 sec
```

Maturity after the scratch refresh:

```text
1h complete  = 142
3h complete  = 136
6h complete  = 117
12h complete = 96
24h complete = 42
48h+ complete = 0
```

This is operational acceptance, not a trading-performance conclusion.

## Safety

```text
DECISION_AUTHORITY = NONE
AUTOMATIC_PROMOTION = NO
READY_MUTATION = NO
PAPER_MUTATION = NO
TELEGRAM_MUTATION = NO
BE_MUTATION = NO
LIVE_ORDER_CHANGE = NO
A2_IN_CRITICAL_PATH = NO
```

## Deployment boundary

The Python runtime can be exact-SHA deployed without root. Installing/enabling the systemd service/timer requires root because units live under /etc/systemd/system. Until that operator step is completed, F3 is scheduler-prepared, not scheduler-active.

## Exact-SHA deployment closeout — 2026-09-25

Deployed Git SHA:

```text
a1b0df42418828d63efec6eb540b0c2190f66b38
```

Runtime hash parity: PASS for base A2 builder, incremental refresher, service unit, timer unit, and installer.

First production incremental refresh:

```text
source READY rows = 315
eligible anchors = 161
previous A2 rows = 136
new anchors = 25
refreshed existing = 136
output rows = 161
fetch errors = 0
FAST = 146
MEDIUM = 11
SWING = 4
duration = 41 sec
```

Dataset canonical digest:

```text
95da5f9f9f3065bd364f34f8fa0f4109518523f2e3867404b3fdd0004c753360
```

Pre-deploy A2 backup:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_multi_horizon_outcome_dataset_v1/backups/f3_predeploy_a1b0df424188
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_multi_horizon_outcome_dataset_v1/f3_incremental_refresh.deploy.receipt.txt
```

The scheduler files are staged under the runtime app tree, but the timer is not yet installed into /etc/systemd/system because that step requires root operator approval.

Operator activation command:

```text
sudo /home/coin_screener_v4_0_0_rc1_1/app/ops/install/spot-v4-a2-incremental-refresh-v1-install.sh
```

Until that command succeeds, F3 must be treated as manual-refresh-capable but not hourly-scheduled.

## Scheduler activation closeout — 2026-09-25

The root installer was executed successfully. The staged systemd units are now installed under `/etc/systemd/system` and match the staged Git/runtime hashes.

Activation state:

```text
timer enabled = enabled
timer active = active
natural trigger = PASS
service result = success
service exec status = 0
```

First natural scheduler-triggered refresh:

```text
triggered at = 2026-09-25T09:17:27Z
finished at = 2026-09-25T09:19:13.378327Z
previous dataset rows = 161
current feed eligible rows = 161
new anchors = 0
refreshed existing = 161
output rows = 161
fetch errors = 0
```

Maturity advanced naturally:

```text
1h mature-complete = 153
3h mature-complete = 137
6h mature-complete = 117
12h mature-complete = 96
24h mature-complete = 42
+4% hits = 75
```

Next trigger was scheduled approximately one hour later.

Post-natural-refresh canonical dataset digest:

```text
7d0cf6fbba0a27e0a0362ffac0ddf04227330cf1fda75a8081af8595e5ed97fe
```

Activation receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_multi_horizon_outcome_dataset_v1/f3_incremental_refresh.activation.receipt.txt
```

F3 is now scheduler-active and closed. The next planned phase is F4 — Analytical Research Web UI.

## Disk-guard recovery — 2026-10-01

A2 later became STALE because the unchanged 120 GiB free-space guard correctly returned `SKIP_DISK_GUARD` when free space fell to 112,758,767,616 bytes. The guard was not lowered.

Project-scoped data hygiene removed only disposable/orphan artifacts and restored the guard. A manual incremental refresh then completed successfully:

```text
previous rows       = 940
current eligible    = 1178
new anchors         = 238
refreshed existing  = 940
identity drift      = 0
status              = PASS
finished_at         = 2026-10-01T16:21:29.976789Z
dataset_sha256      = d36a4d0043883c5ca16609f9ae2917683d103c2828e47fb9f65a048d2d26f59b
```

Post-recovery Evidence Registry reported 14/14 FRESH, 0 STALE and 0 BROKEN. No trading gate or execution behavior changed.

The cleanup also exposed recurring orphan PID-named atomic temp files in Sonar research writers. Durable stale-temp cleanup is a separate next repair; the 120 GiB A2 guard must remain unchanged.


## New-anchor bounded fast-path — 2026-10-05

At current A2 scale, a regular full non-final refresh timed out at the internal
840-second guard and preserved the existing published dataset safely.

A bounded opt-in mode is added:

```text
--new-anchors-only
```

It preserves every existing A2 row unchanged and fetches/computes only current
Canonical READY anchors that are not yet represented in A2.

The hourly scheduler default remains:

```text
FULL_NONFINAL
```

This repair is intended to unblock exact forward research identity joins while
the separate full-refresh scaling problem remains open.

Detailed record:
`docs/releases/SPOT_V4_A2_NEW_ANCHOR_FASTPATH_V1_20261005.md`


## Chunked maturity refresh — 2026-10-05

At current A2 scale the regular all-non-final cycle exceeded the 840-second
runtime guard. The refresher contract is therefore advanced to 1.2.0.

Default behavior is now:

```text
ALL new anchors
+
up to 300 existing non-final rows
+
persistent round-robin cursor
```

Final-7d rows and non-selected non-final rows are preserved unchanged.

The cursor advances only after successful publication. A failed chunk leaves
both the published dataset and cursor unchanged.

Existing `--new-anchors-only` remains available. For forensic/manual full
refresh, `--max-existing-refresh-rows 0` retains the old full behavior.

A2 outcome semantics and dataset schema remain unchanged.

Detailed record:
`docs/releases/SPOT_V4_A2_CHUNKED_MATURITY_REFRESH_V1_20261005.md`


## Chunked maturity runtime acceptance — 2026-10-05

Refresher 1.2.0 was deployed from exact Git SHA
`c9fa4b224c8fd52da2a0dcc645d54afa3710afd9`.

A manual default chunk completed successfully:

```text
300 existing non-final rows
4 new anchors
304 total refreshed
85 sec
fetch errors = 0
identity drift = 0
dataset 2080 -> 2084
cursor published = PASS
```

This validates the bounded workset and persistent cursor under the production
dataset/cache.

Natural timer acceptance remains pending; timer cadence and unit definition
were unchanged.


## Chunked maturity natural scheduler closeout — 2026-10-05

The first documented natural timer acceptance on refresher 1.2.0 passed:

```text
service result = success
exit = 0
mode = CHUNKED_NONFINAL
duration = 246.603732 sec

new anchors = 12
existing refreshed = 300
total selected = 312

dataset = 2085 -> 2097
fetch errors = 0
identity drift = 0
cursor advanced = PASS
```

The cycle completed below the unchanged 840-second internal guard and 900-second
systemd timeout.

The timer remained active/enabled and no cadence or unit change was required.

Receipt SHA256:
`bf9409e90aeaf41d354fea500ab60ada04264d7dbd3bb61422efc759b7679fd6`.

The chunked maturity scaling repair is operationally closed.
