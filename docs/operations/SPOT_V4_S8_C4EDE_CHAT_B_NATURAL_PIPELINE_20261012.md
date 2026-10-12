# Chat B — S8 c4ede protected BS natural pipeline acceptance (2026-10-12)

## Scope and source of truth
Immutable target source is **exact Git main SHA** `c4ede52ea40b041528158a6e33daccfefe4b7c70`. This already includes PR #1169 (S8 protected Opportunity Pure/Fresh/FAST paths), PR #1170 (Phase-2–6 source path allowlist and market fallback), and PR #1171 (process-termination test race repair). Last active/staged S8 candidate source was `b8fc2822af38b33f40371e8abec94a9f42729706`; do NOT rerun its one-use root operator. Legacy BS effective unit pointer remains `1dfe2c31...`, public market broker `3b433d67...`, PAPER `51f13dc...`.

Previous root evidence file `/mnt/spot/ext/tmp/s8-diagnostics/S8_B8FC_NATURAL_BS_20261012.json`: Pure PASS, Fresh PASS, Opportunity `FAIL_OPEN` returncode 1, Phase-2+ SKIP, rollback PASS. That receipt cannot prove the current Git fix passed a natural cycle.

Official Binance Spot REST and Market Data Only documentation checked 2026-10-12, including `GET /api/v3/exchangeInfo`, `GET /api/v3/klines`, and `showPermissionSets`. The current change affects no Binance request parameters or authenticated/order API; market-data remains behind the preexisting S8 UDS broker. Systemd transient guidance reviewed for `--wait` and `RuntimeMaxSec`; no `--pipe` is used.

## New scoped helpers

1. `scripts/ops/spot_v4_s8_c4ede_immutable_stage_v1.py`: root-only **inert** Git-first release staging. Requires new source exactly c4ede and base exactly b8fc. Checks exact 12-file Git delta, exact source entry count (b8fc:2860; c4ede:2868), Git blob/mode/ownership parity, unmodified protected client/Fresh broker pins and venv, all legacy timers active, 5 S8 services inactive, cutover guard absent, and old effective pointers. Adds only new immutable `/opt/bottrade-spot/releases/c4ede.../{app,venv}` and runs import/help smoke. No scanner or systemd starts; on failure remove only its new release.
2. `scripts/ops/spot_v4_s8_c4ede_bs_broker_cycle_v1.py`: one-use **BS-only** nonroot private-network systemd transient plus temporary public market UDS broker. Exact-SHA/hash-pinned. Checks old unit pointers, guard and account/network sandbox; writes unique `S8_C4EDE_NATURAL_BS_20261012.json` under existing SentinelX-readable path. Transient process uses `RuntimeMaxSec=1020s`, root wait `1080s`, `KillMode=control-group`. Native group timeout 450s, Pure 540s, Fresh 210s, fail-closed stage evidence.
3. Previous b8fc durable stage receipts are preserved in a **distinct, single-use archive directory**, not deleted: `/var/lib/bottrade-spot-s8/bs/research/spot_v4_s8_bs_stage_receipts_v1_prior_b8fc_20261012`. A new empty stage receipt root is created with UID979/GID973, 0700. Unexpected files, links or archive collision fail closed before starting. Fresh root release/timestamps/owner are independently checked when reading receipts.
4. Required **nine** exact source/timestamp/owner stage receipts: Pure, Fresh, Opportunity, Market Context, Invalidation, Generation, Entry Policy, Qualification Evidence, Final Qualification. Last `P4_FAST_PULLBACK_HOLDOUT_SIDECAR` receipt must be present as terminal callback. Missing, stale, RUNNING, mismatch, non-PASS or child failure cannot be classified full PASS. Canonical READY remains **UNVERIFIED** even if all nine stages PASS.

All temporary BS and market unit pointers are rolled back in the operator `finally`; all five S8 units must remain inactive/disabled, legacy three timers active/enabled, PAPER guard absent and Telegram/BE/LIVE unchanged. Public report contains only stage status/returncode/timestamp, not raw logs, secrets, signals, or account data.

## Verification and execution permission

VPS Git-archive synthetic regression of new helpers, protected Phase1–6 bindings, Fresh and group timeout: **60/60 PASS**. These are code safety and compatibility tests, not live natural acceptance.

SentinelX agent UID994 denied `sudo` with `sudo: I'm sorry sentinelx. I'm afraid I can't do that`. **Do not bypass sudo restrictions or root permissions.** User must invoke the exact hash-verified helper from authorized root terminal *once*. After successful completion read the unique report via first-class SentinelX `sentinel_read`. A successful Git merge or no-root test never counts as a root runtime run.

### Root handoff

**Before executing** insert the verified **merged operator helper commit SHA** and independently computed SHA256 for *both* helper files in the command. Use `git show EXACT_MERGE_SHA:... | sha256sum -c -`, never execute a mutable worktree or a previously used one-shot. Staging may only run when target release absent; cycle only after staging returns `PASS_S8_NEW_IMMUTABLE_RELEASE_STAGED_INERT`. Run once with unique output paths and do not retry on failure.

