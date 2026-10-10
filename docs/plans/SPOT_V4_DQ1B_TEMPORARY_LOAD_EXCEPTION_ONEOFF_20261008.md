# DQ1B temporary owner-approved load1 exception — one symbol, one UTC day

Date: 2026-10-08 WIB; single bounded source PR. This is an **operational
exception to the absolute DQ1B load1 threshold only**, not an instruction
to stop Unified BS, disable other safeguards, or change trading logic.

## Why this was requested

The owner explicitly authorized considering a temporary bypass because
DQ1B research recovery has been stuck on `LOAD1_ABOVE_1_5` for multiple
sessions while the VPS and protected trading runtime remain functional.

As of ~2026-10-08T08:35Z:
- control-plane 6 allowed vCPU, load1 ~1.97, available RAM ~7.4GiB,
  data disk free ~199GiB, CPU PSI some avg60 ~23.3%, IO PSI ~0.42%.
- Unified BS timer ACTIVE and service was `activating` at that
  particular instant. Hence the exception would **not** run in that slot.
- Actual H14 15-minute measurement: 30/31 samples had load1 >1.5,
  even though service completed cycles successfully. H16 source-only
  storage-first shadow PR #1019 saw plenty disk/inode/memory headroom
  and provided no execution authority.
- 4-symbol D1 cohort BTC/ETH/ONE/LSK previously had eight
  contiguous D1 bars and needed two UTC closed D1 days through Oct 7,
  based on Oct 8 preflight. Re-check before any actual write.

## Scope and expiry

This PR extends `scripts/spot_v4_capital_rotation_dq1b_bounded_resume_v1.py`
with optional `--temporary-load-exception` and a mandatory independent
`--ack-temporary-load-exception` **in addition to**
`--ack-research-writes` and exact `--approved-source-sha`.

- **Default behavior is unchanged**: load1 must be <=1.5, preview
  remains network/write-free, and a normal execute still refuses if
  load exceeds 1.5. The policy constant `MAX_LOAD1=1.5` is NOT
  raised globally.
- Temporary exception expires automatically after **UTC 2026-10-08**.
  Only **one explicit symbol** per run from BTCUSDT, ETHUSDT,
  ONEUSDT or LSKUSDT. No broad T10/466/604 producer sweep.
- No fiat/trading permission: DQ1B still modifies only research D1
  archive; does not mutate READY/PAPER/Telegram/BE/LIVE/positions.
- The only original resource failure eligible to be excepted is
  `LOAD1_ABOVE_1_5`. Any memory <3GiB, disk <120GiB, unknown
  resource, bad D1 cutoff, >4 missing days or invalid 8-bar
  continuity continues to hard-block.
- Explicit **temporary capacity vetoes**: load1 / allowed CPU >0.75,
  CPU busy >65% over 1s, CPU PSI some avg60 >25%, IO PSI some
  avg60 >5%, unknown/missing/unsafe filesystem, no free inodes, or
  invalid/unknown sensor reading. These numbers are **one-day
  operational limits derived from H16 research hypotheses**, not a
  universal assertion that a VPS cannot go down.
- Protected Unified BS timer must remain ACTIVE with the observed
  OnCalendar 5-minute rule and RandomizedDelaySec 10, Unified BS
  service IDLE/healthy with Result=success and ExecMainStatus=0.
  Run cannot begin <=70s after nominal timer boundary or <=90s
  before next boundary; fail closed if timer/service unknown.
- Both **initial and immediately pre-producer** resource/capacity
  checks run, and the one-symbol operator script also checks timer,
  global control hashes and concurrent producer.
- Producer uses existing canonical Binance public D1 archive path
  with `--no-rest-tail` for this exception, **one worker**, no live
  Binance REST tail, and the preexisting per-symbol isolated receipt.
  Historical Spot ZIP archive timestamps from 2025 use microseconds;
  old canonical importer normalizes to milliseconds. No new collector.
