# P8-WEB-R03 — Trusted Web Runtime / Release Preparation

**Date:** 2026-10-10 · **scope:** WEB_OBSERVATION_ONLY · **state:** ROOT_PREP_SCRIPT_STAGED / ROOT_EXECUTION_PENDING / NO_CUTOVER

Source: [PR #1063](https://github.com/Shingiwoo/bottrade-spot/pull/1063) (Draft). This is **not** P6/S8, S7, BS, Sonar decision, READY, PAPER, BE, LIVE or Telegram deployment. The S7 strict-source failure remains a separate frozen trading blocker.

## Exact source and R02 evidence preserved

- Reviewed P4 Web source commit: `8e553e033dcb0517f5e972d06f08b60e27e37ccf`.
- Reviewed Web release reference: `193178f394036911d61d45efb8ad2b256afa468c`. The comparison `8e553e0..193178f` contained **three docs-only commits**, no Web source differences. Later R03 documentation/script commits do **not** modify those reviewed Web files.
- Existing immutable R02 archive: `/mnt/spot/ext/tmp/spot-p8-web-r02-20261010/web_only_8e553e033dcb.tar`, SHA-256 `c768ef3f8caff60a8add3e04e63647da612b6ee9806d308573d9fe187be415bc`.
- Full archive contains exactly **53 Web files**; compare against existing release excluding `__pycache__` gives **53/53 paths equal** and **exactly 8 changed Web paths** matching the R02 receipt hashes (the source delta plus transitive Web import closure, not 8 files blindly copied).
- R02 `14/14` source history tests, `9/9` read-only real-journal API checks and previous P4-S03 `36/36` browser combinations. Production as observed: `/candidate` = 200, `/api/v2/candidate-workspace/MAGICUSDT/history` = 404. Do not claim R03 staging/browser/prod PASS from these earlier checks.

## Root-run service trust defect reconfirmed

`systemctl show fresh-rotation-web.service` showed **active, User=empty (root)**, running `/home/market-intelligence-research/fresh-rotation-ui-venv/bin/python` with `spot_v4_web.app:app` on `127.0.0.1:8877`.

That venv's `pyvenv.cfg` is `sentinelx:sentinelx` mode 674, `lib/python3.14/site-packages` is `sentinelx:sentinelx` mode 775. Python is 3.14.4. This is not a trusted interpreter/library chain for a root process. **Do not chmod/chown or update that active shared venv**.

Effective unit has original service fragment and four drop-ins: `90-canonical-presentation`, `95-custom-signal-write`, `96-account-performance-v2`, `97-focused-position-write`; preserve all existing Web environment and write-path semantics on later cutover. Production `presentation/current` currently resolves to the root-owned rollback release `b6d970054fa7012ebe23d7b2bb9a1a2232fb5277`.

## R03 prepare-only implementation

Audited source in this PR: `scripts/ops/p8_web_r03_prepare_trusted_web_only.sh`; matching staged copy on VPS:

`/mnt/spot/ext/tmp/p8-web-r03-trusted-prep-193178f.sh`

Staged script SHA-256: `94c97c0e1f580d4b6b59f44a10f71c64e890bad00b6908b9b00f930931cd1f91`.

Script is `bash -n` validated; **it has not been executed as root**. It:
1. Checks old live release and archive exact SHA; fails closed if release changed or staging already exists.
2. Validates all 53 Web files and independently verifies exactly 8 content changes and their R02 hashes; rejects archive symlinks, special files, path traversal, missing or added Web files.
3. Builds a separate root-owned, pinned Python 3.14 Web virtualenv using wheel-only installs and the observed compatible 20-package version inventory. Checks `pip check`, installed version parity, Web import, and owner/mode of all staged paths.
4. Promotes **only unused release/venv staging directories**, with receipt `WEB_R03_PREP_RECEIPT.json`. It does **not** move `presentation/current`, alter systemd, restart Web, change existing Python venv, modify any trading process, or access LIVE orders.

Root staging paths *after successful manual bootstrap*:

- `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/193178f394036911d61d45efb8ad2b256afa468c`
- `/home/coin_screener_v4_0_0_rc1_1/presentation/trusted-web-venvs/193178f394036911d61d45efb8ad2b256afa468c`

### Operator-only bootstrap (not yet executed)

Run this only after reviewing the staged/Git script. It copies the writable staging script to a root-only path **before** hash verification and execution:

```bash
sudo sh -c 'install -o root -g root -m 0700 /mnt/spot/ext/tmp/p8-web-r03-trusted-prep-193178f.sh /root/p8-web-r03-trusted-prep-193178f.sh && echo "94c97c0e1f580d4b6b59f44a10f71c64e890bad00b6908b9b00f930931cd1f91  /root/p8-web-r03-trusted-prep-193178f.sh" | sha256sum -c - && bash /root/p8-web-r03-trusted-prep-193178f.sh'
```

A successful preparation reports `FINAL_STATUS=PASS_R03_ROOT_STAGED_NO_CUTOVER`. Failure means no cutover; inspect before retrying. This command needs package-index access to download wheel-only, exact-version dependencies. External dependency integrity/vulnerability review and isolated staging performance QA remain explicit acceptance tasks, not implied PASS by ownership checks.

## Remaining gated tasks (do NOT shortcut)

1. Operator executes privileged prep; independently verify root-owned Python, installed package provenance/hashes and staged Web source/venv, check no root-run import from nonroot-writable paths.
2. Standalone staging API + **all 9 actual source symbols** (MAGIC/KAIA/BAT/ZK/RLC/PIXEL/C98/ALT/LUMIA), browser at 1440/1200/768/390, negative filters and pagination, manual reanalysis, console/network GET-only, freshness and resource impact.
3. Explicit rollback drill/manifest/checksum and compatibility review of the four current unit drop-ins. Web service current release must remain unchanged until final cutover.
4. Require **separate operator approval for the exact deploy SHA, proposed systemd drop-in and rollback**. Only then may Web-only service cutover/restart and production verification occur. PR stays Draft; do not merge or run paid Actions.
5. P6/S8 #988 remains separate: S8-2 root-owned release/dependencies, then G3 continuity and S8-4 PAPER acceptance; **do not activate** `SPOT_V4_S8_TRUSTED_CODE_ROOT` during Web work.

## R03 current verdict

```text
R03_WEB_SOURCE_CLOSURE=53_FILES_8_CHANGED_VERIFIED
R03_ROOT_SERVICE_TRUST=CURRENTLY_BLOCKED
R03_PREP_SCRIPT_STAGED=YES
R03_PREP_SCRIPT_BASH_SYNTAX=PASS
R03_TRUSTED_VENV_INSTALLED=NO
R03_STAGING_QA=NOT_RUN
R03_WEB_CUTOVER=NO
R03_OPERATOR_DEPLOY_APPROVAL=PENDING
TRADING_MUTATION=NONE
S7_WAIVER=NO
```

**Change record:** CHANGE_ID `SPOT_V4_P8_WEB_R03_ROOT_TRUST_PREP_20261010`; OWNER `EXISTING_WEB_PRESENTATION`; TYPE `DEPLOYMENT_PREPARATION_ONLY`; CANONICAL_BEHAVIOR_CHANGE `NO`; OUTPUT_CONTRACT `UNCHANGED`; ROLLBACK `b6d9700...`; DEPLOY_SHA `NONE`; RUNTIME_PARITY `NOT_CLAIMED`; DOCUMENTATION_UPDATED `YES_BRANCH_ONLY`.
