# S8 public BS: bounded root journal diagnostic export (2026-10-12)

## Why the previous root journal paste was not accepted

The first S8 immutable BS-only run used `80f22e9ab00776d017f25d38b360307877e691f1`, transient `spot-s8-80f-bs-once-104335.service`. Operator preflight PASS, then `BLOCKED_TimeoutExpired` and clean rollback of both scoped systemd unit pointers. Correct UTC root journal confirms transient **started at 10:43:35 UTC** and was stopped at **10:50:20 UTC**, measured wall **405.063 seconds**, exactly matching operator subprocess `MAX_SECONDS+45=405`. Public broker ran **10:43:32 to 10:50:20 UTC**, peak memory 168.8 MiB; BS transient peaked at 508.2 MiB. This strongly attributes the reported timeout to the `systemd-run --wait --pipe` subprocess wait deadline, **not** the market broker's 30-second activation timeout.

The unscoped `--grep` also surfaced ongoing **legacy** Unified BS stage logs with `screener_v33/client.py` under `/home/coin_screener_v4_0_0_rc1_1` and `EXPECTED_CLIENT_BLOB=b854d936...`. Pure/Fresh/Opportunity/Market/Generation/Qualification PASS in those lines is **not evidence** of the S8 transient. The S8 child stdout, its scoped stages, and reason it did not exit by 405 seconds remain UNVERIFIED. Nor does this establish a new broker `exchangeInfo` error. The original d230 root summary FAIL_CLOSED is historical, not S8 80f proof. There is no justified READY/paper cutover.

## Durable, controlled receipt storage

New source-only root diagnostic collector:

`scripts/ops/spot_v4_s8_root_diagnostic_export_v1.py`

It reads (does NOT modify) the exact transient unit journal, its public broker journal, effective systemd unit/timer states and *metadata only* about file creation timestamps in `/var/lib/bottrade-spot-s8/bs`. It extracts sanitized status/returncode from exact transient-unit stage records if they exist. It **never** copies raw stdout/stderr tails, token values, full journal lines, env vars, credential files or trading/order payloads into public receipts.

Output root (shared via SentinelX UID994):

`/mnt/spot/ext/tmp/s8-diagnostics/<run-id>/summary.json`

Each explicit `run-id` must be unique. Root-only creation is bounded to an exclusive new folder; report directory 0755 and sanitized JSON 0644, no chmod to existing application directories. SentinelX UID994 (member `bottrade-data`) can read the resulting report from its already connected agent. The operator refuses nonroot execution, symlink report root, invalid or >2h UTC windows. It does not change candidate systemd drop-ins, rerun S8, enable PAPER, send Telegram or touch BE/LIVE.

Runtime acceptance from such a report is evidence-only. No status is promoted to READY based on manager start/stop logs; exact transient-unit sidecar receipts must exist, otherwise `S8_NATURAL_UNVERIFIED_WITHOUT_EXACT_UNIT_STAGE_RECEIPTS`.

## Root command and version pin

After the diagnostics-only PR is merged, use the new **exact merge SHA** and its independently measured `sha256sum` for the script. Do NOT run unreviewed branch source, copy historical run-once operators, or increase any timeout to make a PASS.

Official exact command and SHA are appended in the post-merge section of this document. Run just once and print only the short report path and bounded outcome; future troubleshooting should refer to the stored JSON path and be read via SentinelX.

## Safety gates

- Keep all five S8 candidate services inactive/disabled and all three legacy timers active/enabled.
- PAPER authorization guard must stay absent; zero Telegram sends or BE/LIVE mutations.
- The stored report is an operational summary only, not a complete dump of sensitive journals.
- If deeper logs are needed, keep them root-private and extract only carefully bounded, sanitized fields.

## Merged root-only extraction command, exact immutable identity

PR #1162 MERGED as `7576077327fb908b30a0a24ba37132542dda79a3`; VPS `origin/main` and exact merge ancestor PASS. The helper `scripts/ops/spot_v4_s8_root_diagnostic_export_v1.py` was independently extracted through `git show` and SHA256 verified:

- Script SHA256 `96014015ad7692d4271977e7e31d94e21317f29996c17a3832864f2f304e11e8`
- Git blob `9039c0bcd78c394608d9daab19465a43c37386c9`
- Five focused tests PASS; nonroot invocation fails and does not create a report.

Run this **read-only operational evidence collector once** in root's VPS shell. The path is new and exclusive; do not rerun the old BS cycle operator:

```bash
sudo bash -lc '
set -euo pipefail
R=/home/bottrade-spot-sync
C=7576077327fb908b30a0a24ba37132542dda79a3
H=96014015ad7692d4271977e7e31d94e21317f29996c17a3832864f2f304e11e8
D=/root/.spot-s8-diagnostic-export-757607
P="$D/export.py"
test ! -e "$D"
git -c safe.directory="$R" -C "$R" fetch --no-tags origin refs/heads/main
git -c safe.directory="$R" -C "$R" merge-base --is-ancestor "$C" FETCH_HEAD
install -d -o root -g root -m 0700 "$D"
git -c safe.directory="$R" -C "$R" show "$C:scripts/ops/spot_v4_s8_root_diagnostic_export_v1.py" > "$P"
chmod 0600 "$P"
printf "%s  %s\n" "$H" "$P" | sha256sum -c -
/usr/bin/python3 -I -B "$P" --run-id s8-80f-timeout-20261012 --since "2026-10-12 10:42:00" --until "2026-10-12 10:52:00"
'
```

Output path is exactly `/mnt/spot/ext/tmp/s8-diagnostics/s8-80f-timeout-20261012/summary.json`. The root script prints only the report path, timeout alignment and number of exact transient stage receipts, not a long root log. The saved JSON is accessible to the already-connected SentinelX UID994; future follow-up inspections can read this path directly without user log copy. Existing operator cannot overwrite an already-used run-id (one-shot immutable evidence).

Important: this is **evidence extraction only**. It does not rerun BS, change unit pointers or enable PAPER. A report with zero exact transient sidecars remains `S8_NATURAL_UNVERIFIED_WITHOUT_EXACT_UNIT_STAGE_RECEIPTS`; do not upgrade legacy PASS to S8 PASS.
