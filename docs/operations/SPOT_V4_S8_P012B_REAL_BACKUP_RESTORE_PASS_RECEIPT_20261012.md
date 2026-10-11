# S8 P0.12B — Actual root checkpoint and isolated restore: PASS

Date: 2026-10-12 Asia/Jakarta (2026-10-11 UTC). Repo: Shingiwoo/bottrade-spot. Existing owner: Spot V4 S8 PAPER recovery.

## Operator-executed production evidence

The operator executed exact-SHA verified root-only `scripts/ops/spot_v4_s8_p012b_scoped_paper_checkpoint_restore_root_v1.py` as installed in `/root/.spot-s8-p012b/runner.py`. The source was merged via PR #1130 at exact Git SHA `3a13951063f18d2e63dd6c13df3d8dd08aec0ae8`; the file SHA256 was independently checked on the VPS against that Git commit:

`9d031b33871e47402bb14c9ce3cbe0d483cffda9c45598ee62eac20e31d2296c`.

The operator's sanitized output:

```text
/root/.spot-s8-p012b/runner.py: OK
NATURAL_DRAIN elapsed_seconds=0 limit_seconds=600
  pending_services=["spot-v4-canonical-signal-dev-paper-v1.service"]
checkpoint_bytes=1880296133
checkpoint_root=/root/.spot-s8-p012b/20261011T182931Z
failsafe_armed=true
isolated_restore_passed=true
manifest_files=2755
original_timers_restored=true
result=CHECKPOINT_AND_ISOLATED_RESTORE_PASS__S8_NO_GO
s8_cutover=false
BACKUP_RESTORE_EXIT=0
PAPER_TIMERS_ACTIVE=3/3
PAPER_TIMERS_ENABLED=3/3
```

**Verdict P0.12B scoped continuity checkpoint and bytewise isolated restore = PASS.** Exact 2,755 files / 1,880,296,133 bytes, restored from the checkpoint copy into an isolated root-owned recovery tree with per-file SHA256 and lengths verified by the runner. Those data include 18 explicit existing legacy research recovery roots (Signal Dev PAPER journals/triggers/Telegram state; READY plan; selected sonar/generation/market contexts; separate PAPER lifecycle), protected Micro Sonar latest.json and state.json, and legacy migration Telegram files according to the reviewed script's hard-coded allowlist. Historical Sonar `.tmp` files remain in the source location and were intentionally omitted from the checkpoint; there was no deletion or quarantine.

**Evidence boundary:** this is an operator-supplied success receipt, not direct nonroot access to the root-private manifest. Do not expose or check in sensitive manifest, Telegram content, bot tokens, public-ID mappings, or Signal Dev journal objects. The script's `manifest.json` resides under the root-private checkpoint, and private manifest SHA256 was not provided. This receipt reports what the root transaction and its verified code attest; it does **not** claim independent disk failover, complete transitive writer coverage, logical Telegram/dedup reconciliation, or S8 acceptance.

## Post-run verification from SentinelX (read-only)

At `2026-10-11T18:31:09Z` the control-plane host `vmi3305168` had:
- `spot-v4-unified-bs-v1.timer`: **active, enabled**; associated legacy service was activating in a new natural cycle.
- `spot-v4-canonical-signal-dev-paper-v1.timer`: **active, enabled**; associated Signal Dev PAPER service was activating in a new natural cycle.
- `spot-v4-storage-housekeeping.timer`: **active, enabled**; housekeeping service last finished successfully and timer was waiting.
- Independent fail-safe `spot-s8-p012b-resume-20261011182931.timer` was **still armed** to safely idempotently re-start the original three timer triggers on its schedule. The Python driver already restored them successfully.
- The root-private checkpoint was access denied to SentinelX UID994, **as expected**. No root ACL was changed and no report contents were read.

Immutable candidate release `/opt/bottrade-spot/releases/044de338988050e0f7628f5c7be5e564e1ae98b1` remained installed but **ACTIVATED=NO** in source_provenance.txt; `/opt/bottrade-spot/current` was absent. Active legacy root systemd BS and Signal Dev units still point at the old runtime, so S8 cutover was **not** performed.

## GO / NO-GO and next action

- **PASS:** P0.12A operator root writer census (bounded diagnostic); P0.12A natural three-timer pause/resume; P0.12B **real scoped backup, per-file SHA, actual isolated restore, timer restart**.
- **NOT YET PASS:** full cron-wrapper/transitive writer attribution, logical Signal Dev Telegram public-ID/dedup and PAPER ledger reconciliation **against the restored tree**, proof the backup survives loss of the source filesystem, and fresh S8 generation-request→READY→PAPER natural end-to-end acceptance. No claim of full disk independent backup. Prior missing legacy generation-bridge directory must not be invented.
- **DO NOT REPEAT** P0.12A census, earlier generic storage sizing, or the P0.12B copy simply to make another checkpoint receipt. Next engineering session should work against existing evidence, assess exactly which last writer/authority conditions are truly relevant to **PAPER-only** S8 activation, and stage guarded acceptance/rollback against the already installed immutable S8 candidate. No Binance LIVE order transition.

```text
FINAL_STATUS=PASS_S8_P012B_REAL_SCOPED_CHECKPOINT_AND_ISOLATED_RESTORE
CHECKPOINT_FILES=2755
CHECKPOINT_BYTES=1880296133
PAPER_TIMERS_RESTORED=3_OF_3_ACTIVE_ENABLED
S8_CUTOVER=NO_GO_NOT_EXECUTED
BINANCE_LIVE_ORDER_ACTION=NO
ROOT_MANIFEST_PUBLIC_EXPOSURE=NO
```
