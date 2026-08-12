# Spot v3.3.35 final 168h acceptance audit V1

Status: read-only finalization procedure. Production gate change: `NO`.

The v3.3.35 acceptance window is defined by `shadow_metadata_v3335.json`, not by
the lifetime of the latest systemd invocation. A service restart may create a
new PID while the script resumes the original `shadow_started_at` and
`shadow_deadline`.

## Final verifier

Run only after the metadata deadline has passed:

```bash
TARGET=/home/coin_screener_v3_3_35_package
GIT=/home/bottrade-spot-sync
PY="$TARGET/.venv/bin/python"
ROOT="$TARGET/shadow_acceptance_v3335"

"$PY" \
  "$GIT/scripts/check_shadow_acceptance_v3335_final_v1.py" \
  --root "$ROOT" \
  --json-out "$ROOT/final_acceptance_audit_v1.json"
```

The verifier is read-only with respect to acceptance state except for the
optional report file explicitly requested by `--json-out`.

Operational `PASS` requires:

- exactly the expected 168h metadata window;
- deadline already passed;
- parseable `runs.jsonl` with no malformed rows;
- every recorded run exit code equal to zero;
- no run started before the acceptance window;
- no run started after the deadline;
- final run started within 30 minutes before the deadline;
- final run completed no more than 30 minutes after the deadline;
- maximum start-to-start coverage gap no greater than 60 minutes;
- summary run count equals `runs.jsonl` count;
- no imported historical READY state;
- summary current-window READY count matches the embedded current-window state.

A run that starts before the deadline may finish shortly after the deadline;
that is valid because the scanner checks the deadline after completing the
iteration.

## Quality evidence

The verifier intentionally does not promote strategy changes. It reports READY
outcomes descriptively:

```text
TARGET_FIRST
STOP_FIRST
FILLED_NO_EVENT
```

and derives terminal-only TP1 rate plus all-READY TP1 rate. The current seven-day
sample is too small to justify a production quality claim by itself, so the
verifier always labels quality evidence as
`DESCRIPTIVE_ONLY_INSUFFICIENT_SAMPLE` and keeps
`PRODUCTION_GATE_CHANGE=NO`.

## Freeze the completed acceptance service

After the final verifier returns `OPERATIONAL_ACCEPTANCE_STATUS=PASS`, prevent a
future reboot from starting the completed acceptance again:

```bash
systemctl disable coin-screener-shadow3335.service
systemctl is-enabled coin-screener-shadow3335.service || true
systemctl is-active coin-screener-shadow3335.service || true
```

Expected state:

```text
disabled
inactive
```

Do not restart the completed acceptance service. Its main loop performs an
iteration before evaluating the deadline at the end, so starting it after the
window is complete could append one post-deadline run and contaminate frozen
acceptance evidence.

## P4 follow-on

The P4 collector may remain technically healthy after the seven-day producer
stops, but it cannot accumulate new forward samples indefinitely without a fresh
canonical READY producer. Do not repurpose or restart the completed acceptance
root for that purpose. A separate bounded continuous forward producer/feed is a
follow-on change and must preserve the completed acceptance root as read-only
evidence.

## Storage

Do not duplicate the complete acceptance tree into `/mnt/spot/backup` when
`/mnt` and `/home` are on the same filesystem. First inventory top-level
acceptance files and run directories, retain compact final evidence with
manifest/checksums, then prune transient run payloads only under a separate
post-acceptance cleanup procedure.
