# P1/P4 exact SHA staging BLOCKED after concurrent Macro Health Web cutover — 2026-10-10

**Current verdict:** `BLOCKED_P4_ROOT_STAGE=UNEXPECTED_PRODUCTION_RELEASE`; **P1/P4 root staging and cutover were NOT executed**. Script integrity validation PASS, but its pinned baseline is no longer the active production release. Do not rerun the previous P1/P4 root-stage or production-deploy scripts.

## Timestamped read-only observations

At `2026-10-10T12:29:43Z`, final combined UI source `bf16816b4c8df8f9f28926bfd076895eac61bb6b` had completed scoped QA 319/319 pytest + final-source browser 4/4 homepage + 28/28 history + 4/4 Step/OPEN; the production symlink still resolved to trusted root-owned R03 `795a8f571ffe66ce267432ee8cd6cab103c1815b`. At `2026-10-10T12:32:02Z`, the symlink pointed instead to `432eacbc822874536bd362760de2504bab81b926`, created via a different concurrent change.

Root operator ran exactly the hash-pinned P1/P4 stage command; SHA256 check returned OK, but the script aborted before making a release because `presentation/current` differed from pinned R03. New `bf16816...` root release was still absent, no Web service restart from this failed staging command, and no P1/P4 production cutover.

## Independent concurrent deployment identified

- Root log `/mnt/spot/ext/tmp/macro-health-ui-deploy-432eacbc8228-20261010T123006Z.log` records `FINAL_STATUS=PASS_MACRO_HEALTH_UI_V1`, exact Git commit `432eacbc822874536bd362760de2504bab81b926`, previous R03 `795a8f...` and new release `432eac...`. Git feature `0d070b17fba694d799c760e800b236705827db28` added macro partial-evidence / freshness / missing-countdown logic; `432eac...` is a later Git cutover/script fix. Its active Web release differs from R03 in exactly THREE static files: `static/app.js`, `static/app.css`, `static/index.html`. Remaining Web files, including app.py and Candidate Workspace, match R03 bytes.
- `presentation/current` changed at around `2026-10-10T12:30:09Z`; `fresh-rotation-web.service` is still active (observed PID 1216722), and `/health` returned HTTP 200 with `FRESH`, `decision_authority=NONE`.
- **Independent security gate FAILED:** active new release directory and every Web file are owned by `sentinelx:sentinelx`, not `root:root`, while `fresh-rotation-web.service` runs with empty User/Group (root). The current release includes an ACL granting the `sentinelx` account directory ownership/write ability. Even if its current bytes match Git, this means production code is not root-controlled/immutable. Health status alone cannot waive it. The R03 root-owned release remains present as a distinct release and unchanged.
- The new cutover script copied the source stage with `cp -a` and moved it under `presentation/releases` without root ownership normalization. This is the observed source of the ownership regression. The macro release copied a prior `R03_REVISED_SOURCE_RECEIPT.json`, so that file is not valid evidence that the current three changed assets came from R03.
- User has not authorized wiping the macro change. Automatic rollback to R03 would remove the new Macro Health UI. Do not roll back/force staging as a workaround.

## Corrective decision and explicit gates

1. **Stop overlapping root releases** and coordinate Web-only deployment ownership. The failed P1/P4 script did the correct thing by stopping.
2. Independently verify the active Macro Health release against its pinned Git source and R03 base; restore **root ownership and remove named-user/default ACLs** on the already-active `432eac...` release using a reviewed privileged operator action **without changing the symlink or restarting the service**, provided current symlink and 53-file closure still match the inspected evidence. Avoid any unapproved mutable-root code or best-effort deployment.
3. The original P1/P4 code `bf16816...` and stage helper pinned to R03 are now **SUPERSEDED AS PRODUCTION TARGETS**. Merge forward the independently deployed Macro Health three-asset changes into the existing P1/P4 Web UI branch, preserving both sets of behavior and not silently downgrading Macro Health.
4. Re-run all relevant Macro Health-specific tests and broad P1/P4 tests, browser desktop/tablet/mobile, source hash closure, cache parity, trust boundaries; generate a **NEW exact Git source SHA** and **NEW fail-closed stage script with baseline `432eac...`** (and post-hardening root trust proof).
5. Only after root staging of merged source and independent final checks may an explicit **Web-only** cutover with pinned rollback be considered. S7 remains frozen/unwaived; BS/Sonar producer/READY/PAPER/BE/LIVE remain untouched.

