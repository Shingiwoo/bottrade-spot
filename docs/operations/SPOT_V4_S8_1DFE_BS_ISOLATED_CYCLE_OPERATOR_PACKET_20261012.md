# S8 Chat B — 1dfe BS-only isolated-cycle operator packet
Date: 2026-10-12. Status: SOURCE PREPARED, ROOT EXECUTION NOT YET PERFORMED.

## Accepted receipts: do not rerun
Git main 95c978401ce79953ec31b7d3fb882d0ce93f89a3; immutable 1dfe2c311d9a24af351d9370028224529be1340f staged root-owned, 2830/2830 Git blobs PASS. Existing BS-only native CUTOVER_AT is 2026-10-12T06:19:17Z (not PAPER permission). Previous G1/G2, P0.12B backup, broker OS/kernel smoke, and 703/703 public-identity projection accepted from prior receipts. S8 notifier journal remains not ready.

## Current readback
S8 BS unit spot-s8-unified-bs-paper.service and PAPER unit spot-s8-signal-dev-paper.service both inactive/disabled and effectively pinned to 51f13dc2d670b1c47974a1bd7d33e6bdf897aa46. BS service uses UID979 spotv4bs, PrivateNetwork=yes, RestrictAddressFamilies=AF_UNIX, IPAddressDeny=any. PAPER pointer must remain unchanged. Three active/enabled production timers: spot-v4-unified-bs-v1.timer, spot-v4-canonical-signal-dev-paper-v1.timer, spot-v4-storage-housekeeping.timer. BE/LIVE unchanged.

## Reviewable operator source
scripts/ops/spot_v4_s8_1dfe_bs_only_cycle_v1.py
Canonical SHA256=394727b68051eabd5b2fa1e048e211b3982ac735dab917b41b28056606bfe538

Review and merge PR before true-root use. Root operator must stage this exact Git source object in /root/.spot-s8-bs-1dfe/s8_bs_cycle.py with root:root 0600, then independently check SHA256 above. Never directly run an untrusted UID994-staged file as root.

Root operator invokes:
    sudo /usr/bin/python3 /root/.spot-s8-bs-1dfe/s8_bs_cycle.py --preflight
    sudo /usr/bin/python3 /root/.spot-s8-bs-1dfe/s8_bs_cycle.py --run

The script requires true root; checks immutable hashes, accepted actual CUTOVER_AT, exact UID, legacy timer continuity, root-owned prior 30-level BS pointer, disabled units, missing PAPER guard. It creates ONLY a new BS 40-level root-owned drop-in pointing to 1dfe, checks effective systemd properties and unchanged PAPER pointer, then starts only the existing S8 public-only BS market broker. It launches one separate transient BS process with UID979, private network, AF_UNIX, IPAddressDeny=any, no capabilities, ProtectHome and ProtectSystem strict, writable isolated BS state. It NEVER starts the installed guarded BS/PAPER candidate or creates the PAPER cutover guard. It stops its market broker afterward, and on failure attempts to remove only its own BS 40-level override. Previously deployed releases and unit drop-ins remain immutable.

SUCCESS: one real transient returns exit 0 and Pure BS plus Fresh Rotation sidecars both PASS. WAIT_NATURAL_EVENT is valid when no new eligible event occurs. READY identity cannot be claimed by merely finding a READY file; verify exact generation/qualification, timestamps and evidence from the BS-owned write root separately. Do not fabricate signal events. No Telegram delivery, PAPER cutover or LIVE order.

## Chat B session result
SentinelX UID994 root access was denied by sudoers. Exact source Git retrieval, VPS compilation and nine bounded source assertions PASS, but operator root execution has NOT occurred. L3 deployed from 8ad82e9c differs from S8 1dfe; reconcile with Chat C before ANY shared PAPER cutover.

S8_BS_RELEASE_SHA=1dfe2c31...
S8_BS_UNIT_POINTER=PENDING_OPERATOR_ROOT
S8_BS_NETWORK_ISOLATION=CONFIG_VERIFIED_NOT_NEW_CYCLE
S8_BS_NATURAL_CYCLE=NOT_RUN
S8_READY_IDENTITY=NO_NATURAL_READY
S8_PAPER_CUTOVER=NO
BE_LIVE_CHANGE=NO

Exactly one next action: run the SHA-pinned root operator preflight and one BS-only transaction; report exact blocker if it fails. Stop rather than disabling the guard or modifying legacy timers.


## 2026-10-12 — root operator first attempt fails before preflight: Python stdlib filename collision

User ran previously documented staging command. Exact source retrieval and SHA256 succeeded (`/root/.spot-s8-bs-1dfe/operator.py: OK`) but `/usr/bin/python3` (Python 3.14) immediately failed importing `json -> re -> functools -> collections -> operator`, because the operator script itself was named `operator.py`. Python imported the local helper instead of its standard-library `operator` module. The helper did not reach `preflight()`, nor any systemd mutation. Independent SentinelX readback after the failure: BS and PAPER still point to `51f13`, S8 services inactive/disabled, three legacy timers active/enabled, S8 BS 40-level drop-in absent, PAPER cutover guard absent.

