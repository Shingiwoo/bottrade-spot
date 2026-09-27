# Spot V4 — Phase-B 40 Data Foundation V1

**Date:** 2026-09-26  
**Status:** IN_PROGRESS_SAFE_CHECKPOINT  
**Decision authority:** NONE  
**Trading-path mutation:** NONE

## Purpose

Start Priority 1 from the active Strategy workflow:

```text
FREEZE PHASE-B TOTAL-40 COHORT
↓
BUILD HISTORICAL 1M DATA FOUNDATION
↓
CHECKSUM / NORMALIZE / DERIVE
↓
HISTORICAL UNIVERSE
↓
STRATEGY GROUND-TRUTH REPLAY
```

This work remains historical research only. It does not mutate Strategy,
Canonical READY, paper decisions, Telegram, BE, or live-order authority.

## Source-of-truth recheck

The active workflow handoff from PR #387 remains the governing plan, but the
repository moved after that merge.

Session starting Git state:

```text
PR #387 merge       = 2a4c2dbf50598cdddd99043e8eea11faa0490e87
main observed start = b72d543a2098c2573707f9470e454841f59697bb
```

The intervening commits are research changes around Market Mover / Fresh
Rotation and do not revoke the Phase-B workflow contract.

VPS:

```text
host = vmi3305168 / control-plane
runtime = /home/coin_screener_v4_0_0_rc1_1
/home/bottrade-spot-sync = stale preparation checkout; not source of current main
```

SGT-3 was also rechecked during this session:

```text
status = PASS
source_captured_at = 2026-09-26T09:28:35.072413Z
observed_at = 2026-09-26T09:30:01.997594Z
source_age_min = 1.448753
source_symbol_count = 52
feature_error_counts = {}
decision_authority = NONE
READY/PAPER/Telegram/BE mutations = false
```

## Frozen selection policy

The Phase-A ten symbols remain immutable:

```text
BTCUSDT
ETHUSDT
SOLUSDT
XRPUSDT
BNBUSDT
DOGEUSDT
PEPEUSDT
ADAUSDT
TRXUSDT
AVAXUSDT
```

Phase-B will be total 40, not a replacement top-40.

The intended membership rule is:

```text
Phase-A frozen 10
+
30 archive-derived historical additions
```

Forbidden:

```text
current exchangeInfo pairlist
current live ranking as historical membership
future outcome labels
```

Implemented selection source:

```text
Binance public data archive S3 prefixes
1d historical archive
2024-01-01 -> 2026-09-24
```

A bounded two-stage historical-liquidity method is used:

1. archive-only candidate discovery;
2. deterministic stable/fiat/leveraged-token exclusion;
3. distributed 2024-2026 archive sample for liquidity prefilter;
4. top-120 prefilter candidates;
5. exact 998-day full-window verification;
6. full-window median daily quote-volume ranking;
7. preserve Phase-A 10 and add the top 30 qualifying symbols.

The prefilter is a cohort-design optimization only. It has no trading authority.

## Implementation

Added:

```text
scripts/spot_v4_phase_b_40_cohort_freeze_v1.py
tests/test_spot_v4_phase_b_40_cohort_freeze_v1.py
```

The freezer explicitly persists:

```text
current_pairlist_used = false
current_exchangeinfo_used = false
source_policy = BINANCE_PUBLIC_ARCHIVE_ONLY
audit window = 998 days
Phase-A preserved = true
```

It also now enforces the same operational resource boundaries used by the
historical pipeline:

```text
max load1 = 1.5
minimum MemAvailable = 3 GiB
minimum free disk = 120 GiB
default workers = 6
```

## Verification

Static/dependency-free verification:

```text
Python compile = PASS
cohort invariant tests = 6/6 PASS
```

Covered:

- exact 998-day boundary;
- exact frozen Phase-A membership;
- stable/fiat/leveraged-token exclusions;
- Binance archive timestamp normalization;
- required archive periods;
- deterministic order-sensitive cohort digest.

The VPS system Python and runtime venv do not include pytest, so the same test
functions were executed through a dependency-free assertion runner. This is an
environment fact, not a test failure.

## Resource-guard incident and safe stop

The first prototype used too much concurrency. Tool timeouts also left three
duplicate research processes alive. All three were identified by exact
command-line match and terminated. No production process was touched.

The optimized detached probe was then stopped when:

```text
load1 = 1.73
historical project guard = 1.5
```

No Phase-B cohort was accepted from that interrupted run.

At session closeout:

```text
Phase-B freezer process = 0
Phase-B cohort JSON = NOT CREATED / NOT FROZEN
new Phase-B raw 1m archive = NOT STARTED
Phase-B H2.3 normalization = NOT STARTED
Phase-B H3 historical universe = NOT STARTED
Strategy replay = NOT STARTED
production mutation = false
```

The host load remained above the historical guard after the research process
was stopped, so this session deliberately did not restart the workload.

## Binance archive contract retained

The existing H2.2/H2.3 contract remains unchanged:

```text
raw source = data.binance.vision
ZIP checksum = official .CHECKSUM / SHA-256
raw ZIP = immutable after validation
through 2024-12-31 timestamp source unit = milliseconds
from 2025-01-01 timestamp source unit = microseconds
canonical normalized unit = epoch milliseconds UTC
derived = 5m / 15m / 1h / 4h / 1d / W1
synthetic missing candles = forbidden
```

## Exact next step

Only when the normal historical resource guard passes:

```text
run cohort freezer at bounded concurrency
↓
verify exact 40 + digest + 998-day coverage
↓
commit frozen cohort config
↓
bounded H2.2 raw 1m collection for Phase-B additions
↓
checksum verification
↓
H2.3 normalize/derive
↓
H3 point-in-time historical universe
```

Do not start Strategy conclusions until the Phase-B 40 historical foundation is
complete enough for replay.


## Continuation — resumable exact cohort freeze

The exact Phase-B cohort freezer was hardened before accepting any membership result.

New operational properties:

```text
default workers = 2
chunk size = 20
cache = per-symbol / per-stage JSON
resume = YES
resource guard checked between chunks = YES
partial result accepted as frozen cohort = NO
```

Source-error policy is fail-closed:

