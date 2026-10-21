# L0/S8 WATCH v1.1 — Root-gated final-path VENV-only operator

Date: 2026-10-21 Asia/Jakarta. Result: **SOURCE CODE IMPLEMENTED, PREFLIGHT HOLD, NO INSTALL**.

## Background and verified inputs

The active original Unified BS WATCH writer is still schema 1.0.0 from immutable ae933d84a15888a24151c02f83310042b1e15a3d, with the Bottrade Web port 8877 native reader v1.0 only. Webanalisa.service 8866 remains disabled. Prior source-only WATCH v1.1 overlay comprised just 21 local Python imported files, changing only the new WATCH builder; the overlay is NOT a complete runnable application release. Prior plan PR #1401 generated a new candidate release ID b6834f67acda092a53fa57bb9180762a8ad8f3fa and pinned 18 real offline wheel SHA256 hashes with 4360 internal RECORD checks. A subsequent PEP508 gate PR #1405 confirmed all 13 default dependencies active for Python 3.14.4/Linux/x86_64 were resolved among those 18 wheels. None grants production authorization.

Exact frozen initial plan SHA256 9826991850c5d9943b5253b3cc5d74139dfb5f2596ab1d9a2e163e8cd6076367 and 18 hashed requirement lock SHA256 23349bddfed5ded94158d7887417f47ecd2dc43a5fd9f81c9f46c689bd3ff921. Base root-owned /usr/bin/python3.14 SHA256 52e0a13e60a981d8c4b6478be2ba5176f69da07948a056bf49cf6f077e30cb41. New WATCH v1.1 source SHA256 23612687888b6337fcb365c793fcae9e221993f30a0a5b9af9a9a99f1d791f7e.

## New operator implementation

scripts/ops/spot_v4_l0_s8_watch_v11_offline_venv_operator_v1.py provides two distinct modes:

1. Default read-only --mode preflight. Validates root-owned existing protected offline plan/18-wheel SHA bytes, base Python hash, exact new candidate ID, a separately staged root-owned FULL APP immutable source manifest, and independent root operator approval. DOES NOT write source, create venv, invoke pip or modify services.
2. Explicit --mode execute-venv-only, NOT RUN and NOT APPROVED in this session. It invokes preflight first; only after separate independent authorization creates a new venv at the final new immutable release's venv path using verified /usr/bin/python3.14 -I -m venv --copies. Uses isolated environment / no network index / local wheel only / every wheel exact --require-hashes / only binaries / no unpinned dependencies, performs pip check, checks shebangs and system-site-packages, writes VENV-only provenance (0600). On post-creation failure, quarantines only the new venv for forensic inspection. NEVER mutates original release, original WATCH receipts, bridge, systemd units, Webanalisa, signed Binance orders, READY/PAPER/BE/LIVE decisions. This is a potential future VENV-only installer, not an executable cutover.

Strict new preconditions: exactly new release /opt/bottrade-spot/releases/b6834f67acda092a53fa57bb9180762a8ad8f3fa must ALREADY exist as an independently reviewed immutable FULL app. Root-owned, nongroup/world-writable app and directories, private S8_FULL_APP_FILES.sha256.json with scope FULL_APP_SOURCE_ONLY and 2,500–6,000 SHA256-described files. Every listed source file must match and no unlisted/symlink source files are accepted. New WATCH builder must have exact reviewed v1.1 SHA. Its venv MUST NOT already exist.

A separately root-authored 0600 /etc/bottrade-spot-s8/watch-v11-venv-only-approval.json must be present, with exact new and active release IDs, full app manifest digest, frozen plan and wheel digest, scope ONLY_CREATE_NEW_VENV_NO_RUNTIME_CUTOVER, allow_create_venv_only true, allow_trading false, allow_systemd_cutover false and independent review reference. THIS APPROVAL FILE IS NOT CREATED HERE. A root-authored JSON marker is an operator gate but does not cryptographically prove independent review; therefore broader L0/S8 security acceptance and future release approval remain separate.

## Actual 2026-10-21 read-only VPS preflight

Preflight used the privately staged Git worktree source and original trusted Python executable only, and its protected output is mode 0600:

/mnt/spot/research/ops_audit_receipts/root/l0_s8_watch_v11_venv_only_operator_preflight_20261021T1135Z.json

Actual result: HOLD_NEW_FULL_SOURCE_OR_INDEPENDENT_OPERATOR_APPROVAL, return code 2; source release target absent, no approval, no venv, no pip installation. Existing active services unchanged. Fifteen hermetic unit tests PASS: legitimate isolated synthetic source + approval is preflight-only, absent/malformed approval, explicit trading/cutover denial, tampered/unlisted/symlinked source, wheel bytes and plan change, wrong Python/target, existing venv and execute attempt blocked without subprocess. The synthetic tests are not a real package installer acceptance test.

## Remaining HOLD gates and safety

This code does not stage the complete 2958-file original-sized app release. Full source independent trust/parent original writer timing, installed native/ELF dependencies, actual no-network OS isolation and credential/AF_UNIX broker permissions, independent rollback rehearsal and future Web 8877 dual-schema native read-model FIRST remain outstanding. No root approval for actual installation has been issued and this work does not create it. Production cutover of native writer v1.1 is strictly forbidden until reviewed separately. Keep Webanalisa 8866 INACTIVE/DISABLED and no trading effects. After future approved writer cutover collect natural L2 geometry status reasons for CUP_AND_HANDLE/SYMMETRICAL_PENNANT, then L3 and L4.

References: https://pip.pypa.io/en/stable/topics/secure-installs/ ; https://docs.python.org/3/library/venv.html

Terminal: L0/S8 EXECUTABLE HOLD, L2 NATURAL EVIDENCE PARTIAL, NO ACTIVE CHANGE.


## 2026-10-21 — Complete SOURCE SNAPSHOT now ready in private staging, still NOT an executable release

A new independently hashed 2,958-file original-preserving WATCH v1.1 FULL APP source-only snapshot has been created outside /opt, with only one changed native WATCH builder, and a protected 0600 source manifest (SHA 30137c769fdc34a525c9aa67f8fa1c74f6a22b94897cc395d624e9f3cb60e6d0). This closes the private source completeness checkpoint, but NOT the requirement for an independently admitted full application RELEASE at the planned final /opt path. Operator preflight remains HOLD, no root VENV-only approval, pip, venv or cutover. See docs/operations/SPOT_V4_L0_S8_WATCH_V11_COMPLETE_INERT_APP_SOURCE_SNAPSHOT_20261021.md.


## 2026-10-21 — Follow-up source admission preflight (NO promotion)

Independent root-only source admission preflight PASSes exact full 2,958/2,958 source and 2,957 unchanged file hashes; original source and snapshot unchanged. New source-only atomically publishable operator has 19 synthetic tests PASS but NO separately scoped root approval is present; real stage-source-only was NOT called and no /opt release exists. See docs/operations/SPOT_V4_L0_S8_WATCH_V11_INERT_FULL_APP_RELEASE_ADMISSION_20261021.md.


## 2026-10-21 — Additional read-only L0/S8 preapproval rollback gate

New read-only original VPS inventory verifies 2958 source files, five systemd units and original native writer/bridge/Web reader/ledger/venv hash state. 16 synthetic tests PASS. Current original Unified BS is root with direct network, and neither service nor growing v1.0 ledger rollback has been rehearsed: explicit OS/TRUST/ROLLBACK HOLD, no automatic source approval, /opt stage or VENV. See docs/operations/SPOT_V4_L0_S8_WATCH_V11_PREAPPROVAL_OS_AND_ROLLBACK_INVENTORY_20261021.md.
