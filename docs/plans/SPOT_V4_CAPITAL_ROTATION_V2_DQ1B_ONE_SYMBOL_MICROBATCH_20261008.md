# BOTTRADE Spot V4 — DQ1B one-symbol 60s guarded microbatch

Date: 2026-10-08 WIB. Single-PR source-only operator alternative.
**Not a production deployment, not automatic execution, not a policy
exception and not proof of archive recovery.**

## Trigger: H14 15-minute capacity evidence

The exact #1008 observer measured 2026-10-08 14:06:09–14:21:09
WIB: 31 samples, 3 observed Unified BS timer transitions, 30/31
load1 above 1.5, only 1/31 <=1.5, maximum 4.605. The existing
4-symbol DQ1B operator script permits a 10-minute worker duration.
The existing protected Unified BS timer was observed firing about
every 5 minutes, making a 10-minute catch-up likely to overlap.
No continuous quiet window is proven; **do not** pause the timer,
force the 1.5 gate, or run the existing large batch as if it were safe.

## What changed in this PR

New operator-controlled script:
`scripts/spot_v4_capital_rotation_dq1b_one_symbol_microbatch_20261008.sh`

- Defaults to `--preview` (single symbol default BTCUSDT). Execute
  requires **owner-root SSH + explicit `--execute --ack-research-writes SYMBOL`**.
  Never run it automatically through SentinelX or from a scheduler.
- One explicit symbol from BTCUSDT, ETHUSDT, ONEUSDT, LSKUSDT per invocation.
  Existing DQ1B `--expected-last-date 2026-10-05`, target UTC
  2026-10-07, max four missing closed days, eight-contiguous-D1
  preflight and post-run checks remain unchanged. Date pinned
  **2026-10-08 UTC**; later days require a reviewed new plan.