```text
HTTP 404 from a historical archive period
= structural absence / historical non-continuity evidence
= may be cached

timeout / 5xx / DNS / transport / retry exhaustion
= transient source error
= must NOT become a membership decision
= must be retried
= freezes are deferred while such errors remain
```

A fail-closed finalizer was added:

```text
scripts/spot_v4_phase_b_40_cohort_finalize_v1.py
```

It refuses to emit canonical config unless all of the following are true:

```text
freeze status = PASS_PHASE_B_40_COHORT_FROZEN
exact symbols = 40
Phase-A frozen prefix = exact 10
Phase-B additions = exact 30
audit window = 2024-01-01 -> 2026-09-24 = 998 days
every selected row = 998 observed days
current_pairlist_used = false
current_exchangeinfo_used = false
symbol digest = exact recomputation
```

The H2.2 archive collector was also generalized to accept the future frozen
`SPOT_V4_PHASE_B_40_COHORT_V1` model without changing the existing Phase-A
cohort contract.

Static dependency-free verification after these changes:

```text
Phase-B freezer / cache / source-error tests = PASS
Phase-B finalizer tests = PASS
H2.2 Phase-B cohort contract tests = PASS
combined = 20/20 PASS
```

Latest Binance public-data documentation was rechecked during this continuation.
The project contract remains aligned with the upstream source:

```text
source = data.binance.vision
daily + monthly public archives = supported
Spot timestamps from 2025-01-01 onward = microseconds
ZIP integrity companion = .CHECKSUM / SHA-256
```

The exact 40-symbol membership and digest are intentionally not recorded here
until the full guarded audit reaches PASS.


## Guarded runtime checkpoint — continuation session

The exact freezer was executed against the production VPS only while the
historical resource guard allowed it.

Observed progression:

```text
attempt 1:
  cache reached = 120 symbols
  load1 crossed guard = 1.5376 > 1.5
  result = DEFER_RESOURCE_GUARD_DURING_PREFILTER

attempt 2:
  cache reached = 180 symbols
  sample PASS = 65
  structural 404 = 115
  transient source errors = 0
  load1 crossed guard = 1.7397 > 1.5
  result = DEFER_RESOURCE_GUARD_DURING_PREFILTER

two-worker resume:
  start guard observed = 1.8711 > 1.5
  result = SKIP_RESOURCE_GUARD
  archive work performed = none
```

The load spikes were traced to concurrent production/research workloads,
including the main discovery screener and canonical paper cycle. Those
workloads were not stopped or altered for Phase-B.

Persistent resumable cache:

```text
/mnt/spot/ext/tmp/phaseb40-freeze-20260926/
  phase_b_40_cohort.cache/
```

Current safe checkpoint:

```text
sample cache rows = 180
sample pass = 65
sample structural absence = 115
sample transient errors = 0
full-audit cache rows = 0
cohort frozen = NO
Phase-B raw 1m started = NO
```

Next action is intentionally:

```text
wait for resource guard PASS
-> resume from existing cache with 2 workers
-> complete archive-only prefilter
-> complete exact 998-day audit of prefilter cohort
-> run fail-closed finalizer
-> commit frozen 40-symbol config
```

No partial cache state is authorized as historical membership.


## Monthly-chunked 998-day audit — 2026-09-26

The full-window acceptance requirement remains unchanged:

```text
2024-01-01 -> 2026-09-24
required calendar coverage = 998 / 998 days
```

The execution model is now changed from one large per-symbol full-window job to
bounded monthly checkpoints.

Atomic audit layout:

```text
2024-01 ... 2024-12
2025-01 ... 2025-12
2026-01 ... 2026-08
2026-09-partial (01 -> 24)

atomic period count = 33
```

Default runtime budget:

```text
max period tasks per invocation = 3
period task execution = sequential
resource guard = checked before every period task
cache = per-symbol / per-period JSON
resume = exact next missing period
```

Each successful period stores the daily quote-volume values for that period.
The final liquidity statistic is explicitly **not** a median of monthly
medians. After all required periods pass, all daily values are concatenated in
calendar order, exact 998/998 coverage and duplicate-day absence are checked,
and only then is the global median daily quote volume computed.

A structural historical 404 terminates that symbol as incomplete. Transient
HTTP/network/timeout errors are not accepted as historical membership evidence
and defer the audit for retry.

Implementation:

```text
scripts/spot_v4_phase_b_40_monthly_chunk_audit_v1.py
scripts/spot_v4_phase_b_40_cohort_freeze_v1.py schema 1.2
```

Verification:

```text
33 atomic periods                         PASS
atomic days sum to 998                    PASS
3-period bounded cycle + resume           PASS
global daily median, not monthly medians  PASS
resource guard stops before work          PASS

combined Phase-B freezer/finalizer/H2.2 tests = 25/25 PASS
```

Latest Binance public-data documentation was rechecked. Public Spot archives
remain daily/monthly; Spot timestamps from 2025-01-01 onward are microseconds;
ZIP files have companion .CHECKSUM SHA-256 evidence.

This change reduces runtime pressure only. It does not relax the exact
historical coverage requirement and does not mutate Strategy, READY, PAPER,
Telegram, BE, or live trading.


## Continuation checkpoint — direct-entrypoint fix + prefilter progress

A runtime integration issue was found before any new archive work was accepted:

```text
python3 scripts/spot_v4_phase_b_40_cohort_freeze_v1.py
-> ModuleNotFoundError: No module named 'scripts'
```

Cause: the monthly audit helper was imported as if `scripts/` were a Python
package. The freezer is invoked as a direct script in operations, so sibling
module loading must be path-safe.

Fix:

```text
load spot_v4_phase_b_40_monthly_chunk_audit_v1.py
by exact sibling Path(__file__) via importlib
```

Regression verification:

```text
direct --help entrypoint = PASS
combined Phase-B suite = 26/26 PASS
merge = PR #398
merge SHA = daf63f8dc82551f3aa37eb4c58d3300308594c98
```

After the fix, the archive-only prefilter resumed from the existing cache.
The guarded cycle advanced:

```text
sample cache rows: 180 -> 200
sample PASS: 73
sample structural absence: 127
sample transient source errors: 0
full monthly audit cache: 0
cohort frozen: NO
raw Phase-B 1m: NOT STARTED
```

