# H2.2 Archive Auto-Collector V1 — Top-10 Anchor Phase

Date: 2026-09-25

Status: **PHASE A COMPLETE 10/10 / H2.2 TOP-10 CLOSED / TIMER RETIREMENT RECOMMENDED**

## Scope decision

H2.2 no longer attempts to collect all 748 all-time USDT archive symbols before
analysis.

Research rollout is now:

```text
Phase A = 10 anchor coins
Phase B = expand to 40 coins only after Phase A analysis
All-time archive discovery = reference only
```

This reduces elapsed time, network traffic, disk consumption, and operational
risk while preserving a high-liquidity market baseline for H2.3/H3/H4.

The 748 value is **not** interpreted as "748 coins with continuous data from
2024". It is the all-time archive discovery count observed from Binance public
archive prefixes. Historical availability/reconstruction remains a separate
H3 concern.

## Phase A selection

20 major USDT Spot candidates were audited over:

```text
2024-01-01 -> 2026-09-24
998 daily observations
```

Eligibility:

- Binance Spot USDT;
- daily history beginning 2024-01-01;
- data present through 2026-09-24;
- major liquid crypto asset;
- no stablecoin/fiat pair;
- no leveraged token.

All 20 audited candidates met continuity. Ranking uses **median daily quote
volume across the complete audit window**, not a single current-day snapshot.

Frozen top 10:

| Rank | Symbol | Median daily quote volume (USDT) |
|---:|---|---:|
| 1 | BTCUSDT | 1,641,855,015.77 |
| 2 | ETHUSDT | 1,031,727,490.72 |
| 3 | SOLUSDT | 470,227,396.03 |
| 4 | XRPUSDT | 223,606,400.24 |
| 5 | BNBUSDT | 142,895,805.08 |
| 6 | DOGEUSDT | 135,163,473.39 |
| 7 | PEPEUSDT | 120,451,572.61 |
| 8 | ADAUSDT | 52,674,995.29 |
| 9 | TRXUSDT | 50,110,217.33 |
| 10 | AVAXUSDT | 48,086,077.73 |

Frozen cohort file:

```text
config/spot_v4_h2_2_anchor_cohort_v1.json
```

Cohort symbol digest:

```text
03a1a5ef42b16830e01f4fbd85ca5ad8f03c57edb52b6f52e87f2174e4956b64
```

At auto-collector implementation time:

```text
COMPLETE = BTCUSDT, ETHUSDT, SOLUSDT, BNBUSDT
REMAINING = XRPUSDT, DOGEUSDT, PEPEUSDT, ADAUSDT, TRXUSDT, AVAXUSDT
```

Phase B target count is 40, but the additional 30 symbols are deliberately not
selected until the Phase A normalized/replay analysis is reviewed.

## Auto-collector model

```text
SPOT_V4_H2_2_ARCHIVE_AUTOCOLLECTOR_V1
schema_version = 1.0.0
```

The collector orchestrates the already-deployed checksum-validating downloader:

```text
SPOT_V4_H2_2_BINANCE_SPOT_1M_ARCHIVE_DOWNLOADER_V1
```

It does not implement another downloader and does not bypass existing integrity
guards.

### Per-cycle workload

```text
max symbols per cycle = 2
parallel symbols = 0
execution = sequential
max archive files per symbol = 64
sleep between symbols = 30 sec
runtime ceiling = 1500 sec
```

With six remaining Phase-A symbols, the normal path is approximately three
cycles.

## System protection

Application guards:

```text
minimum free disk = 120 GiB
max load1 = 1.5
minimum MemAvailable = 3 GiB
global auto-collector flock = yes
downloader flock = yes
```

The collector also skips the entire cycle if any critical workload is active:

```text
spot-v4-a2-incremental-refresh-v1.service
spot-v4-unified-bs-v1.service
spot-v4-canonical-signal-dev-paper-v1.service
```

Systemd resource controls:

```text
Nice = 15
IOSchedulingClass = idle
CPUQuota = 15%
CPUWeight = 10
IOWeight = 10
MemoryMax = 384M
TasksMax = 64
TimeoutStartSec = 1800
```

Timer policy:

