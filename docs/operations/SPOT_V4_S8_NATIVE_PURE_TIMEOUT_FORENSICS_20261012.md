# S8 80f22 BS-only: native discovery vs Pure/Fresh deadline forensics

## 2026-10-12 evidence already acquired

PR #1160's first BS-only cycle ran immutable release `80f22e9a...` under transient `spot-s8-80f-bs-once-104335.service` at 10:43:35–10:50:20 UTC, wall clock 405.063 seconds. Root operator `MAX_SECONDS=360`, `subprocess.run(systemd-run --wait --pipe, timeout=MAX_SECONDS+45)` = 405 seconds. The subprocess timed out and its unconditional cleanup restored both BS and broker pointers; 5/5 S8 candidates stayed disabled, 3/3 legacy timers active, and PAPER guard absent. No exact transient sidecar receipts were delivered. Source S8 release was staged and hash-verified; do not stage again.

Verified root-postmortem report read **directly** using SentinelX `sentinel_read`: `/mnt/spot/ext/tmp/S8_BS_80F_TIMEOUT_20261012.summary.json`, an identical copy of the audit original. In the exact candidate S8 root, native discovery `run_20261012T104339Z` produced `state/discovery_status.json` and `state/DISCOVERY_READY.json` last modified around **10:49:09 UTC**. It also wrote scanner output files of multiple megabytes from 10:43:39 onward. The candidate `research/spot_v4_bs_pure_discovery_refresh_v1/latest_summary.json` and Fresh summary were **not modified within 10:42–10:52 UTC**, and no candidate journal stage receipts exist. Thus the scan produced output, but we cannot yet claim it completed successfully or that the Pure wrapper returned.

### Deterministic source-level timeout hierarchy

From exact immutable `80f22e9a...`:
- `spot_v4_bs_pure_discovery_refresh_v1.py` native runner timeout default **300 seconds**, executing a Bash process that in turn invokes the scanner, and writes Pure `latest_summary.json` only after its child returns and snapshot refresh succeeds.
- `spot_v4_strategy_matrix_shadow_v1.py` Pure sidecar timeout **360 seconds**; Fresh sidecar **210 seconds**; thereafter Opportunity, Market Context, Generation, Qualification, and multiple research substeps are sequential.
- Root operator `spot_v4_s8_80f_bs_broker_cycle_v1.py` applies a single **405-second** outer wait, so this budget is not sufficient as a general acceptance bound for a 300s native refresh followed by Fresh and downstream stages. The observed 405.063s stop matches that external deadline. This does **not** prove native scanner root cause: it might have timed out, exited after 300s, or returned PASS but been slow in Pure snapshot processing. Do not simply increase the outer timeout without examining the actual original native completion receipts.

The `DISCOVERY_READY.json` emitted by the *legacy scanner* is explicitly only **diagnostic** and cannot authorize canonical READY. Legacy BS routine's ongoing PASS journal lines must not be confused with this S8 candidate transient.

## Safe targeted root postmortem

Source-only read-only utility:
`scripts/ops/spot_v4_s8_native_pure_postmortem_v1.py`

It checks **only six exact pre-existing JSON files** under `/var/lib/bottrade-spot-s8/bs`:
1. `state/discovery_status.json`
2. `state/DISCOVERY_READY.json`
3. `discovery/run_20261012T104339Z/scan_progress_v3_3.json`
4. `discovery/run_20261012T104339Z/hasil_scan_metrics_v3_3.json`
5. `research/spot_v4_bs_pure_discovery_refresh_v1/latest_summary.json`
6. `research/spot_v4_bs_fresh_rotation_refresh_v1/latest_summary.json`

It exports strictly whitelisted scalar **status/timing/count** fields, timestamps, limited schema keys and file sizes; never a full JSON payload, stderr/stdout, ticker list, token, environment, Telegram content, or trading signal. Symlinks and oversized files are rejected; nonroot runs fail. No scanner, broker, systemd service, scheduler, discovery job, Telegram, PAPER, BE or LIVE is invoked. The only write is a unique, immutable-ish report JSON in:

`/mnt/spot/ext/tmp/s8-diagnostics/s8-native-pure-phase-20261012/native_phase.json`