```text
P4_OLD_STAGE_SCRIPT_SHA256=8839bee51816173ff82c316b48532dc360e8cdff8c8f5c7c4eee4cf160b96d
P4_OLD_EXACT_SOURCE=bf16816b4c8df8f9f28926bfd076895eac61bb6b
P4_OLD_STAGE_RESULT=BLOCKED_NO_MUTATION
MACRO_CONCURRENT_SOURCE_GIT_SHA=432eacbc822874536bd362760de2504bab81b926
MACRO_DEPLOY_RECEIPT=PASS_MACRO_HEALTH_UI_V1
MACRO_RELEASE_SOURCE_OWNERSHIP=FAIL_NOT_ROOT_OWNED
CURRENT_WEB_HEALTH=FRESH_NOT_TRUST_ATTESTATION
PRODUCTION_UI_P1_P4_DEPLOYED=NO
NEXT_ACTION=COORDINATE_ROOT_TRUST_REPAIR_AND_MERGE_MACRO
```

## Session outcome after incident: source-only Macro Health + P1/P4 integration

The P1/P4 UI branch was updated non-production after this incident with the exact Macro Health **presentation-only functions** from Git feature commit `0d070b17fba694d799c760e800b236705827db28`. Macro-specific `macroPresentationContext`, `macroFreshnessText`, and `renderWindowContext` were compared byte-for-byte with the Git macro source, not from a mutable live runtime file. Retained the original P1/P4 panel/card/Workspace/Step/OPEN behavior; no BS, BE, producer, READY, PAPER or LIVE mutation.

**NEW exact merged UI source SHA:** `3d9b57a30be1c9c86ed4fea2ca84902da738ba4d`. This supersedes earlier `bf16816...` and `0171365...` source SHA for future staging. Relevant broad Web regression **321/321 PASS**. Browser staging on this source: Macro Health partial/valid/empty-next-event/null-countdown negative cases PASS; P1 Homepage **4/4** viewport; P4 S2 compact history **28/28**; P4 S3 Step/OPEN **4/4**. Browser script receipts stored at `/mnt/spot/ext/tmp/spot-p4-macro-merge-20261010/`. The 53 Web source closure still differs from now-active Macro Health Git `432eac...` in exactly six static files, with no Web Python backend delta.

New operator staging script `scripts/ops/p4_s3_stage_exact_root_release.sh` is pinned to **NEW source `3d9b57a...` and active baseline `432eac...`**, hashes the six changed Web assets, enforces exact 53-file closure and root ownership, and refuses to stage if the active base is not root-owned or retains SentinelX ACLs. It only creates the new root release; no symlink modification or service restart. Script SHA256 `9b10f74fdb5ac884feaf4c9e17eff22843a1415a049ce94b7fcf21a4256e7275`.

**As of 2026-10-10T12:47:17Z, active Macro Health `432eac...` still owned `sentinelx:sentinelx`; `/health` was FRESH. Operator root trust hardening has NOT yet been confirmed.** A guard-checked, SHA-256-pinned operator-only ownership/ACL hardening procedure is prepared at `/mnt/spot/ext/tmp/spot-macro-432-root-trust-hardening-20261010.sh` (SHA256 `500537dc4258db429d789e7b0c67222f5f3b1dd7030b4f67c182e7f8f01345d5`). This hardens existing Macro Health release **in place with no cutover/restart**; it must be executed by authorized root operator and output independently audited before staging merged source. Do not assume it already ran.

**Current gate:** `PASS_SOURCE_MERGE_AND_QA / BLOCKED_PRODUCTION_TRUST_NOT_ROOT / NO_UI_CUTOVER`. All old staging/deployment commands pinned to R03 or `bf16816...` remain obsolete. Only after root trust hardening PASS and operator review may the new exact-source root stage and its own separately approved cutover be prepared.

**Superseded by second concurrent production cutover (Macro P1 dc44):** see `docs/operations/P4_WEB_SECOND_CONCURRENT_MACRO_P1_ROOT_TRUST_BLOCK_20261010.md`; do not use 432-only hardening or 3d9-only staging against dc44 production.