The cycle stopped automatically when:

```text
load1 = 1.9150
max load1 guard = 1.5
status = DEFER_RESOURCE_GUARD_DURING_PREFILTER
```

No partial prefilter or monthly result is authorized as cohort membership.


## Continuation checkpoint — prefilter complete + monthly audit started

The archive-only prefilter is now complete:

```text
archive USDT discovered = 748
allowed after static exclusions = 676
sample cache rows = 676 / 676
prefilter execution profile = 1 worker / chunk 5
```

During this session a duplicate-process race was detected after a tool timeout.
Both duplicate Phase-B processes created by the session were explicitly stopped.
Cache integrity validation after cleanup:

```text
temporary files = 0
bad JSON files = 0
valid sample cache JSON = 645 at cleanup checkpoint
```

The resume was then protected with host-side `flock`, completed the remaining
sample tasks, and entered the bounded monthly audit.

Monthly audit first bounded cycle:

```text
status = IN_PROGRESS_BOUNDED
periods per symbol = 33
processed period tasks this run = 3
cached period tasks = 3
total period tasks = 3960
remaining period tasks = 3957
completed symbols = 0
structural absence this run = 0
transient source errors = 0
resource guard PASS
load1 = 0.6919
```

Cohort remains NOT FROZEN. Raw Phase-B 1m remains NOT STARTED.
Next action is to continue bounded monthly period tasks from the 3-period cache.


## Cached-prefilter monthly runner

After the prefilter reached 676/676, repeated freezer invocations were still
paying unnecessary S3 discovery/prefilter overhead. A dedicated bounded runner
now advances only the monthly audit from the immutable completed sample cache:

```text
scripts/spot_v4_phase_b_40_monthly_runner_v1.py
```

Fail-closed input contract:

```text
sample cache rows = exactly 676
sample transient cached errors = 0
sample PASS = 228
sample structural absence = 448
prefilter limit = 120
all Phase-A symbols present
prefilter digest = 3b38d4e0da6c9d956ea5a4655bbeb1d9cdcdb3581daf6a765af42a48f68171d6
```

The runner uses the same internal lock as the canonical freezer and the same
monthly cache. It does not use current exchangeInfo/current pairlist and does
not change Strategy or execution authority.

Combined Phase-B verification after this addition: 31/31 PASS.


## Monthly audit continuation checkpoint — 225 cached tasks

The cached-prefilter runner was used from exact Git main after PR #406.

Operational fixes active during this checkpoint:

```text
internal freezer lock = active (PR #405)
cached-prefilter monthly runner = active (PR #406)
current pairlist / exchangeInfo = NOT USED
period tasks per cycle = 3
resource guard checked before every period task
```

Observed progress:

```text
cached period tasks = 225 / 3960
completed symbol results = 6
remaining nominal period tasks = 3735
transient source errors = 0
last guard stop = LOAD1_GUARD
last observed load1 at stop = 1.6118
```

Exact completed 998/998 PASS symbols and global daily median quote volume:

```text
BTCUSDT  1,641,855,015.7708979
ETHUSDT  1,031,727,490.716545
SOLUSDT    470,227,396.032515
XRPUSDT    223,606,400.24040002
BNBUSDT    142,895,805.084865
PEPEUSDT   120,451,572.61260504
```

Each PASS above has:

```text
observed_days = 998
expected_days = 998
period_count = 33
status = PASS
```

The audit stopped rather than overriding the frozen load1 <= 1.5 guard.
Cohort remains NOT FROZEN and raw Phase-B 1m remains NOT STARTED.


## Monthly audit continuation checkpoint — 314 cached tasks

Continuation from the 225-task checkpoint used the cached-prefilter runner with
the internal nonblocking lock and the same 3-period bounded cycle.

Observed progress:

```text
cached period tasks = 314 / 3960
completed 998/998 symbol results = 9
remaining nominal period tasks = 3646
transient source errors = 0
temporary cache files = 0
bad cache JSON files = 0
last stop = DEFER_RESOURCE_GUARD
last stop load1 = 1.82177734375
```

Completed 998/998 PASS symbols:

```text
BTCUSDT
ETHUSDT
SOLUSDT
XRPUSDT
BNBUSDT
PEPEUSDT
DOGEUSDT
SUIUSDT
ADAUSDT
```

The latest completed additions are DOGEUSDT, SUIUSDT and ADAUSDT. The cache
remains atomic per period, so the guard may stop a 3-task cycle after fewer
than three new period files; the resulting 314-task checkpoint is valid.

No current exchangeInfo/current pairlist was used. Cohort remains NOT FROZEN
and raw Phase-B 1m remains NOT STARTED.


## Monthly audit continuation checkpoint — 317 cached tasks

This continuation started from the canonical 314-task checkpoint.

Runtime observations:

```text
starting cache = 314
new validated period tasks = 3
current cache = 317 / 3960
completed 998/998 symbols = 9
remaining nominal period tasks = 3643
transient source errors = 0
temporary cache files = 0
```

The VPS was dominated by production/research bursts during most of this
session. Observed load1 moved through approximately:

```text
2.47 -> 2.20 -> 1.60 -> 1.40 PASS
audit cycle -> 1.579 DEFER_RESOURCE_GUARD
later 1.48 PASS -> 1.877 SKIP_RESOURCE_GUARD
later 1.43 PASS -> 1.633 SKIP_RESOURCE_GUARD
```

No production workload was stopped or modified. The frozen Phase-B load guard
remained at load1 <= 1.5 and was not relaxed.

The single successful cycle added exactly three atomic monthly period tasks.
No completed-symbol membership changed from the 314-task checkpoint:

```text
BTCUSDT
ETHUSDT
SOLUSDT
XRPUSDT
BNBUSDT
PEPEUSDT
DOGEUSDT
SUIUSDT
ADAUSDT
```

Binance public-data documentation was rechecked during this continuation:
daily/monthly archives remain supported, Spot archive timestamps from
2025-01-01 onward are microseconds, and ZIP files have companion SHA-256
.CHECKSUM files.

Cohort remains NOT FROZEN and raw Phase-B 1m remains NOT STARTED.


## Monthly audit continuation checkpoint — 320 cached tasks

