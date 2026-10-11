# S8 P0.12A continuation — live source scope expansion and root writer census

Date: 2026-10-11 (Asia/Jakarta). Repository: Shingiwoo/bottrade-spot. CHANGE_ID=S8_P012A_ACTIVE_WRITER_CLOSURE_CENSUS_V1. Existing component owner: SPOT V4/S8 operational recovery. **No new trading authority or scheduler.**

## Why the previous three-timer PASS is not the final backup gate

Operator-authorized rehearsal **succeeded** at 2026-10-11T13:40:02Z–13:40:38Z: legacy Unified BS, Canonical Signal Dev PAPER and Storage Housekeeping timer triggers stopped temporarily; in-flight services completed naturally; all timers restarted active, Signal Dev and Unified BS subsequent activity observed. See SPOT_V4_S8_P012A_PAPER_TIMER_DRAIN_AND_RESUME_REHEARSAL_20261011.md.

The rehearsal established operational *restartability*, not comprehensive *quiescence*. A fresh read-only direct VPS inspection found, in addition to these three timers, other active Spot timers: custom signal, account performance and reconcile, A2 incremental, taker-flow forward, FRED daily, and two transient macro W42 timers. These **must be mapped to the protected state before any claim that all writers are paused**. The other timers were neither stopped nor modified in this session.

## Concrete new scope finding

The **running legacy** Unified BS source SHA256 is
5ad518c9f6f713e1c44953d12947f39f5a10fa64402524c7e348fc10a84f57ea;
the **running legacy** Signal Dev PAPER source SHA256 is
db41daaa202d18733ec2b6f7a98cf186bbcf7d221abb83c988273e65562813e3.

A bounded regex scan of both **live source files** found 34 distinct research-root-shaped *names*. This is a candidate list, not a claim that each name is a live writer or a root requiring restoration. At inspection time 33 matching research directories existed, one did not. That observation supersedes use of the **earlier 12-root P0.7/P0.11 starting inventory as a complete full-backup allowlist**. Specific additional names included Pure BS and Fresh Rotation refresh, unified market context, final entry/qualification/target-exit research, lane timing and lifecycle, strategy forward validation, weekly macro context, market mover evidence, and blocker taxonomy. Core Signal Dev nested ledgers, triggers, events and Telegram dedup mappings, separate paper lifecycle, legacy migration Telegram and UID980 protected Micro pair remain explicitly necessary.

Missing source-name directory: spot_v4_final_qualification_evidence_v1. **Do not create it automatically or treat absence alone as proven corruption**; verify writer activation/configuration. The S8 generation-request bridge remains intentionally absent from the old runtime (installed S8 candidate is inert).

This is a material coverage improvement, not a new strategy. Runtime SOURCE/STATE distinctions remain: the S8 Git branch is NOT the deployed source.

## Root-private, read-only operator audit shipped

Path: scripts/ops/spot_v4_s8_p012a_active_writer_closure_root_readonly_v1.py

- Root-only; no command-line arguments, no runtime source installs, no timers stopped, no files copied/deleted, no orders, network, credentials or file mutations.
- Hard-pins BOTH running legacy source SHA256 values and refuses source drift.
- Enumerates candidate research directories, three required and other active Spot timers, root and system crontabs by count (not contents), currently writable /proc descriptors grouped only by state domain, and UID980 protected pair file metadata.
- Does **not** print crontab lines, Telegram routes, API keys, state JSON contents or writable FD concrete paths. Do not upload the full protected JSON report to public Git.
- The root cron scan expressly reports unresolved indirection. Snapshot coherency, independent recovery, and cutover remain false. Exit **4 is expected on any root run**, exit **40 nonroot**, exit **42 unexpected options**. A stable/quiet observation is not proof that future cron jobs cannot write.

Source SHA256 for the exact root-audit script at Git commit 05e769467a8441ef7c64060d973dfa641352d2f8:
5c7085ad895f0f0b1458d4421e0d0687dd5776db27b9b87f07046bc0e4fb6a4d.

### Operator-only command (no service interruption)

This is the **single outstanding root action** needed for the privileged writer census. Run on VPS terminal with sudo. It copies exact SHA from the already connected Git checkout into a root-private directory and verifies SHA256 **before execution**. It writes only one private report.

