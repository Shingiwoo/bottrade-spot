# S8 b8fc BS-only one natural cycle — reviewed root operator (2026-10-12)

## Objective and authority boundary

This operation validates only immutable Binance Spot **BS** candidate release `b8fc2822af38b33f40371e8abec94a9f42729706`, which is already root-staged, source parity **2,860 files**, smoke PASS. It tests Pure Discovery -> Fresh Rotation -> Unified Opportunity -> Market Context -> Generation -> Qualification and demands end-of-run callback evidence. **Never** authorize PAPER, Telegram send, BE execution, or LIVE orders. This is the successor to the 80f root operator which timed out at 405.063 seconds and must never be rerun.

Source operator `scripts/ops/spot_v4_s8_b8fc_bs_broker_cycle_v1.py` is **root-only, one-shot**, pinned to exact b8fc source and measured SHA256 hashes for all critical Python and public-market UDS client files. Operator checks:
- 3/3 legacy timers active/enabled; five S8 candidates inactive/disabled; PAPER approval guard absent;
- exact effective old BS `1dfe2c31...`, broker `3b433d67...`, PAPER `51f13dc...` SHA/WorkingDirectory, private-network, process identity, and Unix socket user/group ACLs;
- root-owned immutable release, pinned venv, BS epoch marker, approved stage report directory, no old 80f temporary drop-ins and no candidate b8fc drop-ins;
- no stale candidate S8 stage-receipt files and no pre-existing output path.

The operator creates **exactly two temporary owned drop-ins**: `51-s8-b8fc-bs-only-pointer.conf` for candidate BS and `31-s8-b8fc-public-market-bs-only.conf` for BS market broker. It starts only the BS public-market broker and an isolated **nonroot private-network transient S8 BS** process. All other units remain disabled and the legacy scheduler remains active.

## Real time budget (not a startup timeout)

- Candidate native discovery: 450s; dedicated subprocess process group with bounded SIGTERM/SIGKILL.
- Candidate Pure wrapper: 540s; Fresh wrapper: 210s.
- Transient BS systemd `RuntimeMaxSec=1020s`, `TimeoutStartSec=30s`, `TimeoutStopSec=20s`, `KillMode=control-group`, `SendSIGKILL=yes`.
- Root `systemd-run --wait --collect --quiet` bounded at **1080s** (60s allowance above cgroup runtime limit). **No `--pipe`**: child stdout is not buffered and discarded by Python on timeout. Systemd journal keeps raw child output root-only.

These limits provide independent stages/cgroup/wait boundaries but **do not guarantee PASS** if legitimate BS phases exceed the overall 17-minute cycle budget. Increasing runtime blindly is forbidden: investigate actual partial receipts first. Upstream source retains canonical network airgap and UDS broker.

## Durable provenance-gated natural receipts

Candidate Unified BS writes sanitized stage/status/timestamp/source release JSON files under `/var/lib/bottrade-spot-s8/bs/research/spot_v4_s8_bs_stage_receipts_v1/`. Both Pure and Fresh emit `RUNNING` before their child and final statuses after; if a child hangs, last durable stage indicates where progress stopped. Root operator reads only status/returncode/error-type, verifies exact target source SHA, actual nonroot file ownership, receipt time >= this operation's transient launch, no stale or symlink files and no trading/Telegram/PAPER mutation claims. It requires six PASS stages **and** a genuine *last-stage* `P4_FAST_PULLBACK_HOLDOUT_SIDECAR` receipt, plus successful transient completion; otherwise fail-closed/partial. Even a successful full BS cycle is **READY_UNVERIFIED** until separately verified via canonical plan/data evidence.

All paths are restored in `finally`: transient stopped (if still active), broker stopped, only exact owned drop-ins removed, daemon reloaded, old effective BS/broker/PAPER pointers, no guard, disabled candidates, 3/3 legacy timers verified. Receipt PASS is forbidden until rollback verification succeeds.

The root operator emits a bounded nonsecret JSON summary to the **already validated SentinelX path**:
`/mnt/spot/ext/tmp/s8-diagnostics/S8_B8FC_NATURAL_BS_20261012.json`

It never exports a raw journal, secrets, Binance payload, orders, or signal arrays to this location. The report file is exclusively created (no overwrite); operator must not be reused. The assistant reads this exact path with **SentinelX `sentinel_read`**, not a shell or long pasted logs.

## Validation