Continuation from the canonical 317-task checkpoint accepted one bounded cycle:

```text
starting cache = 317
new validated period tasks = 3
current cache = 320 / 3960
completed 998/998 symbols = 9
remaining nominal period tasks = 3640
transient source errors = 0
temporary cache files = 0
bad cache JSON files = 0
```

No completed-symbol membership changed in this session. The nine completed
998/998 PASS symbols remain:

```text
BTCUSDT
ETHUSDT
SOLUSDT
XRPUSDT
BNBUSDT
PEPEUSDT
DOGEUSDT
SUIUSDT
ADAUSDT
```

Most of this session was resource-guard blocked by production/research bursts.
Observed load1 included values above the frozen 1.5 threshold, including
approximately 3.16, 2.92, 1.91, 1.69, 1.59 and 1.66. The successful cycle ran
when the guard passed and advanced exactly three atomic monthly period tasks.

The worktree was normalized to exact main SHA
`e01025432b4983485101a026642b38177c8d33b0` before the accepted cycle.

Binance public-data documentation was rechecked: daily/monthly archives remain
supported, Spot archive timestamps from 2025-01-01 onward are microseconds, and
ZIP files have companion SHA-256 .CHECKSUM files.

No production workload was stopped or modified. Cohort remains NOT FROZEN and
raw Phase-B 1m remains NOT STARTED.


## Persistent guarded monthly audit daemon

To remove the need for manual continuation sessions, Phase-B now has a
persistent guarded daemon:

```text
scripts/spot_v4_phase_b_40_monthly_guarded_daemon_v1.py
```

Contract:

```text
runner = SPOT_V4_PHASE_B_40_MONTHLY_RUNNER_V1
runner budget = 3 period tasks / invocation
load1 precheck = <= 1.5
runner resource guard = still authoritative
guard wait = 20 seconds
transient-source wait = 120 seconds
prefilter digest = fail-closed exact match
nominal total period tasks = 3960
daemon singleton lock = required
explicit stop-file = supported
```

The daemon remains alive while resource guard is blocked, pauses without doing
archive work, resumes automatically from existing cache when the guard passes,
and exits on terminal monthly-audit `COMPLETE`.

Important: 3960 is the nominal maximum (120 symbols x 33 periods). A symbol
that becomes terminal `STRUCTURAL_ABSENCE` may cause the canonical audit to
reach `COMPLETE` with fewer than 3960 cached period files because remaining
periods for that symbol are intentionally skipped fail-closed.

Terminal COMPLETE does NOT automatically run:

```text
cohort finalizer
exact Phase-B 40 freeze
raw 1m collection
H2.3 normalization
Strategy replay
PAPER/READY/Telegram/BE/live changes
```

Combined Phase-B verification after daemon addition: 36/36 PASS.


## Persistent guarded daemon deployed

Deployment:

```text
deploy SHA = b1915e912c45653fec880102e8309a167a78af23
daemon model = SPOT_V4_PHASE_B_40_MONTHLY_GUARDED_DAEMON_V1
PID at deploy = 1743916
PPID after detach = 1
runner budget = 3 period tasks / invocation
load1 guard = <= 1.5
reboot resilience = user @reboot cron
root required = NO
```

Runtime files:

```text
state  = /mnt/spot/ext/tmp/phaseb40-freeze-20260926/phase_b_40_monthly_guarded_daemon_state.json
pid    = /mnt/spot/ext/tmp/phaseb40-freeze-20260926/phase_b_40_monthly_guarded_daemon.pid
log    = /mnt/spot/ext/tmp/phaseb40-freeze-20260926/phase_b_40_monthly_guarded_daemon.log
lock   = /mnt/spot/ext/tmp/phaseb40-freeze-20260926/phase_b_40_monthly_guarded_daemon_v1.lock
stop   = /mnt/spot/ext/tmp/phaseb40-freeze-20260926/phase_b_40_monthly_guarded_daemon.stop
cron backup = /mnt/spot/ext/tmp/phaseb40-freeze-20260926/crontab.before-phaseb-daemon-reboot.txt
```

Independent post-launch verification confirmed the daemon survived its launch
shell and was adopted by PID 1. Initial live progress after deployment:

```text
status = RUNNING
accepted cycles = 8
state cached period tasks = 344
state remaining period tasks = 3616
completed symbol count = 10
transient error count = 0
state load1 = 0.6796875
actual cache files at same inspection = 346
```

The difference between state-cache and filesystem-cache is expected while a
3-task runner invocation is in progress; state is atomically updated after the
runner cycle returns.

User crontab was preserved and one marked `@reboot` line was appended. The
daemon singleton lock prevents duplicate runtime after reconnect/reboot.

From this deployment onward, live audit progress authority is the daemon state
file above, not the static Git checkpoint count.

The daemon stops at terminal monthly-audit COMPLETE and does not automatically
run the cohort finalizer, raw 1m collection, H2.3, Strategy replay, or any
trading-authority mutation.


## Phase-B total-40 cohort frozen and finalized

The persistent monthly audit reached terminal COMPLETE:

```text
daemon status = COMPLETE
runner status = COMPLETE
nominal period tasks = 3960
cached period files = 3839
terminal structural-absence skipped periods = 121
completed symbol summaries = 120
transient source errors = 0
```

The canonical freezer was then rerun from the completed archive cache on exact
Git SHA:

```text
3ad0ccabae11413815e2f3898beec7bfd4d48631
```

Freezer result:

```text
status = PASS_PHASE_B_40_COHORT_FROZEN
archive USDT discovered = 748
sample PASS = 228
full-window PASS = 116
full-window terminal non-PASS = 4
selected total = 40
Phase-A frozen = 10
Phase-B additions = 30
symbol digest = 46ae23c0484a7ae136746a3e78e9d2c9c0ac300939991ba372d230f7a13dd684
freeze file sha256 = baf786423763b9d4afac5a7cca4af42d4c9c7fd026d0a45c5ccdb992aad7f7b4
```

Fail-closed finalizer result:

```text
status = PASS_PHASE_B_40_CANONICAL_CONFIG_FINALIZED
config model = SPOT_V4_PHASE_B_40_COHORT_V1
config status = FROZEN
target total = 40
all selected rows observed_days = 998
current pairlist used = false
current exchangeInfo used = false
config file sha256 = 8325c02fbaaf9e133108fa1738ac2287600f39121d3502f9f65ab1e2b8e879c8
```

