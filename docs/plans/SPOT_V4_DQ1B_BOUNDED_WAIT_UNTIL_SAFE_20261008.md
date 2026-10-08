# BOTTRADE Spot V4 — DQ1B bounded wait-until-safe owner runbook

Date: 2026-10-08 WIB. One source-only PR continuing merged #1022/H17.
**No change** to canonical MAX_LOAD1=1.5, temporary CPU/IO thresholds,
protected Unified BS timer requirements, any archive producer, READY/PAPER/
Telegram/BE/LIVE, or service/scheduler configuration.

## Reason for change

The one-day temporary DQ1B capacity exception from #1022 is functional,
but operator previews repeatedly showed different transient blocks:
CPU PSI some avg60=26.48% >25% at 2026-10-08T08:52:58Z, then a later
read-only non-root SentinelX preflight at ~08:56 UTC showed
CPU PSI=21.54%, CPU busy=42.91%, IO PSI=1.39%, archive BTC eligible,
but `UNIFIED_BS_NOT_IDLE_HEALTHY` while the protected service was
`activating`. Thus repeatedly running full SSH/Git previews was
inefficient and may never coincide with the strict combined idle
window.

Existing source continues to require one explicit symbol (BTCUSDT,
ETHUSDT, ONEUSDT or LSKUSDT), UTC date 2026-10-08, expected D1
cutoff Oct 5, target Oct 7, eight contiguous bars, RAM >=3GiB,
disk free >=120GiB, inode and writable FS, CPU busy <=65%,
CPU PSI some avg60 <=25%, IO PSI some avg60 <=5%, load1/allowed CPU
<=0.75, healthy-idle Unified BS service, unchanged active timer
contract and protected 60s calendar slice. The legacy default path
still uses absolute load1 <=1.5.

## Optional bounded wait in the owner-root operator path

Modified **only**:
`scripts/spot_v4_capital_rotation_dq1b_temporary_oneoff_20261008.sh`

The optional last positional argument `--wait-until-safe` works in
both `--preview` and `--execute` modes. The normal mode is not
changed. The feature:

1. Takes a root-owned isolated clean exact merged source checkout.
2. Invokes the original DQ1B wrapper only as a **read-only preview**,
   using `--temporary-load-exception`.
3. If the data is eligible but temporary load/PSI/timer conditions
   fail, waits 15 seconds and checks again. Emits progress to stderr
   to keep the operator SSH session informed.
4. Maximum wait: **600 seconds**, then emits
   `FINAL_STATUS=WAIT_WINDOW_TIMEOUT`, `ARCHIVE_WRITES=NO`,
   `PRODUCER_RUNS=0` and exits nonzero.
5. Never retries when archive data is invalid, source scope changes,
   unrecognized/non-transient guard reason appears, filesystem/RAM/disk
   checks fail or the UTC date expires. No infinite poll.
6. A successful preview without write prints the read-only JSON
   and returns. If and only if the operator **separately chose**
   `--execute --ack-research-writes
   --ack-temporary-load-exception`, the same execution path
   performs its additional read-only timer/concurrent producer checks,
   records protected global receipt hashes, then invokes the **one**
   existing 60-second `nice 19`/`ionice -c3` producer attempt.
   The underlying DQ1B wrapper rechecks both original and temporary
   capacity guards immediately before producer.
7. No automatic second attempt after a producer timeout/failure:
   partial research partitions remain possible; inspect before
   retrying. No scheduler or server service starts/stops.

A successful read-only wait is **not** proof that protected timer
and CPU resource limits will stay unchanged during 60 seconds.
All subsequent execution checks retain fail-closed behavior.

## Owner VPS SSH usage after this PR merges

**Do not paste `set -o pipefail` or `set -e` into the interactive
SSH shell.** Do **not** stream `git show | sudo bash -s`;
write the exact Git file first and then run the file. Substitute
`<VERIFIED_MERGE_SHA>` with the confirmed final SHA of this PR.

Read-only bounded wait (up to 10 minutes), BTC example:

```bash
git -C /home/bottrade-spot-sync fetch --quiet origin main
git -C /home/bottrade-spot-sync show <VERIFIED_MERGE_SHA>:scripts/spot_v4_capital_rotation_dq1b_temporary_oneoff_20261008.sh > /tmp/dq1b-operator-oneoff-20261008.sh
sudo -H bash /tmp/dq1b-operator-oneoff-20261008.sh --preview BTCUSDT <VERIFIED_MERGE_SHA> --wait-until-safe
echo "Read-only wait exit status: $?"
```

Before `sudo`, verify `git show` succeeded (`$?=0`) and that
the on-disk file corresponds to the exact merge SHA. The operator
script independently checks clean cloned Git source parity,
archive and timer scope. The file is only a source snapshot;
no ZIPs or datasets are modified by read-only wait.

**Separately explicitly approved** one-symbol research write
(NOT automatically run during this PR):

```bash
sudo -H bash /tmp/dq1b-operator-oneoff-20261008.sh --execute --ack-research-writes --ack-temporary-load-exception BTCUSDT <VERIFIED_MERGE_SHA> --wait-until-safe
echo "Recovery exit status: $?"
```

The second command will write research archive D1 partitions and
per-symbol manifests if and only if guards pass, with a maximum of one
bounded producer attempt. The 10-minute wait occurs before the
60-second producer cap. It does not guarantee execution and has
no authority to modify trade decisions or exchange orders.

## Regression and implementation receipt

- Final source branch validated on isolated SentinelX Git checkout.
- 8/8 new bounded-wait tests: Bash parse; non-root refusal; explicit
  dual ACK; retry from transient capacity block to read-only success;
  no retry on bad archive eligibility, storage blocker or expired scope.
- 6/6 existing temporary operator tests PASS.
- 8/8 temporary capacity exception tests PASS.
- 16/16 bounded DQ1B wrapper tests PASS.
- 6/6 previous one-symbol microbatch tests PASS.
- **44/44 tests PASS**, shell syntax PASS.
- Real host read-only preflight showed D1 eligible and temporary
  CPU/IO capacity measurements passing while protected Unified BS
  was activating. Neither this PR nor tests executed a producer,
  changed archive content, modified timers or cut over E4/E5B.
- Full repo regression not run. No claims of D1 or T10 7D recovery.

Relevant sources checked:
- Binance public daily archives and 2025+ Spot microsecond timestamp:
  https://github.com/binance/binance-public-data/blob/master/README.md
- Binance REST Spot Klines units and endpoint:
  https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md
- Linux PSI semantics:
  https://docs.kernel.org/accounting/psi.html

## Next

After source merge, the owner may run the bounded read-only wait.
If no simultaneous safe window appears within 600 seconds, the
verdict is `WAIT_WINDOW_TIMEOUT`; **do not** relax another threshold
or stop Unified BS reflexively. A separately authorized one-symbol
recovery, if carried out, must report exact source SHA, producer exit
code, postrun 8-bar/cutoff verification, isolated batch receipts and
unchanged global control hashes. Then separately audit remaining
three symbols and the 390-symbol T10 7D cohort.

Rollback: revert this one source/test/docs PR. No runtime or archive
rollback because no production writes are performed by the PR.


## Follow-up — background root HTTPS authentication failure and A2 OOM (2026-10-08)

The first owner transient DQ1B unit failed before producer exit=128 because root lacked GitHub HTTPS credentials; it must not be labeled recovered. The operator now clones the local owner-fetched repository `/home/bottrade-spot-sync`, requires the requested exact SHA to be an ancestor of `refs/remotes/origin/main`, and checks detached clean HEAD. CPU/IO/timer guards and maximum wait remain unchanged. A2 incremental outcome refresh simultaneously reached its own 256MiB cgroup hard limit, so a separate root-only A2 memory headroom drop-in runbook was added (not applied by Git). Details in `docs/plans/SPOT_V4_DQ1B_BG_GIT_AUTH_AND_A2_OOM_20261008.md`.