Git-archived synthetic runtime test suite on connected VPS with immutable b8fc venv: **43/43 PASS** covering 15 new b8fc operator tests, eight native process-group tests, historical 80f rollback contract and Fresh Rotation regression. No S8 candidate start or root unit change during testing. The native PASS last observed at 330.883s is confirmed by previous root postmortem; full b8fc natural status still **NOT_RUN** at authoring.

Reference documentation checked: official Binance Spot REST general API (public market-data separation; **no Binance endpoint or trading parameter change in this operator**) and systemd-run system manager semantics for `--wait`, `--collect` and `--pipe`.

## Root operator handoff (post-merge)

Append the exact merged operator SHA, independently verified source SHA256 and one-command root handoff below **after merge**. Root execution is a separate operator action: do not stage again, do not run old 80f operator, do not add authorization guard, and do not enable PAPER. If root command is not yet executed, call result **SOURCE_REVIEWED_NOT_RUN**. If operation reports failure, inspect saved redacted stages and rollback result; **do not retry** with the same one-use identity.

## 2026-10-12 verified merge identity and single root handoff

PR #1167 **MERGED** as `8f7fc47c5adaa92f3f6b0c5e062f2fd1f8fcf166`. VPS `origin/main` fetched and verified matching merge ancestry. Immutable Git object `scripts/ops/spot_v4_s8_b8fc_bs_broker_cycle_v1.py` at that merge has:
- SHA256 `bd50491484247eb094dac53d9bee951a065adcfdee91511b06de51193823f315`
- Git blob SHA1 `2ae9ebfab9fc53ebc0be678d299ca44eac34caac`
- Focused offline regressions **43/43 PASS** (operator, S8 native subprocess isolation, old 80f rollback and Fresh).
- Current report `S8_B8FC_NATURAL_BS_20261012.json` **ABSENT** and 5/5 S8 candidates still inactive/disabled. No operator run has been claimed.

Run once as an explicitly authorized root operator on VPS (source is pinned to merged immutable Git object, **not** mutable worktree). The preflight must PASS before any candidate transient is started. The body may block for up to the bounded 18-minute wait plus prep/cleanup; **do not interrupt** it or run it a second time. Review any fail-closed report rather than bypassing or raising budgets:

```bash
sudo bash -lc '
set -euo pipefail
R=/home/bottrade-spot-sync
C=8f7fc47c5adaa92f3f6b0c5e062f2fd1f8fcf166
H=bd50491484247eb094dac53d9bee951a065adcfdee91511b06de51193823f315
D=/root/.spot-s8-b8fc-bs-cycle-8f7fc4
P="$D/cycle.py"
OUT=/mnt/spot/ext/tmp/s8-diagnostics/S8_B8FC_NATURAL_BS_20261012.json
test ! -e "$D"
test ! -e "$OUT"
git -c safe.directory="$R" -C "$R" fetch --no-tags origin refs/heads/main
git -c safe.directory="$R" -C "$R" merge-base --is-ancestor "$C" FETCH_HEAD
install -d -o root -g root -m 0700 "$D"
git -c safe.directory="$R" -C "$R" show "$C:scripts/ops/spot_v4_s8_b8fc_bs_broker_cycle_v1.py" > "$P"
chmod 0600 "$P"
printf "%s  %s\n" "$H" "$P" | sha256sum -c -
/usr/bin/python3 -I -B "$P" --preflight
/usr/bin/python3 -I -B "$P" --run
'
```

The operator owns the fixed, unique sanitized receipt path `/mnt/spot/ext/tmp/s8-diagnostics/S8_B8FC_NATURAL_BS_20261012.json` and will refuse overwrite or stale stage evidence. On any blocked/timeout result, its final cleanup should restore scoped BS and broker drop-ins, leave PAPER and notifier untouched and provide `rollback_verified` in the receipt. After the root terminal call, independently verify actual effective pointers, absence of new overrides, 3 legacy timers and all S8 units.

**Subsequent assistant workflow:** once user replies `sudah`, use first-class `mcp__SentinelX__sentinel_read` against the receipt path directly, interpret six stage provenance and `terminal_reached`, validate rollback via read-only VPS, and document proof on Git. **No** PAPER/Telegram/BE/LIVE cutover follows merely from stage PASS; canonical READY and Phase B remain separately gated.

## 2026-10-12 actual b8fc root cycle receipt — PARTIAL