This path is already on the SentinelX allowlist. Access it using **`sentinel_read` directly**, not via shell execution. Seven synthetic security and provenance tests PASS on VPS archived exact branch. Do not re-run root BS cycle.

## Remaining gating

Until the new report shows whether `discovery_status.cycle_status` is PASS or ERROR, whether scanner elapsed more than 300 seconds, and whether Pure/Fresh summaries were emitted in the S8 window, classify `PURE_DISCOVERY=BLOCKED_UNVERIFIED`, `FRESH_ROTATION=BLOCKED_UNVERIFIED`, `BS_NATURAL_CYCLE=BLOCKED_TIMEOUT`, and `CANONICAL_READY=UNVERIFIED`. Do not run a new timed BS cycle or paper cutover on guesswork.

After formal merge of this diagnostic-only change, append its reviewed merge commit SHA and SHA256 to this runbook and issue exactly one root command that copies *only the reviewed helper* from Git object into a new root 0700 directory. The root command must print only report location and short classification, which SentinelX then reads directly.

## Git merge verification and approved root evidence export (2026-10-12)

Official GitHub PR #1163 **MERGED** as exact SHA `4d6197264fdc54f5a26dce3247065aecf1444868`. A separate read-only SentinelX git inspection confirms the same `origin/main` and exactly that merge ancestor. The helper `scripts/ops/spot_v4_s8_native_pure_postmortem_v1.py` was extracted from **that immutable Git commit**:
- SHA256 `490364274608829d0645b4eb2642fee6298dd3e60a20dd94a1e3691d450b58f7`
- Git blob SHA1 `810ee773926eb13bb8bda3c972d625fe89cf5304`
- Focused tests `7/7 PASS` from the exact branch's archived source on VPS, no root or systemd mutations.

The independent shared receipt proposal from PR #1164 was merged concurrently but its root provisioning was explicitly **not executed**; do not assume the new shared receipt hierarchy is available. The older verified `/mnt/spot/ext/tmp/s8-diagnostics` directory is root:root 0755 and can be read using first-class SentinelX `sentinel_read`. Continue to use this already verified location for the one-time forensics until shared store is provisioned and verified end-to-end.

**Run on VPS as an authorized root user, once (NOT the old BS one-cycle runner):**

```bash
sudo bash -lc '
set -euo pipefail
R=/home/bottrade-spot-sync
C=4d6197264fdc54f5a26dce3247065aecf1444868
H=490364274608829d0645b4eb2642fee6298dd3e60a20dd94a1e3691d450b58f7
D=/root/.spot-s8-native-pure-postmortem-4d6197
P="$D/postmortem.py"
test ! -e "$D"
git -c safe.directory="$R" -C "$R" fetch --no-tags origin refs/heads/main
git -c safe.directory="$R" -C "$R" merge-base --is-ancestor "$C" FETCH_HEAD
install -d -o root -g root -m 0700 "$D"
git -c safe.directory="$R" -C "$R" show "$C:scripts/ops/spot_v4_s8_native_pure_postmortem_v1.py" > "$P"
chmod 0600 "$P"
printf "%s  %s\n" "$H" "$P" | sha256sum -c -
/usr/bin/python3 -I -B "$P" --run-id s8-native-pure-phase-20261012
'
```

Root command should print only `S8_NATIVE_PHASE_REPORT=...` and `CLASSIFICATION=...`. Its report is `/mnt/spot/ext/tmp/s8-diagnostics/s8-native-pure-phase-20261012/native_phase.json`. After the operator says **sudah**, read the file directly through `sentinel_read`; do not require user copy/paste, and do not bypass a forbidden OS/agent path to read the six protected inputs. The root helper itself reads only whitelisted status fields and writes only an audit report. It does not run the scanner, change timers, signal Telegram, or authorize READY/PAPER/BE/LIVE.

Current evidence remains `BLOCKED_TIMEOUT` for the full S8 BS natural cycle. Native status PASS/ERROR, exact Pure summary stage and READY remain unverified pending the safe root evidence export.

## 2026-10-12 — native PASS verified; candidate-only timeout remediation (source review)

