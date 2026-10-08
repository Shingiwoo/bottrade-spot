# SPOT V4 Sonar Canonical Generation Bridge — S8 Cutover Checkpoint

**Date:** 2026-10-08  
**PR:** #942 — merged  
**Reviewed PR head:** `a7191edfe3f488a561d53458fe0e3698a735f4a4`  
**Merge SHA:** `0e964f822a0e43780b243b5b06d51778a0139f5d`  
**Runtime deployment:** NOT YET COMPLETE

## Predeploy evidence

Exact merge-SHA regression was rerun before cutover:

~~~text
affected S2-S6        = 192 PASS
broad cross-contract  = 69 PASS
Telegram BF style     = 10 PASS
Signal Dev manual     = 24 PASS
total                 = 295 PASS / 0 FAIL
new dependency install = NO
~~~

Runtime safety boundary before cutover:

~~~text
Unified BS timer              = active
Signal Dev PAPER timer        = active
BE EXECUTION_ENV              = demo
SPOT_LIVE_ENABLED             = false
FUTURES_LIVE_ENABLED          = false
BLOCK_SPOT_LIVE_ORDER         = true
BLOCK_FUTURES_LIVE_ORDER      = true
PrivateNetwork                = yes
RestrictAddressFamilies       = AF_UNIX
~~~

## First cutover attempt

The first root cutover attempt correctly failed closed before any runtime
overlay because `origin/main` advanced after PR #942 was merged.

Observed:

~~~text
DEPLOY_SHA  = 0e964f822a0e43780b243b5b06d51778a0139f5d
REMOTE_MAIN = b2188051eb50a0dccb12a764954abcf79de158ac
FINAL_STATUS = FAIL_S8_AUTO_ROLLED_BACK
~~~

Post-abort verification:

~~~text
Unified BS timer       = active
Signal Dev PAPER timer = active
SOURCE_GIT_SHA          = unchanged legacy value
Sonar bridge state root = absent
runtime overlay         = NO
~~~

Therefore the abort did not partially activate PR #942.

## Main advancement analysis

The two commits after the PR #942 merge modify only:

~~~text
CHANGELOG.md
Capital Rotation / Major Mover documentation
DATA_CONTRACTS.md
spot_v4_major_mover_context_v1.py
test_spot_v4_major_mover_context_v1.py
~~~

None of the ten PR #942 runtime cutover components changed.

Git blob comparison between the PR #942 merge SHA and current main:

~~~text
target component parity = 10 / 10 identical
~~~

Current-main integration regression was also rerun:

~~~text
295 PASS / 0 FAIL
~~~

## Corrected cutover guard

The original cutover guard required:

~~~text
origin/main == DEPLOY_SHA
~~~

That condition was stricter than necessary for an immutable reviewed merge
commit and caused the safe abort when unrelated main commits landed.

The corrected guard keeps `DEPLOY_SHA` fixed at the reviewed PR #942 merge
SHA and requires:

~~~text
merge SHA is an ancestor of current origin/main
AND
every runtime target blob at current main
    == the same target blob at DEPLOY_SHA
~~~

Acceptance:

~~~text
CURRENT_MAIN_TARGET_COMPONENT_PARITY = 10/10 PASS
~~~

If any target component changes in later main, the cutover fails closed.

This preserves exact-SHA Git-first provenance while allowing unrelated
documentation or non-target components to advance independently.

## Cutover script

Prepared on the control plane:

~~~text
/mnt/spot/ext/tmp/spot_v4_sonar_bridge_s8_cutover_0e964f82.sh
~~~

The script:

1. verifies exact reviewed merge SHA provenance;
2. verifies current-main target-component compatibility;
3. stages exact Git blobs;
4. checks PAPER/LIVE safety boundary;
5. backs up active source/state;
6. quiesces Unified BS and Signal Dev PAPER timers;
7. atomically overlays the ten exact-SHA runtime files;
8. compiles and verifies runtime component hashes;
9. runs controlled natural Unified BS / Signal Dev cycles;
10. validates duplicate, retroactive, lifecycle and LIVE-order invariants;
11. restores schedulers;
12. writes a deployment receipt.

Root is intentionally required because systemd quiesce/restart is part of the
cutover safety contract.

## Current status

~~~text
PR942_MERGED                         = YES
MERGE_SHA                            = 0e964f822a0e43780b243b5b06d51778a0139f5d
EXACT_SHA_PREDEPLOY_REGRESSION       = 295_PASS_0_FAIL
CURRENT_MAIN_COMPAT_REGRESSION       = 295_PASS_0_FAIL
TARGET_COMPONENT_PARITY              = 10/10_PASS
FIRST_CUTOVER_SAFE_ABORT             = PASS
RUNTIME_DEPLOYED                     = NO
LIVE_ORDER_CHANGE                    = NO
NEXT                                 = rerun corrected root cutover
~~~
