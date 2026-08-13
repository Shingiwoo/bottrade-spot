# SPOT V4.0.0-rc1 Versioned Paper Cutover

## Purpose

V4 RC1 follows the version-evolution model used by the Futures paper runtime:
when a defect in the previous version has been isolated, repaired, replayed and
regression-tested, the repaired version becomes the next paper data owner. The
old version remains history/rollback evidence instead of remaining the active
decision owner indefinitely.

This cutover is **paper only**. It does not enable live Binance orders.

## Evidence behind the cutover

The v3.3.35 7-day false-negative cohort contained 66 symbols that subsequently
moved at least 20%. Of 65 symbols that never produced READY, 42 had already
reached ARMED before the first +4% threshold. The fixed-denominator V4 rearm
replay recovered 21 of those 42 while preserving room/risk/SMC/anti-chase
contracts and produced zero semantic/frame mismatch.

Historical precision was 11 TP1-first versus 10 stop-first (52.381%), therefore
that historical result does **not** authorize live-money execution. It does,
however, justify making the validated generation/rearm correction the next
paper cohort that generates forward data, rather than continuing to collect new
decision evidence from the known-deficient v3.3.35 READY owner.

## Ownership contract

After a successful RC1 cutover:

```text
Version                    4.0.0-rc1-paper
Discovery state owner      V4
High-mover journal owner   V4
Rearm universe owner       V4
WATCH / ARMED owner        V4
READY owner                V4 paper cohort
Telegram signal owner      V4 paper rearm cycle
Outcome / settlement owner V4 forward ledger
Live Binance order owner   NONE
```

v3.3.35 remains available only as historical baseline and rollback evidence.
Its forward producer cron, old P4 collector, HM Telegram service and old Spot
paper-signal service must not remain active after the V4 cutover verifies.

## What is inherited versus replaced

The validated scanner/discovery implementation is reused because the 7-day
evidence did not identify initial discovery as the dominant defect. It runs with
**fresh V4-owned mutable state** and does not bootstrap the v3.3.35 lifecycle,
gainer-persistence state or forward journal.

The inherited scanner may still emit its legacy `hasil_ready_signal_v3_3.json`
inside a V4 discovery run. RC1 records that output as diagnostic only. It is not
consumed by the V4 READY owner.

The V4 rearm universe also no longer requires the inherited scanner to have
promoted a symbol to WATCH or ARMED. Every recent symbol in the fresh V4
discovery journal is eligible for the V4 rearm evaluator, subject only to the
bounded symbol/API budget. Legacy WATCH/ARMED timestamps may help order that
budget, but they do not decide admission. This prevents the known ARMED/READY
promotion defect from remaining a hidden prerequisite for V4 evaluation.

The active V4 paper READY path uses the validated generation-scoped rearm
architecture:

- stable lineage / generation / plan identity;
- an old-generation blocker does not permanently poison a fresh generation;
- fresh base / higher-low and EMA13 acceptance;
- fresh room recomputation with room >= 4%;
- current-generation risk/stop, SMC, anti-chase and data freshness;
- current CVD confirmation/recovery semantics;
- pre-outcome immutable freeze;
- adaptive V4 target ladder and forward settlement.

Exploratory features not proven by the fixed historical cohort, such as a new
hard volume threshold or a 15M-support-only gate, remain annotations or
counterfactuals. They are not silently promoted into RC1 hard gates.

## No hidden v3.3.35 runtime dependency

`prepare` may copy the old `.env` once to preserve API/Telegram credentials and
configuration values. That is migration input, not an allowed runtime dependency.
The RC1 discovery cycle scans the resulting environment before running the
scanner and fails closed if any environment value still points to:

```text
/home/coin_screener_v3_3_35_package
```

Only the names of offending environment keys are printed; values/secrets are not
printed. Therefore preflight cannot PASS while the new paper runtime still has a
hidden path dependency on the old runtime.

## Frozen runtime and storage

Preparation freezes the exact Git commit into a runtime-owned app snapshot. Once
cut over, RC1 never executes strategy code from the mutable Git workspace.
Therefore Git may later advance to RC2/4.0.1 without silently changing the active
RC1 cohort.

```text
/home/bottrade-spot-sync
    mutable Git source / build workspace

/home/coin_screener_v4_0_0_rc1
    active V4 RC1 paper runtime
    app/                    frozen git-archive source snapshot
    .venv/
    .env
    VERSION
    SOURCE_GIT_SHA
    SOURCE_TREE_SHA
    APP_MANIFEST.sha256
    PREPARED.json
    ACTIVE_OWNER.json
    CUTOVER_AT
    state/
    discovery/
    paper/
    logs/

/mnt/spot/ext/tmp
    temporary preflight only

/mnt/spot/backup/config
    retained crontab/config rollback evidence
```

No new `/tmp` or `/root` storage is introduced by the V4 cutover manager.

## Prepare and preflight

Preparation itself does not change active owners:

```bash
cd /home/bottrade-spot-sync
bash scripts/manage_spot_v4_rc1_paper_cutover.sh prepare
```