New direct SentinelX root receipt `/mnt/spot/ext/tmp/s8-diagnostics/s8-native-pure-phase-20261012/native_phase.json` is **verified and readable**; `S8_NATIVE_DISCOVERY=PASS`, `exit_code=0`, `started_at=2026-10-12T10:43:39.049090Z`, `completed_at=2026-10-12T10:49:09.932488Z`, **330.883 seconds**. `scan_progress.phase=COMPLETE`. The only Pure `latest_summary.json` and Fresh `latest_summary.json` remain from **09:08 UTC** and DO NOT pertain to that new S8 run. Overall root transient timed out at **405.063s** and its cleanup passed. No canonical READY.

Causal design defect: `spot_v4_bs_pure_discovery_refresh_v1.py` runs `/bin/bash` with a **300s** `subprocess.run` timeout; the Bash script in turn invokes a native Python child that can still complete after Bash is killed, and the wrapper does not catch `TimeoutExpired` to create a Pure summary. The 330.883s native PASS and missing Pure summary strongly match this failure mechanism, although no historical process-tree recording proves the exact kill sequence.

### Candidate-only fix on `fix/s8-native-timeout-process-group-receipts-20261012`

- **Legacy paths preserved**: no S8 environment flag → `refresh_timeout_seconds=300`, existing `subprocess.run` native invocation and error behavior, parent Pure timeout 360s.
- **S8 mode only**: native budget **450s** (observed clean full scan 330.883s + ~119s headroom), parent Pure sidecar budget **540s**, no implicit change to Fresh's 210s budget. The native shell+scanner run in a dedicated `start_new_session=True` process group, whose entire group receives SIGTERM and then SIGKILL with bounded grace on timeout. No detached scanner is permitted to silently continue writing state when the wrapper has failed.
- **Fail-closed receipt**: candidate Pure `TimeoutExpired` now writes `FAIL_CLOSED_NATIVE_DISCOVERY_TIMEOUT` including only bounded timeout metadata to its existing `latest_summary.json`; unexpected errors write `FAIL_CLOSED_NATIVE_DISCOVERY_EXCEPTION` and error *type only*, never exception text. A non-PASS summary does not authorize downstream promotion.
- **Durable stage receipts**: candidate-only Unified BS writes sanitized `stage/status/time/release/returncode/error_type` JSON files to `/var/lib/bottrade-spot-s8/bs/research/spot_v4_s8_bs_stage_receipts_v1/`. Standard console output still exists, but is no longer the only source of evidence when the outer `systemd-run --pipe` subprocess reaches its deadline. The Pure and Fresh stages first emit `RUNNING`; subsequent stage results overwrite their named receipt with a final status. No signal data, stdout/stderr, credentials, trade plan, or API payload is stored in those receipts.
- **Root boundary remains**: no service, timer, network permission, PAPER, notifier, BE or LIVE cutover in the source change. At minimum, root operator must be **separately reviewed and SHA-pinned** to a new immutable release, because previous `80f22` operator's 405s budget was insufficient even for Pure+Fresh and full BS. Do NOT rerun original one-shot operator. Native/Pure budget and systemd parent budget must be validated as a combined contract, not simply set to an arbitrary long timeout.

S8 testing must demonstrate killing an actual synthetic Python grandchild (not just Bash), a successful short child, candidate timeout summary, unchanged legacy exception semantics, status-only stage receipts, and zero runtime action from tests. A source-level PASS is **not** a natural S8 production PASS: run a newly reviewed root cycle only after immutable SHA, fixed operator guard, and root authorization. Existing timers and PAPER isolation remain the critical hold gates.

## Controlled immutable candidate staging (source-only helper review)

PR #1165 candidate source is anchored at immutable merged Git commit `b8fc2822af38b33f40371e8abec94a9f42729706` (Git `main` merge parent `f98b...`). The source commit has **2,860** regular Git entries. Exactly **20** paths differ from prior immutable release `80f22e9ab00776d017f25d38b360307877e691f1`, of which four mandatory changed paths implement S8 native process-group cleanup, candidate Pure 450s budget, durable stage receipts, and synthetic tests. Old S8 BS effective pointer remains `1dfe2c31...`; old market broker pointer `3b433d67...`, PAPER `51f13dc...`. Legacy is untouched.

