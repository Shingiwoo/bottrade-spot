# SPOT v3.3.35 acceptance prune V1

Status: post-cutover storage compaction for the completed 168h acceptance.

## Preconditions

The prune is allowed only after the continuous forward producer is live and all
consumers have moved away from the completed acceptance root.

The tool itself validates these conditions before either dry-run success or
execution:

- final acceptance audit is PASS with no violations;
- all indexed acceptance runs are present and exit code 0;
- acceptance service is disabled and inactive;
- P4 `SHADOW_ROOT` points to `forward_runtime_v3335`;
- High-Mover Telegram and Spot paper-signal services are active;
- their systemd drop-ins reference `forward_runtime_v3335`;
- latest producer cycle is PASS and fresh;
- at least two producer runs exist and the latest two are successful;
- no known live Spot consumer process still references the old acceptance root.

If any condition fails, deletion is not performed.

## Preservation policy

The completed root has 489 run directories and about 62.5 GiB of per-run data.
V1 preserves:

- first acceptance run;
- last acceptance run;
- every run with a non-empty canonical `hasil_ready_signal_v3_3.json`;
- the immediately preceding and following run around every READY run;
- matching logs for preserved runs;
- all non-run/core acceptance files and directories;
- complete `runs.jsonl` index and final audit unchanged.

All other indexed run directories and their matching run logs are prune
candidates.

The tool first copies the compact non-run/core evidence to:

```text
/mnt/spot/backup/acceptance/v3335_168h_final_20260812/core
```

and generates SHA256 checksums before deletion.  `/mnt/spot` is currently on the
same `/dev/sda1` filesystem, so this is an organizational/evidence copy rather
than off-host disaster recovery.  The copied core is only tens of MiB, not the
full 62 GiB acceptance tree.

## Stage 1: validate tests

```bash
TARGET=/home/coin_screener_v3_3_35_package
GIT=/home/bottrade-spot-sync
PY=$TARGET/.venv/bin/python

cd "$GIT"
$PY -W error::DeprecationWarning -m pytest -q \
  tests/test_prune_shadow_acceptance_v3335_v1.py
$PY -W error::DeprecationWarning -m pytest -q
```

## Stage 2: require at least two producer cycles

```bash
wc -l "$TARGET/forward_runtime_v3335/runs.jsonl"
tail -n 3 "$TARGET/forward_runtime_v3335/runs.jsonl"
cat "$TARGET/forward_runtime_v3335/producer_status.json"
```

Do not proceed until at least two successful producer rows exist.

## Stage 3: dry-run only

```bash
$PY "$GIT/scripts/prune_shadow_acceptance_v3335_v1.py" \
  --json-out /mnt/spot/ext/v3335_acceptance_prune_dry_run.json
```

Require:

```text
STATUS=PASS
MODE=DRY_RUN
RUN_COUNT=489
READY_RUN_COUNT>0
PRESERVE_RUN_COUNT>0
DELETE_RUN_COUNT>0
PRODUCER_SUCCESSFUL_RUN_COUNT>=2
ACCEPTANCE_SERVICE=inactive
ACCEPTANCE_ENABLED=disabled
DELETION_PERFORMED=FALSE
PRODUCTION_GATE_CHANGE=NO
```

Review `PRESERVE_RUNS` and the estimated `CANDIDATE_RECLAIM` before execution.

## Stage 4: execute

Only after the dry-run output is reviewed:

```bash
$PY "$GIT/scripts/prune_shadow_acceptance_v3335_v1.py" --execute
```

Execution creates the compact backup first, verifies critical hashes, prunes
only the precomputed non-preserved run directories/logs, rechecks the preserved
runs and critical hashes, and writes `prune_manifest_v1.json` to both the live
acceptance root and backup directory.

## Stage 5: post-prune verification

```bash
du -sh "$TARGET/shadow_acceptance_v3335"
du -sh /mnt/spot/backup/acceptance/v3335_168h_final_20260812
df -h /

$PY "$GIT/scripts/check_spot_v4_forward_shadow_collector_health_p4_v1.py" \
  --state-dir "$TARGET/research/spot_v4_forward_shadow_p4_v2" \
  --max-cycle-age-minutes 6

/usr/bin/bash "$GIT/scripts/activate_spot_forward_ready_consumers_v3335_v1.sh" check
/usr/bin/bash "$GIT/scripts/install_spot_forward_ready_producer_cron_v3335_v1.sh" check
```

## Invariants

```text
canonical READY logic          = unchanged
strategy/risk/room/SMC/chase   = unchanged
P4 cutover/frozen/settlements  = unchanged
paper execution semantics      = unchanged
completed acceptance verdict   = unchanged
production gate change         = NO
```