Canonical config:

```text
config/spot_v4_phase_b_40_cohort_v1.json
```

Exact cohort:

```text
BTCUSDT, ETHUSDT, SOLUSDT, XRPUSDT, BNBUSDT,
DOGEUSDT, PEPEUSDT, ADAUSDT, TRXUSDT, AVAXUSDT,
SUIUSDT, LINKUSDT, NEARUSDT, WLDUSDT, LTCUSDT,
ARBUSDT, BONKUSDT, FETUSDT, UNIUSDT, AAVEUSDT,
SHIBUSDT, SEIUSDT, DOTUSDT, BCHUSDT, APTUSDT,
FILUSDT, FLOKIUSDT, OPUSDT, RUNEUSDT, HBARUSDT,
TIAUSDT, INJUSDT, CRVUSDT, ORDIUSDT, PENDLEUSDT,
ICPUSDT, XLMUSDT, GALAUSDT, LDOUSDT, CAKEUSDT
```

Independent invariants verified:

```text
40 unique symbols = PASS
Phase-A exact first-10 prefix = PASS
membership labels 10 + 30 = PASS
all selected status PASS = PASS
all selected observed_days 998 = PASS
freeze/config symbol digest parity = PASS
```

The completed monthly daemon reboot cron was retired after terminal COMPLETE.
The existing SGT-3 user cron was preserved unchanged.

Raw Phase-B 1m collection remains NOT STARTED at this freeze checkpoint.


## H2.2 raw-1m collection started + guarded daemon

Canonical Phase-B total-40 is frozen and merged. H2.2 dry-run from exact
canonical config returned:

```text
critical services active = none
resource guard = PASS
seeded completed = 4 / 40
remaining = 36
```

First bounded live cycle completed XRPUSDT:

```text
status = PASS
completed = 5 / 40
remaining = 35
XRP downloader status = PASS
XRP counts = DOWNLOADED 0 / ERROR 0 / SKIP_VALID 56
```

A persistent guarded H2.2 daemon is added:

```text
scripts/spot_v4_phase_b_h2_2_guarded_daemon_v1.py
```

Contract:

```text
max symbols / cycle = 1
max files / symbol = 8
runtime max / cycle = 300s
load1 guard = <= 1.5
critical-service guard remains canonical
PASS -> continue
SKIP_CRITICAL_WORKLOAD / SKIP_RESOURCE_GUARD -> wait
PARTIAL_ERROR -> bounded retry
COMPLETE -> daemon exits
no auto H2.3
```

Relevant verification: 9/9 PASS.


## H2.2 guarded daemon deployed

Deployment was normalized to an immutable exact-Git directory:

```text
deploy SHA = ac944e9b1cb69e09bd217bc28145e4b185acc55a
deploy root = /mnt/spot/ext/tmp/phaseb-h22-daemon-ac944e9b
launcher = /mnt/spot/ext/tmp/phaseb-h22-daemon-ac944e9b/launch_h22_daemon.sh
launcher sha256 = ee8f7edd34a8b0a0c681959a3b70cc2bcdead8907ca404043c78b82f503c2bb8
daemon pid at immutable deploy = 1878490
root required = NO
```

The original mutable-worktree daemon was stopped gracefully after completing
ADAUSDT. H2.2 progress at handoff:

```text
completed = 8 / 40
remaining = 32
completed new symbols reconciled in this session:
XRPUSDT, DOGEUSDT, PEPEUSDT, ADAUSDT
all observed downloader errors = 0
```

Reboot resilience is installed via a short user-cron entry:

```text
@reboot sleep 60 && /mnt/spot/ext/tmp/phaseb-h22-daemon-ac944e9b/launch_h22_daemon.sh
```

Existing SGT-3 cron was preserved. Pre-change crontab backup:

```text
/mnt/spot/ext/tmp/phaseb40-freeze-20260926/crontab.before-h22-immutable-reboot.txt
```

Daemon runtime state:

```text
/mnt/spot/ext/tmp/phaseb40-freeze-20260926/phase_b_h2_2_guarded_daemon_state.json
```

At immutable launch the daemon correctly entered WAIT_GUARD when load1 was
1.6621 > 1.5. It resumes automatically when the canonical guards pass.

Do not run parallel manual H2.2 collector cycles while this daemon is active.
At H2.2 COMPLETE, verify receipts before starting H2.3.


## H2.2 bounded-progress classification fix

Observed production defect on SUIUSDT:

```text
downloader_status = PASS
counts.DOWNLOADED = 8
counts.ERROR = 0
planned_files = 56
visited_files = 40
work_attempted_files = 8
```

The H2.2 autocollector incorrectly classified this valid bounded batch as
`ERROR` solely because `visited_files != planned_files`. The guarded daemon
then accumulated five false `PARTIAL_ERROR` cycles and halted.

Fixed classification:

```text
downloader PASS
+ ERROR = 0
+ visited == planned
  => COMPLETE

downloader PASS
+ ERROR = 0
+ visited < planned
+ work_attempted_files > 0
  => IN_PROGRESS_BOUNDED

otherwise
  => ERROR (fail closed)
```

`IN_PROGRESS_BOUNDED` is non-terminal, does not enter the failure map, and
allows the guarded daemon to continue the same symbol in later bounded cycles.

The fix does not relax resource guards, checksum validation, critical-service
guards, archive immutability, cohort membership, or H2.3 gating.

Relevant regression suite: 13/13 PASS.


## H2.2 bounded-progress fix deployed and runtime-verified

Fix PR:

```text
PR #418
merged SHA = 38559649f44d45dff4de4bd501ff8935fe60849f
```

Immutable deployment:

```text
deploy root = /mnt/spot/ext/tmp/phaseb-h22-daemon-38559649
launcher = /mnt/spot/ext/tmp/phaseb-h22-daemon-38559649/launch_h22_daemon.sh
launcher sha256 = 3ec5bf438147712615dbe433907574a61fb5cd89d819ded0812c59eb41466cfd
pid at deployment = 1971402
root required = NO
```