- Exact Git merge SHA checkout and source parity are mandatory.
  The new owner-only script requires `--execute` plus
  `--ack-research-writes` plus
  `--ack-temporary-load-exception`.
- Root operator script keeps `timeout 60s`, low priority
  `nice -n 19` and `ionice -c3`; no scheduler/task installed,
  no auto retry. **Partial research archive write is possible if
  timed out**. Inspect receipts/partitions before rerun.
- No guarantee of zero load spikes during the 60s run; guards are
  snapshots. Protected service is never stopped/restarted.
  Only root owner can authorize actual run.

## Owner SSH commands (after PR merge, same UTC date only)

Use the **confirmed exact PR merge SHA** for both commands.
No `set -o pipefail`, no `set -e`, and no caller-side
`exit` statements, so unsuccessful child script must not end the
interactive SSH shell by itself.

Preview, no producer/write, example BTC:

```bash
git -C /home/bottrade-spot-sync fetch --quiet origin main
git -C /home/bottrade-spot-sync show <MERGE_SHA>:scripts/spot_v4_capital_rotation_dq1b_temporary_oneoff_20261008.sh | sudo -H bash -s -- --preview BTCUSDT <MERGE_SHA>
echo "Preview exit status: $?"
```

A **separately explicit approved** research write, same SHA:

```bash
git -C /home/bottrade-spot-sync show <MERGE_SHA>:scripts/spot_v4_capital_rotation_dq1b_temporary_oneoff_20261008.sh | sudo -H bash -s -- --execute --ack-research-writes --ack-temporary-load-exception BTCUSDT <MERGE_SHA>
echo "Recovery exit status: $?"
```

The second command is **not** automatically run as part of this
code/docs PR; it downloads public daily market data and may change
research archive partitions/manifests.

## Tests and closing requirements

Run 8 new temporary-capacity regression tests, 6 new operator tests,
16 canonical DQ1B wrapper tests and 6 old microbatch shell tests;
compile Python, check Bash syntax in disposable Git exact-SHA
checkout. The PR does not count as archive recovery or E4/E5B cutover.
Confirm bounded producer exit 0 AND post-run eight-bar D1 continuity
for BTCUSDT; confirm global control hashes intact. Then remaining
three symbols only in separate authorized one-symbol runs.
T10 390-symbol 7D coverage requires a separate data completeness audit.

## Source references

- Canonical `docs/plans/SPOT_V4_CAPITAL_ROTATION_V2_DQ1B_ONE_SYMBOL_MICROBATCH_20261008.md`
  and `docs/plans/SPOT_V4_CAPITAL_ROTATION_V2_DQ1B_STORAGE_FIRST_CAPACITY_SHADOW_20261008.md`.
- Binance public data https://github.com/binance/binance-public-data
  (daily data next day, 2025+ Spot timestamps microseconds).
- Binance Spot REST API https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md
  (klines, millisecond default REST timestamps).
- Linux PSI https://docs.kernel.org/accounting/psi.html.

Rollback code: revert the PR in Git; default load guard never changed.
Runtime rollback: none unless separately operator-executed research
archive writes occurred.


## Bounded owner wait option (2026-10-08)

An optional `--wait-until-safe` mode has been added to `scripts/spot_v4_capital_rotation_dq1b_temporary_oneoff_20261008.sh`. It repeats only DQ1B **read-only** eligibility and temporary capacity preflight (every 15s for at most 600s), ceasing immediately on bad data, disk/RAM/inode/scope or expired date. A dual-ACK explicitly selected execution makes **one** 60-second archive-only producer attempt if the protected timer and capacity checks pass again; no automatic retry after writes. All guard numbers, exact source SHA requirements and live runtime remain unchanged. See `docs/plans/SPOT_V4_DQ1B_BOUNDED_WAIT_UNTIL_SAFE_20261008.md`. Tests 44/44 PASS in disposable Git checkout; real root execution NOT RUN.
