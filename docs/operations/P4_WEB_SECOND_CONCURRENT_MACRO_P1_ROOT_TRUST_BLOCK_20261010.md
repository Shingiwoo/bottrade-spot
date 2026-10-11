# P4 / Macro P1 — Second Concurrent Web Cutover Blocks Root Hardening (2026-10-10)

**Gate:** `STOP_UNEXPECTED_PRODUCTION_TARGET / ACTIVE_MACRO_P1_SOURCE_VERIFIED / ROOT_TRUST_NOT_YET_REPAIRED / P1_P4_NOT_DEPLOYED`.

## Trigger

An authorized root operator ran the previous hash-pinned `spot-macro-432-root-trust-hardening-20261010.sh` with `--harden-existing`:

```text
/root/spot-macro-432-root-trust-hardening-20261010.sh: OK
BLOCKED_MACRO_HEALTH_TRUST_REPAIR=PRODUCTION_TARGET_CHANGED
```

This is a correct **fail-closed stop before ownership/ACL mutation**. It must **not** be bypassed by changing the expected SHA inside the old script or re-running the obsolete command.

## Independent read-only forensic (12:51–12:57 UTC)

- Previous active release: Macro Health UI `432eacbc822874536bd362760de2504bab81b926`.
- New production release: Macro P1 event-reaction `dc44f6c469858cfd9b3bde4f53fbb198f5c7beae` (symlink changed `2026-10-10T12:50:07Z`, new service PID `1226170`).
- Root deploy receipt: `/mnt/spot/ext/tmp/spot-macro-p1-deploy-20261010T125006Z.log` contains `FINAL_STATUS=PASS_MACRO_P1_EVENT_REACTION_RECONCILIATION`, pinned Git SHA `dc44f6...`; prior SHA 432, rollback backup `/mnt/spot/ext/tmp/spot-macro-p1-backup-20261010T125006Z`. Original script `/mnt/spot/ext/tmp/spot-macro-p1-event-reaction-cutover-20261010.sh`.
- Git feature adds macro event-scoped actual/reaction and post-actual BTC-path review. Compared with 432 Web closure, **53 expected source files remain**, with exactly three new modified Web files: `spot_v4_web/app.py`, `static/app.js`, `static/index.html`; additionally there is one `__pycache__/app.cpython-314.pyc` created by root compilation. Compared with trusted root-owned R03, expected delta = four files including the existing Macro Health `static/app.css`.
- Hash-pinned macro P1 **staged artifacts match active bytes**: app.py `2163e0c1e0a38649b05a72e3876ffc4b0c976878255375ec91eca3ecd88e9b3e`, app.js `3d823d83838b55f181b38a2ab41e52edb39bcd043f7d3fbb1167c36a314a20a9`, index.html `4f43c43100d9309827d7535579a380c3eac07ebf597f61a1fde585c4e4909d6e`. Macro P1 backend `current_macro_context_v1.py` hash also matches its staged Git patch artifact `69378d1592dec0b94fd1067f0ef045c0eaf78287898f5bd10afe0f3d9723b0e7`. **Direct Web file hashes do not equal the corresponding unpatched Git tree files**: deployment used a Git-versioned patch/staging process. Provenance requires these manifest/stage byte checks, not a false claim of raw Git-tree parity.
- New active release and source owned by `sentinelx:sentinelx` and contain named-user/default ACLs, while `fresh-rotation-web.service` continues running as root (no User directive). Therefore source root immutability is **FAIL** despite `/health` HTTP 200 `FRESH` and authority `NONE`.
- The release still includes inherited `R03_REVISED_SOURCE_RECEIPT.json` from the previous release; it is **stale**, not a receipt for macro P1 active source.
- Both `spot-v4-unified-bs-v1.timer` and `spot-v4-canonical-signal-dev-paper-v1.timer` observed active. This audit did not modify them or run their cycles.
- Existing draft P1/P4+Macro Health source SHA `3d9b57a30be1c9c86ed4fea2ca84902da738ba4d` **does not include new macro P1 app.py/backend/UI additions**, so it is **SUPERSEDED AS DEPLOY TARGET**. Old R03/432 root-stage commands also invalid for currently active release. No P1/P4 stage or cutover was executed.

## Root repair preparation (NOT EXECUTED)

A new, exact current-release **hardening-only** script is staged at:

```text
/mnt/spot/ext/tmp/spot-macro-dc44-root-trust-hardening-20261010.sh
SHA256 73856a2f5261013ba44b0486f35da68d4b54494d8240ab206d551e8a818b77dd
```

The script verifies the current symlink exactly `dc44f6...`, two existing macro deployment locks, active root Web process PID and service, trusted R03 file baseline (53 source files), exactly four pinned source differences from R03, and one pinned bytecode file. Only then does it `chown root:root` and remove extended/default ACLs on **that one active release**, rechecks source hashes and root trust, and verifies the Web PID stays the same and health remains FRESH. It does **not** modify the macro backend, modify the symlink, restart services, deploy the P1/P4 UI, or submit trades. Manual authorized sudo is required. Script has been checked with `bash -n` and ACL command behavior on non-production test directories.

**Critical coordination:** stop/pause *all other Web root cutover sessions* before any root hardening. A different deployment may occur despite the two known locks; any unexpected target change must block, not be overridden. If current target changes again, start a fresh read-only forensic instead of using a dynamic/current-target hardening script.

## Next release work (NOT IN THIS SESSION)

1. Operator confirms no concurrent Web deployments and executes verified hardening on `dc44f6...`, returns exact receipt.
2. Independent read-only attestation of post-hardening 53-file+bytecode hash parity, root ownership/ACL, unchanged Web PID, health and current symlink.
3. Merge exact macro P1 Web app/backend changes with P1/P4 UI **from current Git source** and new manifest; new exact source SHA, new baseline `dc44...`, new scoped QA, new root staging script. Avoid altering macro parser/BS producers as part of P1/P4 UI.
4. Only then consider separately authorized, rollback-ready Web cutover. Frozen S7 remains unwaived; no implied permission to change READY/PAPER/BE/LIVE.

```text
CURRENT_PROD=dc44f6c469858cfd9b3bde4f53fbb198f5c7beae
CURRENT_PROD_OWNER=sentinelx:sentinelx
WEB_HEALTH=FRESH
MACRO_P1_DEPLOY_RECEIPT=PASS
CURRENT_SOURCE_HASHES_MATCH_STAGING=YES
ROOT_TRUST_HARDENING_EXECUTED=NO
P1_P4_ROOT_STAGING_EXECUTED=NO
P1_P4_PRODUCTION_CUTOVER=NO
```
