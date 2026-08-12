# SPOT continuous forward READY producer v3.3.35 V1

Status: staged operational migration after the completed 168h v3.3.35 acceptance.

## Why this exists

The 168h acceptance root is now frozen evidence and its service is disabled.
P4, High-Mover Telegram, continuation, and the Spot paper-signal sidecar still
need fresh canonical scanner run artifacts.  They must not reactivate or append
to the completed acceptance root.

The producer therefore writes new scanner cycles to:

```text
/home/coin_screener_v3_3_35_package/forward_runtime_v3335
```

It runs the existing validated runtime scanner unchanged.  It does not resolve
acceptance outcomes, send Telegram lifecycle notifications itself, execute
orders, change READY ownership, or change production gates.

## Components

```text
scripts/spot_forward_ready_producer_v3335_v1.py
scripts/run_spot_forward_ready_producer_v3335_v1.sh
scripts/install_spot_forward_ready_producer_cron_v3335_v1.sh
scripts/activate_spot_forward_ready_consumers_v3335_v1.sh
```

The existing P4 launcher additionally supports a managed source pointer:

```text
/home/coin_screener_v3_3_35_package/research/spot_v4_forward_shadow_p4_v2/SHADOW_ROOT
```

If the pointer does not exist, P4 retains the prior acceptance-root default.
This makes code deployment non-disruptive before explicit cutover.

## Producer cycle

A successful cycle creates a `run_<UTC>` directory and log, appends a compact
completed-run record to `runs.jsonl`, updates the forward high-mover tracker,
and writes:

```text
producer_status.json
PRODUCER_READY.json
```

`PRODUCER_READY.json` is written only after a scanner child exits successfully.
The launcher uses `flock` and skips overlapping invocations.

Default cron cadence is every 15 minutes.  P4 continues polling every 2 minutes,
so a newly completed READY file remains inside the existing 5-minute file
freshness guard long enough for normal collection.

## Staged activation

Do not prune the completed acceptance root before this sequence passes.

### 1. Validate code

```bash
TARGET=/home/coin_screener_v3_3_35_package
GIT=/home/bottrade-spot-sync
PY=$TARGET/.venv/bin/python

$PY -W error::DeprecationWarning -m pytest -q \
  tests/test_spot_forward_ready_producer_v3335_v1.py
$PY -W error::DeprecationWarning -m pytest -q
```

### 2. Run one producer cycle manually

```bash
/usr/bin/bash "$GIT/scripts/run_spot_forward_ready_producer_v3335_v1.sh"
cat "$TARGET/forward_runtime_v3335/producer_status.json"
cat "$TARGET/forward_runtime_v3335/PRODUCER_READY.json"
```

Require `cycle_status=PASS` and child exit code 0 before continuing.

### 3. Install producer cron

```bash
/usr/bin/bash "$GIT/scripts/install_spot_forward_ready_producer_cron_v3335_v1.sh" install
/usr/bin/bash "$GIT/scripts/install_spot_forward_ready_producer_cron_v3335_v1.sh" check
```

### 4. Cut consumers to the new root

```bash
/usr/bin/bash "$GIT/scripts/activate_spot_forward_ready_consumers_v3335_v1.sh" install
/usr/bin/bash "$GIT/scripts/activate_spot_forward_ready_consumers_v3335_v1.sh" check
```

This writes only the P4 source pointer and two systemd drop-ins, then restarts the
High-Mover Telegram and Spot paper-signal sidecars.  It does not touch P4
cutover/frozen/settlement data.

### 5. Verify P4 and producer

Wait for at least one P4 cron cycle, then run the existing P4 health verifier.
The P4 collector log should show:

```text
P4_COLLECTOR_SHADOW_ROOT=/home/coin_screener_v3_3_35_package/forward_runtime_v3335
```

Producer cron should continue creating successful runs without touching:

```text
/home/coin_screener_v3_3_35_package/shadow_acceptance_v3335
```

## Acceptance root protection

The completed acceptance root remains immutable during cutover.  Its storage
audit showed about 62.49 GiB of per-run transient data, but deletion is a
separate post-cutover operation.  Preserve at minimum core acceptance evidence,
all raw run directories containing non-empty canonical READY files, and window
boundary evidence before pruning other runs.

Because `/mnt/spot` and `/home` are currently on the same `/dev/sda1`
filesystem, do not make a full 62 GiB duplicate under `/mnt/spot/backup`.
Use a compact manifest/checksum backup only.

## Rollback boundary

Before acceptance pruning, consumer cutover can be removed with:

```bash
/usr/bin/bash "$GIT/scripts/activate_spot_forward_ready_consumers_v3335_v1.sh" remove
```

Do not use that rollback after the old acceptance run directories have been
pruned.  After pruning, the continuous producer becomes the only live source.

## Invariants

```text
completed 168h acceptance service = disabled/inactive
acceptance root                   = frozen during producer cutover
canonical READY logic             = unchanged
risk/room/SMC/anti-chase          = unchanged
P4 CUTOVER_AT                     = unchanged
P4 frozen/settlement state        = unchanged
executor                          = unchanged
execution effect                  = NONE
production gate change            = NO
```