User reboot cron was updated to the new immutable launcher. Existing non-Phase-B
cron entries were preserved.

Runtime proof on SUIUSDT:

```text
old false-error state:
PASS / DOWNLOADED=8 / ERROR=0 / visited=40 / planned=56
=> incorrectly ERROR

after fix:
PASS / DOWNLOADED=8 / ERROR=0 / visited=48 / planned=56
=> IN_PROGRESS_BOUNDED

next bounded cycle:
PASS / DOWNLOADED=8 / ERROR=0 / visited=56 / planned=56
=> COMPLETE
```

The SUI failure entry was removed during bounded progress and SUIUSDT is now
terminal COMPLETE.

H2.2 progress after runtime verification:

```text
completed = 11 / 40
remaining = 29
partial error counter after redeploy = 0
daemon = active
resource guard remains load1 <= 1.5
```

No checksum, archive immutability, critical-service, resource, cohort, H2.3, or
trading-authority guard was relaxed.

Binance public-data contract was rechecked before the fix: Spot archives remain
daily/monthly, Spot timestamps from 2025-01-01 are microseconds, and archive ZIP
files have companion SHA-256 CHECKSUM files.


## H2.2 terminal completion and H2.3 Phase-B continuation

H2.2 guarded collection reached terminal completion:

```text
status = COMPLETE
completed = 40 / 40
remaining = 0
failures = 0
partial errors = 0
target end = 2026-09-24 for all 40
cohort digest = 46ae23c0484a7ae136746a3e78e9d2c9c0ac300939991ba372d230f7a13dd684
```

The H2.2 reboot cron was retired after terminal verification. Existing SGT-3
cron remained unchanged.

H2.3 canonical implementation already exists:

```text
scripts/spot_v4_h2_3_normalize_derive_v1.py
docs/releases/SPOT_V4_H2_3_NORMALIZE_DERIVE_V1.md
```

H2.3 preflight against the exact frozen Phase-B 40:

```text
isolated python = 3.14.4
numpy = 2.5.3
pyarrow = 25.0.1
canonical H2.3 tests = 8 / 8 PASS
existing valid manifests = 10 / 40
invalid existing manifests = 0
missing Phase-B additions = 30
critical services active = none
resource guard = PASS
Spot dataset size ≈ 3.18 GB
filesystem free ≈ 181 GB
```

The existing Phase-A 10 manifests satisfy the Phase-B H2.3 completion contract
and therefore must be reused rather than recomputed.

A guarded Phase-B H2.3 daemon is added:

```text
scripts/spot_v4_phase_b_h2_3_guarded_daemon_v1.py
```

Contract:

```text
frozen cohort exact digest required
seed existing valid H2.3 manifests
one missing symbol per cycle
isolated pyarrow environment only
ionice class 2 priority 7
nice priority 10
load1 guard <= 1.5
minimum MemAvailable = 3 GiB
minimum filesystem free = 120 GiB
Spot dataset budget = 60 GiB
critical-service guard retained
raw CHECKSUM + ZIP CRC revalidated by canonical H2.3 runner
manifest must pass exact row/derived-count invariants after each PASS
invalid existing manifest = HALT fail closed
symbol timeout = HALT fail closed
terminal 40/40 = daemon exits
no automatic H3
```

Manifest acceptance requires:

```text
normalized 1m rows = 1,437,120
first open = 1704067200000
last open = 1790294340000
missing 1m bars = 0

5m  = 287,424 complete
15m = 95,808 complete
1h  = 23,952 complete
4h  = 5,988 complete
1d  = 998 complete
W1  = 142 complete

W1 incomplete buckets skipped = 1
all other incomplete buckets = 0
normalized parquet partitions = 33
derived parquet files = 198
```

Combined H2.3 + guarded-daemon regression suite: **14 / 14 PASS**.

No Strategy replay, PAPER, READY, Telegram, BE, or live authority is introduced.


## H2.3 guarded daemon deployed

Deployment:

```text
merge / deploy SHA = 90c1ddcf7eabbdb81d045ad8efcc3ed1562eb212
deploy root = /mnt/spot/ext/tmp/phaseb-h23-daemon-90c1ddcf
launcher = /mnt/spot/ext/tmp/phaseb-h23-daemon-90c1ddcf/launch_h23_daemon.sh
launcher sha256 = 1f6a1bb5e1ed1398fdd87297ed8a3e4bb1a94916e6df5ff3cddfde0417b29e75
pid at deployment = 2033681
root required = NO
```

User reboot cron:

```text
@reboot sleep 60 && /mnt/spot/ext/tmp/phaseb-h23-daemon-90c1ddcf/launch_h23_daemon.sh
```

Existing SGT-3 cron was preserved. Pre-change crontab backup:

```text
/mnt/spot/ext/tmp/phaseb40-freeze-20260926/crontab.before-h23-deploy-20260927T053107Z.txt
```

Runtime state:

```text
/mnt/spot/ext/tmp/phaseb40-freeze-20260926/phase_b_h2_3_guarded_daemon_state.json
```

The daemon immediately reused the 10 valid Phase-A manifests and processed
SUIUSDT as the first missing Phase-B symbol.

SUIUSDT runtime acceptance:

```text
status = PASS
source checksum verified = true
normalized 1m rows = 1,437,120
first open = 1704067200000
last open = 1790294340000
missing 1m bars = 0

5m  = 287,424 complete / 0 incomplete
15m = 95,808 complete / 0 incomplete
1h  = 23,952 complete / 0 incomplete
4h  = 5,988 complete / 0 incomplete
1d  = 998 complete / 0 incomplete
W1  = 142 complete / 1 partial skipped

normalized parquet partitions = 33
derived parquet files = 198
manifest source Git SHA = 90c1ddcf7eabbdb81d045ad8efcc3ed1562eb212
```

Current H2.3 checkpoint after SUI runtime proof:

```text
complete = 11 / 40
remaining = 29
invalid manifests = 0
daemon = active
auto H3 = false
```

The daemon pauses on resource/critical-workload guards and resumes automatically.
Do not run parallel manual H2.3 normalization while the daemon is active.


## H2.3 terminal closeout / Phase-B H3 start

H2.3 reached terminal COMPLETE and was independently revalidated:

```text
H2.3 daemon terminal = PASS
strict manifests = 40 / 40 PASS
missing manifests = 0
invalid manifests = 0
cohort digest = 46ae23c0484a7ae136746a3e78e9d2c9c0ac300939991ba372d230f7a13dd684
```

Every selected symbol satisfies:

```text
normalized 1m rows = 1,437,120
first open = 1704067200000
last open = 1790294340000
missing 1m bars = 0
5m/15m/1h/4h/1d/W1 exact accepted counts
33 normalized partitions
198 derived files
```

The H2.3 reboot cron was retired after terminal verification; the existing
SGT-3 cron remained unchanged.

### Phase-B H3 support

Canonical H3 V1 was extended without changing the legacy Phase-A cohort
contract. Phase-B 40 now has explicit provenance:

```text
universe_scope = PHASE_B_TOTAL40
rank_scope = PHASE_B_40_ALTS_EXCLUDING_BTC_REFERENCE
fresh_rotation_reconstruction = CLOSED_BAR_PHASE_B_40_APPROXIMATION_V1
full_market_parity = false
current_pairlist_used = false
current_exchangeinfo_used = false
```

Phase-A keeps its legacy scope/field contract.

Phase-B one-week pilot:

```text
snapshots = 168
symbols = 40
rows = 6,720
future cutoff violations = 0
pilot artifact sha256 = af8a4f29bb3513f3a2742a4b03d739308b192d7caac8ef4855fd765227ceba89
```

Full Phase-B H3 uses three bounded yearly shards:

```text
2024 target snapshots = 8,784
2025 target snapshots = 8,760 (+ one prior-hour overlap for rank continuity)
2026 target snapshots = 6,408 (+ one prior-hour overlap for rank continuity)

final snapshots = 23,952
final rows = 958,080
```

Only target-year Parquet is merged; overlap rows are excluded from final output.
The shard validator requires zero duplicate (snapshot,symbol) rows, zero future
source cutoffs, Phase-B scope labels, and prior-rank continuity at 2025/2026
boundaries.

Guarded runner:

```text
scripts/spot_v4_phase_b_h3_guarded_daemon_v1.py
```

Safety:

```text
nice = 10
ionice = class2 priority7
load1 start guard <= 1.5
MemAvailable >= 3 GiB
filesystem free >= 120 GiB
critical-service guard retained
auto H4 = false
decision/execution authority = NONE
```

Combined H3 tests: **15 / 15 PASS**.


## Phase-B H3 guarded yearly-shard deployment

Deployment:

```text
PR = #422
deploy SHA = 4387225079b1dfacec274666c687fa2f3b0f3a6b
deploy root = /mnt/spot/ext/tmp/phaseb-h3-daemon-43872250
output root = /mnt/spot/ext/research/spot_v4_h3_phase_b_40_v1
launcher = /mnt/spot/ext/tmp/phaseb-h3-daemon-43872250/launch_h3_daemon.sh
launcher sha256 = dc24dd3f5d826a81afcdbafcccbf4c42bb7885bd38ad3ab8a1af7dd8fef841cd
pid at deploy = 2062794
root required = NO
```

Reboot resilience:

```text
@reboot sleep 60 && /mnt/spot/ext/tmp/phaseb-h3-daemon-43872250/launch_h3_daemon.sh
```

Existing SGT-3 cron was preserved.

Initial runtime proof:

```text
daemon status = RUNNING
current shard = 2024
completed shards = 0 / 3
resource guard = PASS
load1 at start = 0.4517
child nice = 10
child source = spot_v4_h3_historical_universe_v1.py
child cohort = frozen Phase-B 40
auto H4 = false
```

The H3 daemon is persistent and resumes after reboot. It validates every target
year before advancing. 2025/2026 use one prior-hour overlap for rank continuity,
but final merge excludes overlap rows.

Do not run parallel manual Phase-B H3 while the daemon is active. H4 remains
blocked until final H3 manifest is terminal PASS with 23,952 snapshots /
958,080 unique rows and zero future-cutoff violations.


## Phase-B H3 terminal closeout

The guarded yearly-shard reconstruction reached terminal completion:

```text
status = PASS_PHASE_B_H3_COMPLETE
shards = 3 / 3
snapshots = 23,952
symbols = 40
rows = 958,080
unique (snapshot,symbol) rows = 958,080
future cutoff violations = 0
current_pairlist_used = false
current_exchangeinfo_used = false
full_market_parity = false
auto H4 = false
```

Shard results:

```text
2024 rows = 351,360
sha256 = 26fc5a18ff48604d4713f0ce4457f00b33ddb4cf0cfd1e6793d63207809effa4

2025 rows = 350,400
sha256 = 22fcec76822f4b37716c2225f677bd260551d6b462a1eb56d3967cdb78f63299
first target snapshot prior-rank non-null alt count = 39

2026 rows = 256,320
sha256 = 89bf78f2be96259ccda6010b78a2c5e91cbbfa26e682a16e421cf94ed1f0a883
first target snapshot prior-rank non-null alt count = 39
```

Final manifest:

```text
/mnt/spot/ext/research/spot_v4_h3_phase_b_40_v1/final/manifest.json
sha256 = 769e2f5dd74d10e5577bb3b6ea6aa194c8815993361cf57d2c278633d59063ce
```

Independent final validation reread all target Parquet source-cutoff columns and
confirmed zero future-cutoff violations.

The H3 reboot cron was retired after terminal validation. Existing SGT-3 cron
remained unchanged.

Phase-B data-foundation/H3 sequence is now complete. Next canonical stage is
Phase-B adaptation of H4 Historical Causal Replay. H4 must not reuse Phase-A
scope labels or assume Phase-A H3 paths.


## Phase-B H4 causal replay adaptation

H3 terminal completion unblocked H4. The existing H4 replay and shard merger
were made multi-scope while preserving Phase-A behavior.

Validation:

```text
combined tests = 17 / 17 PASS
Phase-B H4 dry-run = PASS
active causal pilot = PASS
active pilot decision rows = 504
active pilot anchors = 5
future cutoff violations = 0
current pairlist used = false
outcome source read = false
```

Full replay will run through 33 monthly checkpoint-continuous shards with a hard
20-minute cap per shard and no automatic H5 transition.