- Root-owned isolated temporary Git clone, **exact SHA**
  `26a55c057b73dc4a0659682c92db451b434c29e9` (merged
  #996), clean tracked worktree, existing project venv Python/pandas.
  Source SHA and producer implementation are not modified.
- Verifies initial one-symbol DQ1B dry-run JSON and fail-closed
  load1 <=1.5, available memory >=3GiB, disk free >=120GiB.
  Canonical DQ1B wrapper **rechecks resource guard immediately before
  producer**; neither operator preview nor timer gate is permission
  to bypass that check.
- Execution requires `spot-v4-unified-bs-v1.timer` active; its
  `systemctl cat` must still include the observed OnCalendar
  5-minute schedule and RandomizedDelaySec=10; the corresponding
  service must be `inactive`, `Result=success`,
  `ExecMainStatus=0`. Unknown => refuse.
- Conservative nominal-calendar slice check: more than **70s
  after** preceding 5-minute UTC boundary and more than **90s
  before** next boundary. This accounts for the observed
  `AccuracyUSec=1min`, random delay up to 10s, and
  60-second process cap with 30-second margin. **This is a heuristic
  based on the observed timer contract, not a scheduler deadline
  guarantee.** Late starts and changes in timer semantics remain
  possible. If risk cannot be accepted, keep execute disabled.
- Existing `spot_v4_capital_rotation_dq1b_bounded_resume_v1.py`
  delegates the same source producer with **one worker and 1D only**.
  Per-symbol batch receipts remain under isolated
  `control/dq1b_batches`; no global producer manifest replacement.
- `timeout --signal=INT --kill-after=10s 60s`, CPU nice=19,
  `ionice -c3`; no auto-retry. A timeout **may leave partial
  research archive writes** (producer is resumable, but actual
  state must be audited before any subsequent operator run).
- Global `control/universe.json` and `control/latest_summary.json`
  hashes compared before/after. A wrapper exit 0 must still have
  passed *one-symbol D1 post-run cutoff/contiguity*. Other three
  symbols and 390-symbol T10 7D cohort remain **unverified**.

## Safety and completion semantics

This is an optional alternative **not a recommendation to execute
during the observed high-load window**: the H14 evidence passed load
gate for only one 30-second sample. Even the shorter run may never
find all gates true. No change to maximum load threshold, market
collector, service timing, scheduler cadence, or exchange orders.
Root owner determines separately whether bounded research writes
are acceptable. The timer slice is a preflight mitigation, not
continuous monitoring or a guarantee of zero collision.

### Operator read-only preview (after the PR merges)

From owner VPS SSH; replace `<MERGE_SHA>` with this PR's verified merge:

```bash
set -o pipefail
git -C /home/bottrade-spot-sync fetch --quiet origin main &&
git -C /home/bottrade-spot-sync show <MERGE_SHA>:scripts/spot_v4_capital_rotation_dq1b_one_symbol_microbatch_20261008.sh |
  sudo -H bash -s -- --preview BTCUSDT
```

Repeat only the preview with ETHUSDT/ONEUSDT/LSKUSDT if needed.
Preview does **not** execute producer. Do not run `--execute`
until separately authorized. A later UTC date fails closed.

## Verification receipt

- Isolated SentinelX temporary Git clones with 6/6 new
  microbatch shell/timer guard tests, 16/16 DQ1B wrapper tests,
  8/8 previous operator runbook tests = **30/30 PASS**.
- One early test run found a syntax error in test-only context
  manager nesting; corrected and 30/30 passed.
- `bash -n` PASS; pinned #996 commit is reachable using
  `git clone --depth 160 main` at current origin.
- Existing `ionice` and `timeout` present.
- Full-repo regression NOT RUN; actual owner/root execution NOT RUN.
- `PRODUCTION_ARCHIVE_WRITE=NO`,
  `PRODUCER_EXECUTION=NO`, `RUNTIME_DEPLOY=NO`,
  `TIMER_MUTATION=NO`, `LIVE/READY/PAPER/Telegram/BE=UNCHANGED`.

## Official sources checked

- Binance public daily archives become available the next day,
  and Spot archive timestamps since 2025 use microseconds:
  https://github.com/binance/binance-public-data/blob/master/README.md
- Binance Spot Klines API /api/v3/klines and timestamp units:
  https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md
- Kernel PSI: https://docs.kernel.org/accounting/psi.html

## Next reviewed session

Do not add automatic recovery. Assess whether this microbatch
procedure's timer/calendar assumptions and potential partial
research writes are acceptable; if so, obtain owner permission
for one symbol at a time after fresh resource/timer PASS,
verify exact pinned Git source and global control hashes, D1
cutoff and 8 candles. Then audit 7D coverage for exact T10 390
cohort and only later evaluate E4/E5B runtime cutover.
Rollback source: git revert this single PR. No runtime rollback
unless a separately authorized archive run actually occurred.


## Storage-first evidence shadow (2026-10-08)

Storage and I/O forensic checks found filesystem available space around 200GiB, only ~6% inodes used, and IO PSI some avg60 ~0.61%. A separate **read-only nonauthoritative** capacity profile probe compares this evidence to the fixed legacy load1<=1.5 gate without changing this microbatch source or allowing execution. See `docs/plans/SPOT_V4_CAPITAL_ROTATION_V2_DQ1B_STORAGE_FIRST_CAPACITY_SHADOW_20261008.md`. The canonical resource gate remains unchanged and any shadow PASS must never be used as operator authorization.


## Explicit one-day load1 exception follow-up (2026-10-08)

An independent, root-owner double-acknowledged one-day pathway is available in `scripts/spot_v4_capital_rotation_dq1b_temporary_oneoff_20261008.sh`. It does **not** modify this original microbatch operator script, the default DQ1B MAX_LOAD1=1.5, or service cadence. The temporary exception applies **only** to the `LOAD1_ABOVE_1_5` reason, expires after 2026-10-08 UTC, has one-symbol scope, rechecks memory/disk, CPU/load-per-core and CPU/IO PSI, requires an idle healthy protected Unified BS timer slice, and uses the unchanged 60-second low-priority cap plus archive-only mode. See `docs/plans/SPOT_V4_DQ1B_TEMPORARY_LOAD_EXCEPTION_ONEOFF_20261008.md` for the two explicit operator ACKs and separate root commands. The PR itself does not execute producer; source readiness is not data recovery.