```text
initial trigger = 15 min after timer activation
next cycle = 2h after previous service becomes inactive
random delay = up to 10 min
Persistent = false
```

Therefore missed cycles do not create a catch-up storm after reboot.

## Completion state

State is stored under:

```text
/mnt/bottrade-data/market/binance/spot/manifests/h2_2_autocollector_v1/
```

Existing H2.2 receipts seed already-complete anchor symbols, so BTC/ETH/SOL/BNB
are not re-downloaded.

A successful symbol is persisted in `state.json`. Subsequent cycles select only
remaining cohort members.

## Verification

Static/runtime-predeploy verification:

```text
Python compile = PASS
installer bash syntax = PASS
systemd-analyze verify = PASS
dependency-free auto-collector tests = 5/5 PASS
production dry-run = PASS
```

Production dry-run observed:

```text
target_total_now = 10
target_total_later = 40
completed_count = 4
remaining_count = 6
next selected = XRPUSDT, DOGEUSDT
resource_guard_pass = true
active_critical_services = []
```

No market archive transfer is performed by dry-run.

## Safety

```text
DECISION_AUTHORITY = NONE
READY_MUTATION = NO
PAPER_MUTATION = NO
TELEGRAM_MUTATION = NO
BE_MUTATION = NO
LIVE_ORDER_CHANGE = NO
STRATEGY_MUTATION = NO
H2.3_NORMALIZATION = NOT STARTED
```

The collector is historical research infrastructure only.


## Exact-SHA runtime deployment closeout — 2026-09-25

Merged/deployed Git SHA:

```text
55af36abdb618120fd12405a0ad210ce68f18118
```

Runtime parity:

```text
auto-collector script = PASS
cohort config = PASS
systemd service = PASS
systemd timer = PASS
root installer = PASS
```

Runtime production dry-run:

```text
status = DRY_RUN
target_total_now = 10
target_total_later = 40
completed_count = 4
remaining_count = 6
next symbols = XRPUSDT, DOGEUSDT

load1 = 0.35
MemAvailable ~= 9.58 GiB
free disk ~= 195.82 GiB
resource guard = PASS
critical workload conflict = NONE
```

Runtime receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/h2_2_archive_autocollector_v1/deployment_receipt.txt
```

Current scheduler state:

```text
timer installed = NO
timer active = NO
root activation required = YES
```

No archive transfer was started by the deployment dry-run.

Root activation command:

```bash
sudo /home/coin_screener_v4_0_0_rc1_1/app/ops/install/spot-v4-h2-2-archive-autocollector-v1-install.sh
```

Once activated, the timer owns scheduling. Manual per-symbol download sessions
are no longer required for the Phase-A cohort.


## Root timer activation closeout — 2026-09-25

Operator activation result:

```text
SERVICE_LOAD=loaded
TIMER_LOAD=loaded
TIMER_ACTIVE=active
TIMER_ENABLED=enabled
SERVICE_ACTIVE=inactive
FINAL_STATUS=PASS_H2_2_AUTOCOLLECTOR_TIMER_ARMED
```

Post-activation SentinelX verification:

```text
timer state = active (waiting)
timer enabled = yes
service type = oneshot
service state before first trigger = inactive/dead
service result = success
```

The inactive service state is expected before the first timer trigger.

The installer originally printed an empty `NEXT=` because it queried
`NextElapseUSecRealtime`. This timer uses monotonic scheduling
(`OnActiveSec` / `OnUnitInactiveSec`), so the realtime field is empty.

The effective next trigger was verified through systemd:

```text
next trigger = 2026-09-25 15:15:37 CEST
             = 2026-09-25 20:15:37 WIB
```

Resource controls loaded from the production service:

```text
Nice = 15
IOSchedulingClass = idle
CPUQuota = 15%
CPUWeight = 10
IOWeight = 10
MemoryMax = 384 MiB
TasksMax = 64
```

No H2.2 process was running at verification time.

Critical services remained healthy:

```text
A2 timer = active
Unified BS timer = active
Signal Dev timer = active
F4 Web = active
```

The state file still reflects the pre-activation dry-run:

```text
completed = 4 / 10
remaining = 6
next = XRPUSDT, DOGEUSDT
resource guard = PASS
```

The first natural cycle was intentionally **not** triggered manually. The timer
will own scheduling from this point onward.


## First natural cycle closeout — 2026-09-25

The first timer-owned cycle executed naturally without manual forcing:

```text
timer trigger = 2026-09-25 20:15:37 WIB
service exit  = 2026-09-25 20:22:26 WIB
ExecMainStatus = 0
Result = success
```

Cycle result:

```text
selected = XRPUSDT, DOGEUSDT