`prepare` creates `/home/coin_screener_v4_0_0_rc1/app` using `git archive HEAD`,
records the exact commit/tree SHA and creates `APP_MANIFEST.sha256`.

After preparation, use the **frozen manager inside the runtime**, not the mutable
Git copy, for the remaining migration steps:

```bash
bash /home/coin_screener_v4_0_0_rc1/app/scripts/manage_spot_v4_rc1_paper_cutover.sh preflight
```

Preflight uses only `/mnt/spot/ext/tmp`, disables Telegram delivery for the test
cycle, runs a fresh native V4 discovery cycle and then a V4 rearm cycle. It does
not modify active production ownership. Preflight also exercises the fail-closed
legacy-runtime environment dependency check.

## Single-owner cutover

The cutover performs another preflight, backs up crontab/service state, removes
the old producer/collector schedules, disables the old Telegram/paper services,
and then waits for any in-flight v3.3.35 producer/collector job to finish.

The immutable V4 `CUTOVER_AT` is created **only after the old jobs have drained**.
This prevents old-version decisions from overlapping the new cohort clock.

```bash
bash /home/coin_screener_v4_0_0_rc1/app/scripts/manage_spot_v4_rc1_paper_cutover.sh cutover
```

The active schedules then point only to the frozen runtime app:

```cron
# BEGIN SPOT_V4_RC1_NATIVE_DISCOVERY
*/15 * * * * /usr/bin/bash /home/coin_screener_v4_0_0_rc1/app/scripts/run_spot_v4_discovery_rc1.sh
# END SPOT_V4_RC1_NATIVE_DISCOVERY
# BEGIN SPOT_V4_RC1_PAPER_REARM
*/5 * * * * /usr/bin/bash /home/coin_screener_v4_0_0_rc1/app/scripts/run_spot_v4_paper_rearm_rc1.sh
# END SPOT_V4_RC1_PAPER_REARM
```

An immediate discovery and rearm cycle are mandatory after the clock starts. If
either fails, the prior crontab/services are restored and
`CUTOVER_ABORTED.json` is written. The failed V4 cohort/evidence is preserved;
it must not be deleted or silently reset in order to retry.

If an old job does not drain within the bounded wait, cutover is blocked **before
`CUTOVER_AT` is created**, and the old ownership is restored. That condition may
be corrected and retried because a V4 cohort never started.

## Runtime verification

After a successful cutover:

```bash
bash /home/coin_screener_v4_0_0_rc1/app/scripts/verify_spot_v4_rc1_paper_runtime.sh
```

Verification requires:

```text
APP_SNAPSHOT_INTEGRITY=PASS
FROZEN_SOURCE_METADATA_CONSISTENCY=PASS
V4_DISCOVERY_CRON_FROZEN_APP=PASS
V4_REARM_CRON_FROZEN_APP=PASS
NO_V3335_FORWARD_PRODUCER_CRON=PASS
NO_OLD_P4_COLLECTOR_CRON=PASS
NO_OLD_V4_SHADOW_CRON=PASS
V3335_HM_SERVICE_INACTIVE=PASS
V3335_PAPER_SERVICE_INACTIVE=PASS
NO_V3335_INFLIGHT_PRODUCER_OR_COLLECTOR=PASS
V4_RUNTIME_OWNERSHIP_CONTRACT=PASS
V4_TELEGRAM_ROUTE_CONFIGURED=PASS
VERIFY_SINGLE_V4_SIGNAL_OWNER=PASS
VERIFY_FROZEN_V4_APP=PASS
LIVE_ORDER_CHANGE=NO
```

## Rollback

Rollback restores the exact saved crontab/service state and preserves all V4
evidence:

```bash
bash /home/coin_screener_v4_0_0_rc1/app/scripts/manage_spot_v4_rc1_paper_cutover.sh rollback
```

Rollback does not make the failed V4 cohort disappear. Any later successor must
use a new reviewed version/cohort rather than rewriting history.

## Forward evaluation and version evolution

The active RC1 cohort can be summarized with:

```bash
/home/coin_screener_v4_0_0_rc1/.venv/bin/python \
  /home/coin_screener_v4_0_0_rc1/app/scripts/spot_v4_rc1_cohort_report.py \
  --git-root /home/coin_screener_v4_0_0_rc1/app \
  --runtime-root /home/coin_screener_v4_0_0_rc1 \
  --json-out /mnt/spot/ext/replay/spot_v4_rc1_cohort_report.json
```

RC1 is not an observation sidecar that can run forever. It is the active paper
data owner. If its forward cohort reveals another specific defect, that defect
is isolated from RC1 evidence, fixed and regression/replay validated, and then a
new version/cohort is created (for example RC2 or 4.0.1). The prior cohort is
preserved as history and no longer owns new decisions after a successful
successor cutover.

Promotion beyond paper remains separate. Live execution stays blocked until
genuinely forward evidence satisfies the defined promotion requirements,
including sufficient finalized trades, win rate, profit factor, positive net
comparison and zero safety/semantic integrity failures.