## Phase-B H4 runtime deployment

H4 guarded monthly replay is now active from exact Git SHA:

```text
3e05b7538d00795360fb5ec2cc3d6c5347297eda
```

The first 2024-01 shard is frozen PASS and reused. A validator-only false halt
was corrected in PR #426; no historical evidence artifact was rewritten.

Current checkpoint:

```text
completed = 1 / 33 monthly shards
current = 2024-02
remaining = 32
future-cutoff errors = 0 in completed shard
daemon = persistent / reboot resilient
no auto H5
```


## Phase-B H4 terminal completion

Phase-B H4 Historical Causal Replay is now terminal COMPLETE.

```text
33 / 33 monthly shards PASS
23,952 source snapshots
22,048 processed snapshots
261,367 decision rows
2,140 immutable causal anchors
0 exact duplicate decision rows
0 future-cutoff violations
checkpoint chain = VERIFIED
H5 ready = true
```

Final manifest SHA256:

```text
3447e4c4994a6b24acdf845c575a0c15a57b488d398937fc129e5f7708503795
```

The final validator zero-value false halt was fixed in PR #428. No H4 evidence
was regenerated. Reboot continuation is retired and H5 remains explicitly
manual/change-controlled.


## Phase-B H5 terminal completion

H5 physical-vs-logical no-lookahead audit is complete.

```text
LOOKAHEAD_PASS_PHASE_B
7 / 7 targets PASS
9 / 9 observed lane-strategy-profile combinations covered
2024 / 2025 / 2026 covered
decision mismatches = 0
anchor mismatches = 0
stage mismatches = 0
physical future rows = 0
```

No H6 auto-start occurred.

Phase-B H5 closeout:

```text
/mnt/spot/ext/research/spot_v4_h5_phase_b_40_v1/H5_PHASE_B_CLOSEOUT.json
sha256 = a12315b43b07a7e28c982e302ae7513f31af81ab68016c3bc0c03c6638aa6020
```


## Phase-B H6 adaptation ready

H6 Historical A2 now has Phase-B H4/H5 provenance gates and a bounded
symbol-month Parquet cache for the larger 2,140-anchor population.

Pilot:

```text
25 / 25 rows PASS
provider boundary violations = 0
fetch errors = 0
semantic parity across cache hardening = PASS
```

Full H6 has not yet been accepted; it must run after merge from the exact Git
SHA.


## Phase-B H6 terminal completion

H6 post-anchor outcome evaluation is complete:

```text
2,140 / 2,140 anchors
2,140 unique exact-generation rows
39 symbols
0 duplicates
0 fetch errors
0 provider-boundary violations
H7 gate = READY_TO_START
```

Accepted source SHA:

```text
ba705626e45d29c908d6a846617971bc991c47a2
```

The full dataset was regenerated after PR #433 corrected the final H6 manifest
phase from the legacy Phase-A constant to `PHASE_B_TOTAL40`.

H6 does not feed future outcome evidence back into H4 and did not auto-start
H7.


## Phase-B H7 terminal completion

H7 temporal validation is complete:

```text
2,140 historical rows assigned exactly once
random split = false
duplicate rows = 0
historical/forward overlap = 0
horizon leakage = 0
maturity-rule violations = 0
```

Current Forward A2 snapshot contained 377 rows. Because 89 decisions overlapped
the historical H6 time range, only the 288 decision-time non-overlap rows were
accepted as natural-forward evidence.

```text
A3.2 gate = READY_WITH_SUPPORT_AWARE_CELL_POLICY
calibration performed = false
```


## Phase-B A3.2 terminal completion

Support-aware Expected Move calibration research is complete.

```text
historical cells = 9
Forward exact identity join = 288 / 288
research-ready calibrated case contracts = 1
below-minimum-edge distributions = 1
recent-OOS-failed historical distributions = 1
insufficient-support cells = 6
runtime Expected Move = PRECALIBRATION
automatic promotion = false
```

The only research-ready cell is
`MEDIUM / PULLBACK / PULLBACK_EXPANSION`, with development 48h MFE
P50/P75/P90 of approximately 5.54% / 10.91% / 18.23%.

This remains research evidence only. A4 must preserve fallback and promotion
boundaries.


## Phase-B A4 terminal completion

A4 research integration is complete:

```text
READY snapshot rows = 576
analytical overlays = 576
usable strategy/profile annotations = 422
fail-closed/unusable annotations = 154

research-ready Expected Move overlays = 19
OOS-fail overlays blocked = 63
below-edge-floor overlays = 311

entry/invalidation/target/exit copy failures = 0
plan/overlay hash failures = 0

runtime Expected Move = PRECALIBRATION
automatic promotion = false
```

Final Production Review may now run under separate change control. No production
promotion has occurred.


## Phase-B Final Production Review terminal completion

Final Production Review is complete with zero promotion.

```text
eligible sectors = 0
new promotion count = 0
production change required = false

Strategy/Profile gate = FAIL
Expected Move gate = FAIL
Magnitude gate = FAIL
Target gate = FAIL
Exit gate = FAIL
Lane = KEEP_CURRENT_CANONICAL
```

The closest Expected Move cell remains
`MEDIUM / PULLBACK / PULLBACK_EXPANSION`, but has only 8 mature exact Forward
48h rows versus the Final Review requirement of at least 30 with
`AVAILABLE_STRONG` support.

No production mutation or service restart was performed.


## Post-Final-Review Strategy root-cause confirmation

After the zero-promotion Final Production Review, Strategy remediation was
reopened because Phase-B SGT-2 proves that the observed H6 Strategy mix is
materially affected by late identity freeze.

```text
H6 anchors = 2,140
entry-state PULLBACK = 1,965
PULLBACK with valid expansion origin = 1,311
relabel share = 66.72%
```

Forward SGT-3 independently shows 15 of 19 READY links with expansion origin
later appear as entry-state PULLBACK.

Therefore the next Strategy task is not passive sample accumulation. It is:

```text
ORIGIN_STRATEGY_PRESERVATION_V1
+
exact forward TP1_FIRST / STOP_FIRST / AMBIGUOUS adjudication
```

before promotion evidence is accumulated again.

No production mutation has occurred.
