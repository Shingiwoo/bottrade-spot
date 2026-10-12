# S8 c4ede late-stage canonical/terminal forensics — 2026-10-12

## Previous natural evidence and exact causal dependency

Root receipt `/mnt/spot/ext/tmp/s8-diagnostics/S8_C4EDE_NATURAL_BS_20261012.json` (read by SentinelX): exact immutable c4ede Git source, natural Pure/Fresh/Opportunity and Phase 2–6 **nine-stage PASS** with `cycle_exit=0`, `rollback_verified=true`. Last callback `P4_FAST_PULLBACK_HOLDOUT_SIDECAR` existed but `status=SKIP_UPSTREAM_NOT_PASS`. This does not prove canonical READY, final plan eligibility, or strategy profit.

At exact source `c4ede52ea40b041528158a6e33daccfefe4b7c70`, `scripts/spot_v4_strategy_matrix_shadow_v1.py`:
- `P4_FAST_PULLBACK_HOLDOUT_SIDECAR` is invoked with `upstream_status=str(strategy_forward_validation_sidecar.get("status") or "")`. The function returns `SKIP_UPSTREAM_NOT_PASS` unless the prior strategy-forward status is exactly `PASS`. **Therefore terminal SKIP proves its immediate upstream did not pass; it does NOT establish which earlier component failed**.
- `CANONICAL_BS_PLAN_READY_SIDECAR` is invoked with `upstream_status` from Phase-7 Final Target/Exit. It is not a direct child of the nine checked Phase 1–6 stages.
- Phase-7/8 scripts have numerous default `/home/coin_screener...` research inputs, not a fully reviewed S8 state-bound CLI path contract. A `--state-root` alone does not guarantee child inputs can be read under `ProtectHome=yes`. This is a **source-level exposure**, not yet proven to be the cause of this exact run's terminal SKIP.
- The prior c4ede root operator accepts a terminal **receipt present** with a SKIP status when nine earlier stages pass. Its result `PASS_BS_ALL_STAGES_READY_UNVERIFIED` must never be interpreted as late-stage terminal PASS or canonical READY.

The private BS research receipt directory is intentionally not on SentinelX's read allowlist. A first-class read returned `path_not_allowed`; never weaken SentinelX's allowlist, file permissions or systemd sandbox.

## Targeted existing-data root report

Source-only exact c4ede diagnostic helper: `scripts/ops/spot_v4_s8_c4ede_late_stage_postmortem_v1.py`.

- Requires explicit authorized root UID, verifies that protected state directories belong to UID979 and public output directory belongs to root, checks only 20 exact stage receipt basenames and seven fixed private research output paths. Validates each receipt `model`, `stage`, exact c4ede `source_release`, no mutation assertions, size, link count, UID979 and event time within the prior 2026-10-12 16:25–16:40 UTC cycle.
- Exports **only** bounded stage `status`, `time_utc`, numerical return code, safe `error_type` and files' `present/bytes/mtime` metadata. It does NOT export raw plan/latest JSON, symbols, prices, trade signals, stderr/stdout, tokens, environment, or source logs.
- Does **not** run a scanner, scheduler, subprocess, systemd, market network request, Telegram, PAPER, BE or LIVE. Only creates one unique public receipt exclusively at `/mnt/spot/ext/tmp/s8-diagnostics/S8_C4EDE_LATE_STAGE_FORENSICS_20261012.json`.
- Synthesized Git archive tests **7/7 PASS** on VPS with the immutable c4ede Python environment. Their scope is receipt structure, root gate, allowlist, sanitization and no execution; there is **no current root runtime readback**.

**Gate:** this is a safe diagnostic, not a fix to READY policy. Once the signed reviewed diagnostic helper is merged and its SHA256 is verified through immutable Git object, run it **once** under authorized root via user terminal. Read output directly using SentinelX `sentinel_read`. Identify first non-PASS among Phase 7/8, canonical plan and strategy forward statuses. Do not rerun the already-consumed c4ede full BS one-cycle operator, do not trust legacy `/home` evidence, and do not claim READY without independent canonical plan identity/provenance tests.

Until root report: `S8_DISCOVERY_THROUGH_PHASE6=PASS`, `S8_LATE_PIPELINE_CAUSE=UNVERIFIED`, `S8_TERMINAL=SKIP_UPSTREAM_NOT_PASS`, `S8_CANONICAL_READY=UNVERIFIED`, `PAPER/TELEGRAM/BE/LIVE=UNCHANGED`.

## Merged root-only command and SentinelX readback

PR #1174 **MERGED** as exact `35d73ae7ed82588f4ef8b81f47fe19d6a7f59346`. Separate read-only SentinelX Git verification confirms it is `origin/main` and verifies the exact helper bytes at that commit:
- Git object: `scripts/ops/spot_v4_s8_c4ede_late_stage_postmortem_v1.py`
- SHA256: `34dd1ffaaa1b7c095e0ae8736b135f9c064883a1450c71f1d462675eac7bba96`
- Git blob SHA1: `6e5f5649175b83646633ef16f3ef6e1e4a558755`.
- Public forensic report was **ABSENT** before the root command. This is one-time evidence from the earlier c4ede run, not a new BS cycle.

Root command only (run once by the authorized human operator, not through SentinelX agent sudo):

```bash
sudo bash -lc '
set -euo pipefail
R=/home/bottrade-spot-sync
C=35d73ae7ed82588f4ef8b81f47fe19d6a7f59346
H=34dd1ffaaa1b7c095e0ae8736b135f9c064883a1450c71f1d462675eac7bba96
D=/root/.spot-s8-c4ede-late-stage-postmortem-35d73a
P="$D/postmortem.py"
OUT=/mnt/spot/ext/tmp/s8-diagnostics/S8_C4EDE_LATE_STAGE_FORENSICS_20261012.json
test ! -e "$D"
test ! -e "$OUT"
git -c safe.directory="$R" -C "$R" fetch --no-tags origin refs/heads/main
git -c safe.directory="$R" -C "$R" merge-base --is-ancestor "$C" FETCH_HEAD
install -d -o root -g root -m 0700 "$D"
git -c safe.directory="$R" -C "$R" show "$C:scripts/ops/spot_v4_s8_c4ede_late_stage_postmortem_v1.py" > "$P"
chmod 0600 "$P"
printf "%s  %s\n" "$H" "$P" | sha256sum -c -
/usr/bin/python3 -I -B "$P"
'
```

After root runs it, read `/mnt/spot/ext/tmp/s8-diagnostics/S8_C4EDE_LATE_STAGE_FORENSICS_20261012.json` directly with first-class SentinelX `sentinel_read`. Interpret `STRATEGY_FORWARD_VALIDATION_SIDECAR`, `CANONICAL_BS_PLAN_READY_SIDECAR`, `FINAL_TARGET_EXIT_PLAN_SIDECAR`, parent thesis/lane timing and terminal stage independently; the existence of prior canonical `latest.json` alone is not proof of current READY.

The reader must not use `sudo:true` with SentinelX (explicitly refused), widen its read paths, change permissions, execute another BS scanner, overwrite consumed cycle receipts, or change PAPER/BE/LIVE. On any failed root export, document the blocker; do not retry with the same one-use directory without inspection.