XRPUSDT:
  DOWNLOADED = 56
  ERROR = 0
  bytes = 56,811,426
  status = COMPLETE

DOGEUSDT:
  DOWNLOADED = 56
  ERROR = 0
  bytes = 58,229,071
  status = COMPLETE
```

Phase-A progress after the first natural cycle:

```text
completed = 6 / 10

BTCUSDT  = COMPLETE
ETHUSDT  = COMPLETE
SOLUSDT  = COMPLETE
XRPUSDT  = COMPLETE
BNBUSDT  = COMPLETE
DOGEUSDT = COMPLETE

remaining:
PEPEUSDT
ADAUSDT
TRXUSDT
AVAXUSDT
```

Post-cycle safety:

```text
collector process = 0
downloader process = 0
A2 timer = active
Unified BS timer = active
Signal Dev timer = active
F4 Web = active
free disk ~= 195.10 GiB
failures = 0
```

The next timer-owned cycle is scheduled around:

```text
2026-09-25 22:24:58 WIB
```

No manual follow-up is required.


## Phase A Top-10 final closeout — 2026-09-25

Final runtime evidence supplied from the production VPS:

```text
status = COMPLETE
completed_count = 10
remaining_count = 0
remaining_symbols = []

AVAXUSDT:
  ZIP = 56
  CHECKSUM = 56
  PART = 0
  DOWNLOADED = 56
  ERROR = 0
  downloader_status = PASS
  returncode = 0
  status = COMPLETE
```

Final frozen Phase-A cohort:

```text
BTCUSDT   COMPLETE
ETHUSDT   COMPLETE
SOLUSDT   COMPLETE
XRPUSDT   COMPLETE
BNBUSDT   COMPLETE
DOGEUSDT  COMPLETE
PEPEUSDT  COMPLETE
ADAUSDT   COMPLETE
TRXUSDT   COMPLETE
AVAXUSDT  COMPLETE
```

Final AVAX collector run:

```text
cycle_started_at = 2026-09-25T14:09:15.368716Z
finished_at = 2026-09-25T14:12:57.893994Z
runtime_seconds = 222.525
source_git_sha = 55af36abdb618120fd12405a0ad210ce68f18118
```

Final safety evidence:

```text
decision_authority = NONE
ready_mutation = false
paper_mutation = false
telegram_mutation = false
be_mutation = false
live_order_change = false

load1 = 0.27001953125
max_load1 = 1.5
MemAvailable = 10,271,674,368 bytes
free disk = 208,878,895,104 bytes
resource guard reasons = []
```

Phase A H2.2 is therefore closed.

The timer is no longer needed for Phase A because every frozen cohort member is
complete. It should be disabled before H2.3 to avoid periodic no-op collector
runs. Phase B expansion to 40 total coins remains intentionally unselected until
Phase-A normalization/replay analysis has been reviewed.

Next phase:

```text
H2.3 = normalize raw 1m historical data
derive = 5m, 15m, 1h, 4h, 1d, W1
required timestamp boundary =
  <= 2024-12-31: milliseconds
  >= 2025-01-01: microseconds
```


## Phase A timer retirement — 2026-09-25

After Phase-A completion reached 10/10, the H2.2 auto-collector timer was
retired to prevent periodic no-op collection cycles.

Verified production state:

```text
TIMER_ACTIVE=inactive
TIMER_ENABLED=disabled
SERVICE_ACTIVE=inactive
AUTO_PROCESS_COUNT=0
DOWNLOADER_PROCESS_COUNT=0
```

Critical production workloads remained healthy:

```text
A2 timer = active
Unified BS timer = active
Signal Dev timer = active
F4 Web = active
```

H2.2 Phase A is fully closed. No historical archive collector is scheduled.

Next research stage remains H2.3 historical normalization for the frozen 10-coin
Phase-A cohort.