**Minimal operator-only correction, without modifying source bytes or immutable release:** Rename the SHA-verified installed root file to `/root/.spot-s8-bs-1dfe/s8_bs_cycle.py` (not `operator.py`), verify its unchanged SHA256 `394727b68051eabd5b2fa1e048e211b3982ac735dab917b41b28056606bfe538`, then invoke `/usr/bin/python3 -I` against the renamed script for `--preflight` and `--run`. The `-I` isolated import mode provides a second defense against script-directory module shadowing. Do not recreate the already-existing root directory (the original command's `test ! -e "$D"` is no longer valid). No need for another fetch, copy, G1/G2, marker bootstrap, or backup.

```bash
sudo bash -lc 'set -euo pipefail; D=/root/.spot-s8-bs-1dfe; OLD=$D/operator.py; P=$D/s8_bs_cycle.py; test -f "$OLD" && test ! -e "$P"; printf "%s  %s\n" 394727b68051eabd5b2fa1e048e211b3982ac735dab917b41b28056606bfe538 "$OLD" | sha256sum -c -; mv -- "$OLD" "$P"; chmod 0600 "$P"; printf "%s  %s\n" 394727b68051eabd5b2fa1e048e211b3982ac735dab917b41b28056606bfe538 "$P" | sha256sum -c -; /usr/bin/python3 -I "$P" --preflight; /usr/bin/python3 -I "$P" --run'
```

This correction is documentation-only: candidate OS configuration and the script's implementation/expected hash have not changed. If true-root preflight fails with a *new* precise error, stop and report that one blocker. Do not bypass any gate.


## 2026-10-12 — root cycle receipt and fail-closed triage

Operator's root-only renamed helper `s8_bs_cycle.py` SHA256 **394727b68051eabd5b2fa1e048e211b3982ac735dab917b41b28056606bfe538** ran `--preflight` PASS and `--run` with `cycle_exit=0`. Actual candidate BS effective pointer is now immutable `1dfe2c311d9a24af351d9370028224529be1340f`; PAPER pointer remains `51f13`, units inactive/disabled, S8 public broker stopped, all three legacy timers enabled/active, guard absent. AF_UNIX/network configuration enforcement present. No Telegram, BE or LIVE change.

Stage receipt: `BS_PURE_DISCOVERY_SIDECAR=FAIL_CLOSED`, `BS_FRESH_ROTATION_SIDECAR=FAIL_CLOSED`, and downstream Opportunity/Market Context/Generation/Final Qualification = `SKIP_UPSTREAM_NOT_PASS`. No natural READY identity verified. **The old helper incorrectly classified any exit-0 process with failed stages as `WAIT_NATURAL_EVENT`: this is a reporting bug, not a successful natural wait.** The `source_timestamp=NOT_EMITTED` projection was an absent wrapper field, not an established freshness error; the actual failures require BS-owned root state diagnostics.

Immutable release pin audit: `app/scripts/spot_v4_bs_fresh_rotation_refresh_v1.py` expects `EXPECTED_CLIENT_BLOB=b854d9364525b095bf88fa4557958aec87af88ed`, whereas `app/screener_v33/client.py` actual Git blob is **`acb3eddacfddd979abfa72b2be1c02caa05044d0`** in both deployed release and Git commit `1dfe`. This is a deterministic source parity blocker for Fresh Rotation; do NOT edit the immutable staged release or bypass the check. Pure Discovery's three pinned Git source blobs all match release contents. Its precise failure still requires `research/spot_v4_bs_pure_discovery_refresh_v1/latest_summary.json` and bounded scanner log diagnostics.

PR helper corrected **for future operator transactions only**, source SHA256 **`728ee2cd286ad9767031882e7b032b8926496d2794ad5e0126b7f47fe21af510`** at source commit `57c3c048b2968d3a8131eea3f620271eb2e11211`. Its evidence classification returns `BLOCKED_DISCOVERY_FAIL_CLOSED` for the actual root receipt and retains `NO_NATURAL_READY_UNTIL_VERIFIED`; no missing wrapper timestamp is represented as the source's timestamp. VPS nonroot AST execution tested five synthetic evidence scenarios PASS 5/5. **Do not confuse the source-only helper update with the earlier root-installed helper**, which remains verified at the original SHA256. Do not re-run the old helper's initial root `--preflight` now: its BS pointer drop-in already exists, and preflight correctly rejects repeat application.

Read-only next gate, to be run by root, not through SentinelX UID994 (which has no access to the BS state 0700 or system journal):

```bash
sudo /usr/bin/python3 -I - <<'PY'
import json
from pathlib import Path
r = Path('/var/lib/bottrade-spot-s8/bs')
for label, relative in [
    ('PURE', 'research/spot_v4_bs_pure_discovery_refresh_v1/latest_summary.json'),
    ('FRESH', 'research/spot_v4_bs_fresh_rotation_refresh_v1/latest_summary.json'),
]:
    p = r / relative
    if not p.is_file():
        print(label, 'SUMMARY_MISSING')
        continue
    j = json.loads(p.read_text())
    fields = ('status','scanner_returncode','refreshed','refresh_reason','tracker_age_minutes_before',
              'tracker_age_minutes_after','snapshot_age_minutes_before','snapshot_age_minutes_after')
    print(label, {k:j.get(k) for k in fields if k in j})
    parity = j.get('source_parity')
    if isinstance(parity,dict):
        print(label, 'SOURCE_PARITY', {k:bool(v.get('pass')) for k,v in parity.items() if isinstance(v,dict)})
    for key in ('scanner_stderr_tail','scanner_stdout_tail'):
        val = str(j.get(key) or '')
        print(label, key+'_PRESENT', bool(val), key+'_SHA256', __import__('hashlib').sha256(val.encode()).hexdigest() if val else '-')
PY
```

After root summary, diagnose the specific Pure scanner blocker, restore exact cryptographic provenance in a **new reviewed release** if needed, and only then run another scoped BS-only natural cycle. No PAPER cutover pending L3/L4 reconciliation and notifier journal readiness.