A **separate root-only inert stager** was implemented at `scripts/ops/spot_v4_s8_b8fc_immutable_stage_v1.py` and must be obtained from the exact independently merged root-helper commit, not mutable staging. Its `SOURCE_SHA=b8fc...` is **static**. It validates the exact Git delta, both source trees and blob modes, old immutable release and venv integrity, disabled S8 services, legacy timer states, PAPER guard absence and pointers before creating only `/opt/bottrade-spot/releases/b8fc.../{app,venv}`. It checks Python import/help in candidate BS and PAPER paths but never executes a scanner or starts a unit. No S8 service activation, Telegram, BE, live trading, or paper cutover occurs here. It rolls back only its newly created release on a staging failure; prior immutable release remains intact.

Offline root-stager tests (scoped SHA/pointer/run/authorization safety) **4/4 PASS** in Git-archived test runner on VPS, in addition to **28/28 PASS** for S8 timeout repair and existing Fresh/80f-operator contracts. Do not change effective BS/Broker unit pointers as part of staging.

The root stager itself still needs a **separately authorized root invocation**, with hash verified after merge, to prove source-release parity and write a short JSON receipt in the SentinelX-readable folder. After that, a separately source-reviewed/new exact-SHA operator must be created and tested to run **one** S8 BS-only natural cycle with aligned per-stage and outer limits; never reuse the 405s old one-shot operator. Full natural BS PASS and canonical READY remain BLOCKED/UNVERIFIED until that distinct acceptance is complete. The user's 40-minute work-session extension does not constitute authorization to enable PAPER, Telegram or BE/LIVE.

## 2026-10-12 post-merge operator handoff — inert staging only

Official GitHub PR #1165 candidate fix is in `main` as merge SHA `b8fc2822af38b33f40371e8abec94a9f42729706`; independently verified via actual VPS Git commit parents `18320b6d...` and `f98b819...`. PR #1166 Git-first **inert** stage helper is merged as `0d5b38c95f50487ae519e80d9bb5da17f65f388f`. VPS `origin/main` matches exact helper merge. The static source-release target deliberately remains `b8fc2822...` (not helper commit); this preserves a previously reviewed 20-file delta from immutable `80f22e9a...`.

Helper identity from VPS immutable Git object `0d5b38c...`:
- Path: `scripts/ops/spot_v4_s8_b8fc_immutable_stage_v1.py`
- SHA256: `84c810cf13714f399ab7f0ae48df49a83240feed5c75039ece89ba1daf2d0ced`
- Git blob SHA1: `6c539af1ba37c4f48c14ff3a1d92177bb8f5e976`
- 4 focused inert-stage tests PASS; combined source and old S8 rollback tests 28 PASS.

Execute **once** from user-authorized root terminal. The script only stages the immutable release and runs import/help smoke; **does not start scanner/service or change BS/Broker/PAPER pointers**. The one-line sanitized receipt is preserved in SentinelX-readable `/mnt/spot/ext/tmp/s8-diagnostics/S8_B8FC_RELEASE_STAGE_20261012.json`.

```bash
sudo bash -lc '
set -euo pipefail
R=/home/bottrade-spot-sync
C=0d5b38c95f50487ae519e80d9bb5da17f65f388f
H=84c810cf13714f399ab7f0ae48df49a83240feed5c75039ece89ba1daf2d0ced
D=/root/.spot-s8-b8fc-inert-stage-0d5b38
P="$D/stage.py"
OUT=/mnt/spot/ext/tmp/s8-diagnostics/S8_B8FC_RELEASE_STAGE_20261012.json
test ! -e "$D"
test ! -e "$OUT"
test ! -e /opt/bottrade-spot/releases/b8fc2822af38b33f40371e8abec94a9f42729706
git -c safe.directory="$R" -C "$R" fetch --no-tags origin refs/heads/main
git -c safe.directory="$R" -C "$R" merge-base --is-ancestor "$C" FETCH_HEAD
install -d -o root -g root -m 0700 "$D"
git -c safe.directory="$R" -C "$R" show "$C:scripts/ops/spot_v4_s8_b8fc_immutable_stage_v1.py" > "$P"
chmod 0600 "$P"
printf "%s  %s\n" "$H" "$P" | sha256sum -c -
umask 022
/usr/bin/python3 -I -B "$P" | tee "$OUT"
chmod 0644 "$OUT"
'
```

