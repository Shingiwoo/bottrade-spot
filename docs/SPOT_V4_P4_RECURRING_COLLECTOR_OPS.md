# SPOT V4 P4 recurring collector operations

Status: research-only. Execution effect: `NONE`.

## Validated baseline

The recurring collector manual activation was validated on VPS at Git HEAD:

```text
ad1787989310ae105296ca00554a3edb174fd648
```

Observed results:

```text
collector targeted tests = 6 passed
all P4 tests             = 34 passed
full repository          = 586 passed

CYCLE_STATUS=PASS
CUTOVER_AT=2026-08-10T14:00:17+00:00
FREEZE_REJECTED_COUNT=0
SETTLEMENT_ERROR_COUNT=0
FINALIZED_SCORED_SNAPSHOT_COUNT=0
FORWARD_DECISION=FORWARD_EVIDENCE_COLLECTION_CONTINUE
PRODUCTION_GATE_CHANGE=NO
```

The pre-existing READY file was correctly rejected as stale and did not enter
the forward denominator.

## Managed cron installation

Use the repository-managed installer rather than editing crontab manually:

```bash
GIT=/home/bottrade-spot-sync
bash "$GIT/scripts/install_spot_v4_forward_shadow_collector_cron_p4_v1.sh" install
```

The installer preserves unrelated crontab entries and owns only this block:

```text
# BEGIN SPOT_V4_P4_FORWARD_SHADOW_COLLECTOR
*/2 * * * * /usr/bin/bash /home/bottrade-spot-sync/scripts/run_spot_v4_forward_shadow_collector_p4_v1.sh
# END SPOT_V4_P4_FORWARD_SHADOW_COLLECTOR
```

Re-running `install` is idempotent. Verify with:

```bash
bash "$GIT/scripts/install_spot_v4_forward_shadow_collector_cron_p4_v1.sh" check
crontab -l
```

Expected:

```text
BEGIN_MARKER_COUNT=1
END_MARKER_COUNT=1
CRON_LINE_COUNT=1
CRON_STATUS=PASS
```

To stop collection without touching other cron jobs:

```bash
bash "$GIT/scripts/install_spot_v4_forward_shadow_collector_cron_p4_v1.sh" remove
```

## Health verification

After waiting at least one 2-minute cron interval, run:

```bash
TARGET=/home/coin_screener_v3_3_35_package
GIT=/home/bottrade-spot-sync
PY="$TARGET/.venv/bin/python"

"$PY" "$GIT/scripts/check_spot_v4_forward_shadow_collector_health_p4_v1.py" \
  --state-dir "$TARGET/research/spot_v4_forward_shadow_p4_v2" \
  --max-cycle-age-minutes 6
```

Expected healthy invariants:

```text
HEALTH=PASS
FREEZE_REJECTED_COUNT=0
SETTLEMENT_ERROR_COUNT=0
VIOLATIONS=[]
PRODUCTION_GATE_CHANGE=NO
```

A stale collector cycle, cutover mismatch, non-immutable cutover lock, freeze
rejection, settlement error, non-read-only status, execution effect, or
production-gate drift makes the verifier exit non-zero.

## Cadence

```text
cron collector cadence     = 2 minutes
READY file freshness       = 5 minutes
READY timestamp freshness  = 10 minutes
market settlement interval = 15 minutes
new frozen snapshot        = immediate settlement attempt
```

This separation keeps forward-freeze latency inside the no-backfill purity
window while avoiding 5M market-data replay on every 2-minute cycle.

## Safety

This cron executes only the P4 research collector. The collector writes only to
`research/spot_v4_forward_shadow_p4_v2`, consumes canonical READY evidence from
the existing shadow-acceptance output, and does not alter scanner READY,
executor, Telegram, risk/room/SMC/chase gates, canonical TP1, or production
configuration. Passing a future P4 policy metric still cannot promote a policy
to production automatically.
