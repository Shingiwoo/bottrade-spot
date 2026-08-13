# SPOT V4.0.0-rc1 Versioned Paper Cutover

## Purpose

V4 RC1 follows the version-evolution model used by the Futures paper runtime:
when a defect in the previous version has been isolated, repaired, replayed and
regression-tested, the repaired version becomes the next paper data owner.  The
old version is retained as history/rollback evidence instead of remaining the
active decision owner indefinitely.

This cutover is **paper only**.  It does not enable live Binance orders.

## Evidence behind the cutover

The v3.3.35 7-day false-negative cohort contained 66 symbols that subsequently
moved at least 20%.  Of 65 symbols that never produced READY, 42 had already
reached ARMED before the first +4% threshold.  The fixed-denominator V4
rearm replay recovered 21 of those 42 while preserving room/risk/SMC/anti-chase
contracts and produced no semantic/frame mismatch.

Historical precision was 11 TP1-first versus 10 stop-first (52.381%), therefore
that historical result does **not** authorize live-money execution.  It does,
however, justify making the already-validated generation/rearm correction the
paper cohort that generates the next forward data, rather than continuing to
collect new evidence from the known-deficient v3.3.35 READY owner.

## Ownership contract

After a successful RC1 cutover:

```text
Version                    4.0.0-rc1-paper
Discovery state owner      V4
High-mover journal owner   V4
WATCH / ARMED owner        V4
READY owner                V4 paper cohort
Telegram signal owner      V4 paper rearm cycle
Outcome / settlement owner V4 forward ledger
Live Binance order owner   NONE
```

v3.3.35 remains available only as historical baseline and rollback evidence.
Its forward producer cron, P4 collector cron, HM Telegram service and old spot
paper-signal service must not remain active after the V4 cutover verifies.

## What is inherited versus replaced

The validated scanner/discovery implementation is reused from the Git checkout
because the 7-day evidence did not identify initial discovery as the dominant
failure.  It runs with **fresh V4-owned mutable state**; it does not bootstrap the
v3.3.35 lifecycle, gainer-persistence or forward journal.

The inherited scanner may still emit its legacy `hasil_ready_signal_v3_3.json`
inside a V4 discovery run.  RC1 explicitly records that file as diagnostic only.
It is not consumed by the V4 READY owner.

The V4 READY path uses the validated generation-scoped rearm architecture:

- stable lineage / generation / plan identity;
- old-generation blocker does not permanently poison a fresh generation;
- fresh base / higher-low and EMA13 acceptance;
- fresh room recomputation with room >= 4%;
- current-generation risk/stop, SMC, anti-chase and data freshness;
- current CVD confirmation/recovery semantics;
- pre-outcome immutable freeze;
- adaptive V4 target ladder and forward settlement.

## Runtime/storage layout

```text
/home/bottrade-spot-sync
    Git source of truth

/home/coin_screener_v4_0_0_rc1
    active V4 RC1 paper runtime
    .venv
    .env
    VERSION
    SOURCE_GIT_SHA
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

## Lifecycle

Preparation does not change active owners:

```bash
bash scripts/manage_spot_v4_rc1_paper_cutover.sh prepare
bash scripts/manage_spot_v4_rc1_paper_cutover.sh preflight
```

The cutover action performs a fresh preflight, backs up the crontab and service
state, disables the known v3.3.35 signal owners, creates the immutable V4
`CUTOVER_AT`, installs the V4 discovery/rearm schedules and immediately requires
one successful V4 discovery plus rearm cycle.

```bash
bash scripts/manage_spot_v4_rc1_paper_cutover.sh cutover
bash scripts/verify_spot_v4_rc1_paper_runtime.sh
```

The active schedules are:

```cron
# BEGIN SPOT_V4_RC1_NATIVE_DISCOVERY
*/15 * * * * /usr/bin/bash /home/bottrade-spot-sync/scripts/run_spot_v4_discovery_rc1.sh
# END SPOT_V4_RC1_NATIVE_DISCOVERY
# BEGIN SPOT_V4_RC1_PAPER_REARM
*/5 * * * * /usr/bin/bash /home/bottrade-spot-sync/scripts/run_spot_v4_paper_rearm_rc1.sh
# END SPOT_V4_RC1_PAPER_REARM
```

A failed immediate post-cutover cycle restores the prior crontab/services and
writes `CUTOVER_ABORTED.json`; V4 evidence is preserved.  Do not reset or delete
that evidence to retry silently.  A failed cutover must be reviewed before a new
runtime/cohort is started.

Rollback is explicit:

```bash
bash scripts/manage_spot_v4_rc1_paper_cutover.sh rollback
```

## Version-evolution rule

RC1 is not an observation sidecar that can run forever.  It is the new paper data
owner.  If its forward cohort reveals another specific defect, that defect is
forensically isolated, fixed and regression/replay validated, then a new version
and new cutover cohort are created (for example RC2 or 4.0.1).  The prior cohort
is preserved as history and is not allowed to keep owning new decisions after a
successful successor cutover.

Exploratory features that were not proven by the fixed historical cohort (for
example a new hard volume threshold or a 15M-support-only requirement) remain
annotations/counterfactuals and are not silently promoted into RC1 hard gates.

## Promotion beyond paper

RC1 paper ownership does not imply live-money approval.  Live execution remains
blocked until genuinely forward evidence satisfies the separately defined
promotion requirements, including sufficient finalized trades, win rate,
profit factor, net comparison and zero safety/semantic integrity failures.