Readback paths:
- `/mnt/spot/ext/tmp/s8-diagnostics/S8_C4EDE_RELEASE_STAGE_20261012.json` (root-run shell tee with pipefail, bounded nonsecret result)
- `/mnt/spot/ext/tmp/s8-diagnostics/S8_C4EDE_NATURAL_BS_20261012.json` (root operator owned, exclusive create)

If Opportunity now PASS but Phase-2–6 FAIL/SKIP, **stop** and diagnose missing protected inputs with read-only root evidence; never infer canonical READY or bypass access control. Root run may take up to ~18 minutes. Do not schedule or repeat another cycle automatically.

## 2026-10-12 official merge + SHA256 pinned operator handoff

PR #1172 **MERGED** SHA `64f776078225776a22a355f1a7a565ce4b71a3e9`. Independent SentinelX read-only Git verification: `origin/main` exactly equals that SHA, old source `c4ede52ea40b041528158a6e33daccfefe4b7c70` is an ancestor, and the two immutable helper files at that merge have these trusted SHA256 digests:
- inert stager `scripts/ops/spot_v4_s8_c4ede_immutable_stage_v1.py`: `f83d75f8c65dceca4195f0542379494ec236e3617a45a5218ea40ec9f16529c4` (blob `5c47cd58dfe9a8bcefe68be02c1b62974960bf68`).
- one-use BS-only operator `scripts/ops/spot_v4_s8_c4ede_bs_broker_cycle_v1.py`: `3e5f38df88ba4afc92569ba37087b63006d10bb117cf54a5d4054c72ffbeee32` (blob `b3106427c4cae4a04dc73c856def673863b628e8`).

Last VPS nonroot read-only check: new release **ABSENT**, new cycle receipt **ABSENT**, all 5 S8 units inactive/disabled, no root execution by assistant. SentinelX `sudo:true` explicitly refused; do not bypass.

**Run once in an authorized root operator terminal**. This combines inert exact-release staging then its single natural BS-only cycle with independent immutable source/hashes; `set -euo pipefail` stops on failed stage or failed preflight and retains prior reports. Do not start any service manually, retry, run old b8fc operator, or widen permissions.

```bash
sudo bash -lc '
set -euo pipefail
R=/home/bottrade-spot-sync
C=64f776078225776a22a355f1a7a565ce4b71a3e9
S=f83d75f8c65dceca4195f0542379494ec236e3617a45a5218ea40ec9f16529c4
O=3e5f38df88ba4afc92569ba37087b63006d10bb117cf54a5d4054c72ffbeee32
D=/root/.spot-s8-chatb-c4ede-64f776
P="$D/stage.py"
Q="$D/cycle.py"
STAGE_OUT=/mnt/spot/ext/tmp/s8-diagnostics/S8_C4EDE_RELEASE_STAGE_20261012.json
CYCLE_OUT=/mnt/spot/ext/tmp/s8-diagnostics/S8_C4EDE_NATURAL_BS_20261012.json
test ! -e "$D"
test ! -e "$STAGE_OUT"
test ! -e "$CYCLE_OUT"
test ! -e /opt/bottrade-spot/releases/c4ede52ea40b041528158a6e33daccfefe4b7c70
git -c safe.directory="$R" -C "$R" fetch --no-tags origin refs/heads/main
git -c safe.directory="$R" -C "$R" merge-base --is-ancestor "$C" FETCH_HEAD
install -d -o root -g root -m 0700 "$D"
git -c safe.directory="$R" -C "$R" show "$C:scripts/ops/spot_v4_s8_c4ede_immutable_stage_v1.py" > "$P"
git -c safe.directory="$R" -C "$R" show "$C:scripts/ops/spot_v4_s8_c4ede_bs_broker_cycle_v1.py" > "$Q"
chmod 0600 "$P" "$Q"
printf "%s  %s\n" "$S" "$P" | sha256sum -c -
printf "%s  %s\n" "$O" "$Q" | sha256sum -c -
umask 022
/usr/bin/python3 -I -B "$P" | tee "$STAGE_OUT"
chmod 0644 "$STAGE_OUT"
/usr/bin/python3 -I -B "$Q" --preflight
/usr/bin/python3 -I -B "$Q" --run
'
```

The full one-shot BS cycle has a 1020s systemd runtime limit plus 1080s root wait bound. Operator final `rollback_verified=true` is required. Root output may show a summary, but user should only reply `sudah` afterward; assistant independently reads both receipts using first-class SentinelX `sentinel_read` (no terminal paste). If a receipt is missing, classify BLOCKED, inspect exact stage status and old pointers without rerunning. Natural Phase1–6 acceptance is **NOT CLAIMED** until those receipts exist.