Result acceptance gate: read the output file directly via first-class SentinelX `sentinel_read`; confirm `result=PASS_S8_NEW_IMMUTABLE_RELEASE_STAGED_INERT`, source exact `b8fc...`, unchanged unit pointers and timer states. A PASS from inert staging is **NOT a natural BS run PASS, not an authorization to deploy, not canonical READY, and not permission to activate PAPER**.

**Incomplete beyond this handoff:** the newly merged candidate has not yet been staged on VPS root or naturally exercised; previous 405s operator must never be reused. An entirely separate reviewed root one-shot operator with aligned per-stage/cgroup budgets and exact b8fc release identity remains necessary before full BS-only acceptance; ensure no stale unit drop-ins or PAPER guard. Do not merge old draft L3/L4 PR #1153 as part of this staging helper.

## 2026-10-12 13:43 UTC — root inert staging completed and independently verified

**Supersedes the previous "not yet staged" handoff only; the natural BS acceptance HOLD remains.** The root operator invoked SHA-pinned inert staging. Primary receipt was independently accessed via first-class SentinelX `sentinel_read` at:
`/mnt/spot/ext/tmp/s8-diagnostics/S8_B8FC_RELEASE_STAGE_20261012.json`
- Receipt SHA256 observed on VPS: `bfadf3c963107e35d85a5fc11265ec05457e6baf1a5d88877b6c82e80bd6e0c3`
- Receipt `result=PASS_S8_NEW_IMMUTABLE_RELEASE_STAGED_INERT`
- `source_git_sha=b8fc2822af38b33f40371e8abec94a9f42729706`
- `source_blob_parity=2860`, `candidate_source_changed_exact_allowlist=true`, `s8_native_process_group_timeout_integrated=true`
- `relocated_python_import_smoke=PASS_BS_PAPER_HELP_ONLY`, `prior_release_unchanged=true`, `client_git_blob_pin_unchanged=true`
- `candidate_started=false`, `candidate_units_changed=false`, `telegram_sent=false`, `paper_cutover=false`, `be_live_change=false`.

Independent nonroot SentinelX read-only physical verification at **2026-10-12T13:43:24Z** confirms `/opt/bottrade-spot/releases/b8fc2822af38b33f40371e8abec94a9f42729706/{app,venv}` exists root:root 0755, `venv/bin/python` root:root 0755, and the three relevant candidate source Python files are root:root 0644:
`scripts/spot_v4_bs_pure_discovery_refresh_v1.py`,
`scripts/spot_v4_s8_native_subprocess_v1.py`,
`scripts/spot_v4_strategy_matrix_shadow_v1.py`.

All five S8 candidate units remain **inactive/disabled** and pointed to prior immutable releases (BS `1dfe2c31...`, broker `3b433d67...`, PAPER `51f13dc2...`); all 3 legacy timers are **active/enabled**. Both temporary 80f BS/broker pointer drop-ins are absent, root PAPER approval guard absent.

**Gate update**: `S8_IMMUTABLE_STAGE=PASS`. **Still** `S8_NEW_NATURAL_BS_CYCLE=NOT_RUN`, `S8_PURE_FRESH_DOWNSTREAM=UNVERIFIED`, `CANONICAL_READY=UNVERIFIED`, `PAPER_CUTOVER=NO`. Do **not** rerun the old 405-second operator, assume 450/540s budgets prove whole-cycle sufficiency, or enable candidate units automatically. Next deliverable is a **new separately reviewed b8fc exact-SHA BS-only operator with bounded overall wall time, per-stage receipts, robust scoped rollback**. Its source-only tests must pass before a separate root invocation, and its cycle evidence should be stored in SentinelX-readable root report path, not pasted as long terminal logs.