SentinelX first-class `sentinel_read` obtained `/mnt/spot/ext/tmp/s8-diagnostics/S8_B8FC_NATURAL_BS_20261012.json` (1,578 bytes, no truncation).

- `source_sha=b8fc2822af38b33f40371e8abec94a9f42729706`, `cycle_exit=0`, `rollback_verified=true`, both scoped pointers restored and all 3 legacy timers preserved.
- `BS_PURE_DISCOVERY_SIDECAR=PASS` (2026-10-12 14:17:07 UTC; returncode 0).
- `BS_FRESH_ROTATION_SIDECAR=PASS` (14:19:51 UTC; returncode 0).
- `UNIFIED_OPPORTUNITY_SIDECAR=FAIL_OPEN` (14:19:53 UTC; returncode 1). This is the first non-PASS stage.
- `UNIFIED_MARKET_CONTEXT`, `UNIFIED_GENERATION_REQUALIFICATION`, and `FINAL_QUALIFICATION` are `SKIP_UPSTREAM_NOT_PASS`.
- `terminal_reached=true`, final callback `SKIP_UPSTREAM_NOT_PASS`. Reaching terminal callback is not evidence that canonical qualification passed.
- `s8_bs_natural_cycle=UPSTREAM_PASS_DOWNSTREAM_NOT_VERIFIED`, `result=PARTIAL_BS_DISCOVERY_PASS_DOWNSTREAM_NOT_VERIFIED`; canonical READY unverified; PAPER=NO, Telegram=NO, BE/LIVE=NO.

Source-level root-cause candidate: Unified BS `_run_unified_opportunity_sidecar` passes only `--state-root`. Child `scripts/spot_v4_unified_opportunity_v1.py` consequently uses legacy `DEFAULT_PURE` and `DEFAULT_FRESH` paths under `/home/`. S8 transient uses `ProtectHome=yes`, whereas authoritative S8 Pure/Fresh records are under `/var/lib/bottrade-spot-s8/bs/research`. This is **deterministic input-path drift**; the precise child exception is not proven without scoped stderr. The next fix must pass explicit protected S8 `--pure-bs-ledger`, `--fresh-rotation-snapshot` and optional `--fast-strength-snapshot` paths, preserve legacy default CLI behavior and the ProtectHome sandbox, and fail closed on root mismatch. No new root run is authorized by this finding.

Independent SentinelX inspection found all five S8 candidate units inactive/disabled and all three legacy timers active/enabled after the run. This audit is separate from any future source patch and must not be rewritten as a PASS.

## 2026-10-12 — Candidate-only Opportunity input path repair, tests

Implemented in `scripts/spot_v4_strategy_matrix_shadow_v1.py`: only under the validated S8 hotpath selection, the Unified Opportunity sidecar passes explicit `--pure-bs-ledger`, `--fresh-rotation-snapshot` and `--fast-strength-snapshot` arguments from `/var/lib/bottrade-spot-s8/bs/research`. It fails before invoking the child if `app_root` differs from the trusted S8 runtime root. Without the S8 opt-in, the legacy subprocess argument list and default Pure/Fresh sources remain unchanged.

The previous b8fc natural receipt is **not overwritten**: Pure PASS, Fresh PASS, Opportunity FAIL_OPEN/returncode 1; later stages skip, terminal skipped, rollback PASS; READY unverified. Source-level legacy `/home` path drift is independently demonstrated but the specific child stderr exception remains unverified. No broad permissions, bypass of `ProtectHome`, or change to the public Binance API is attempted.

Regression on VPS from immutable Git archive: **46/46 PASS**, including S8 protected source arguments and wrong-root denial, legacy unchanged dispatch, cgroup-boundary tests, native descendant shutdown, 80f rollback compatibility, and Fresh refresh. The earlier native timeout synthetic test had incorrectly accepted only Linux process state `Z`; it now correctly accepts terminal process state `X` or `Z`. This changes test expectation only.

Latest official Binance Spot API docs checked: `binance/binance-spot-api-docs` including REST API and Market Data Only documents. This repair changes **no** exchange endpoint, query parameter, credentials, order handling, or public broker route.

This is **source-only** until a *new* immutable source release is independently staged and a separate exact-SHA one-shot operator handles fresh receipt provenance and cleanup. The b8fc release and its completed one-shot operator must not be rerun. No PAPER, notifier, BE or LIVE activation follows this source fix.