~~~bash
set -euo pipefail
REPO=/mnt/spot/ext/worktrees/chat-c-s8-main-baseline-20261011
COMMIT=05e769467a8441ef7c64060d973dfa641352d2f8
REL=scripts/ops/spot_v4_s8_p012a_active_writer_closure_root_readonly_v1.py
HASH=5c7085ad895f0f0b1458d4421e0d0687dd5776db27b9b87f07046bc0e4fb6a4d
SRC="$(mktemp)"
trap 'rm -f "$SRC"' EXIT
git -C "$REPO" fetch --no-tags origin "$COMMIT"
git -C "$REPO" show "$COMMIT:$REL" > "$SRC"
echo "$HASH  $SRC" | sha256sum -c -
sudo install -d -o root -g root -m 0700 /root/.spot-s8-p012a
sudo install -o root -g root -m 0600 "$SRC" /root/.spot-s8-p012a/audit.py
echo "$HASH  /root/.spot-s8-p012a/audit.py" | sudo sha256sum -c -
sudo sh -c 'umask 077; /usr/bin/python3 /root/.spot-s8-p012a/audit.py > /root/.spot-s8-p012a/report.json; test "$?" -eq 4'
sudo python3 -c 'import json; p="/root/.spot-s8-p012a/report.json";d=json.load(open(p));print("SOURCE_ROOTS",d.get("source_named_root_count"),"ACTIVE_SPOT_TIMERS",sum(v.get("active",False) for v in d.get("live_spot_timers",{}).values()),"CRON_ENTRIES",d.get("cron",{}).get("executable_entries"),"CRON_REFERENCES",d.get("cron",{}).get("direct_sensitive_root_references"),"WRITABLE_FD_MATCHES",d.get("writable_fd_observation",{}).get("writable_fd_matches"),"WRITER_COVERAGE",d.get("writer_graph_closed"),"S8_GO",d.get("s8_paper_cutover_authorized"))'
sudo sha256sum /root/.spot-s8-p012a/report.json
~~~

Expected safe pattern: script source hash PASS twice, sanitized counters, WRITER_COVERAGE False, S8_GO False, and report SHA256. **Do not interpret NO-GO as a script failure**; this read-only tool intentionally makes no production decision.

## Next direct execution, not more disk-size analysis

1. Use the root census to close ownership of **every writer touching the restorable domains**, including indirection in root cron, other Spot timers and protected Micro. Reject any unknown write path.
2. Once exact small pause allowlist and data allowlist are reconciled, execute a **separately reviewed bounded maintenance transaction**: record original timer states, arm independent auto-resume, pause only the relevant timers, allow natural drain, verify no other writer, snapshot protected Micro pair + exact State/Signal Dev/PAPER/Telegram mappings, create SHA manifest, restore a real copy into a separate root-owned recovery path, verify, then restore/check original timers even on failures.
3. The earlier capacity estimate of about 196.8 GB free is enough for a local copy; a copy **on the same filesystem** does not protect against disk failure. Do not block the PAPER project merely to repeatedly size old temporary files. Do not delete 10.73 GB of historical temporary Sonar files without a separate approved cleanup gate.
4. Only if snapshot+restore and S8 acceptance pass, request a **separate** scoped PAPER cutover. No Binance LIVE order change.

### Verification / status

- Source-only synthetic recovery model and source-only root census, with isolated tests. **25/25 targeted unittest PASS** at exact Git SHA 05e769467a8441ef7c64060d973dfa641352d2f8; nonroot audit blocked with expected exit40.
- No root audit has been executed by the assistant (SentinelX sudo:true disallowed). Operator-only instruction is provided above.
- Production timer state during this continuation: three core timers were rechecked active; no new mutation during this continuation. Other active Spot timers not stopped.
- Root inspection, coherent snapshot and independent restore: **PENDING**.
- BINANCE_LIVE_ORDER_CHANGE=NO; S8_PAPER_CUTOVER=NO_GO.

FINAL_STATUS=P012A_25_FIXTURE_TESTS_PASS__LIVE_SOURCE_SCOPE_EXPANDED__ROOT_WRITER_CENSUS_PREPARED__OPERATOR_ROOT_ACTION_PENDING__DATA_UNTOUCHED__S8_NO_GO
