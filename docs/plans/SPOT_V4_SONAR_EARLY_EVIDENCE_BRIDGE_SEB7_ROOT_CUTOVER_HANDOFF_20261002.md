# SPOT V4 — SEB-7 ROOT CUTOVER HANDOFF — 2026-10-02

Status: **PREDEPLOY PASS / ROOT CUTOVER REQUIRED / NO RUNTIME CHANGE YET**

## Exact deployment identity — retry V2

```text
INITIAL_DEPLOY_PR=#588
INITIAL_DEPLOY_SHA=dd4fbc3c438d3fd35e7dded28f3e6a4b7a6d3947
INITIAL_ATTEMPT=ROLLED_BACK_SAFE

RETRY_FIX_PR=#590
DEPLOY_SHA=8d5dffa1a93d0661388916586848bacbba306d40
CUTOVER_SCRIPT=deploy/seb7_early_evidence_bridge_v1/cutover.sh
```

The retry exact SHA is merged and includes the corrected HTTP authority
acceptance contract.

## Detached exact-SHA validation — retry V2

A detached worktree at the retry exact merged SHA passed:

```text
DETACHED_HEAD=8d5dffa1a93d0661388916586848bacbba306d40
DETACHED_BRANCH=<empty>

DETACHED_CORE=40/40 PASS
DETACHED_UI_SEB7=24/24 PASS
TOTAL TARGETED=64/64 PASS

CUTOVER_SCRIPT_PROVENANCE=PASS
CORE_STAGE_PARITY=6/6 PASS
WEB_STAGE_PARITY=21/21 PASS
PRESENTATION_READ_ONLY_PREFLIGHT=PASS
SEB7_V2_PRECUTOVER=PASS
```

## Runtime source preflight

Using the production Git source repository at:

```text
/home/bottrade-spot-sync
```

the exact merged object is already available and `origin/main` points to the
deploy SHA at preflight time.

Read-only staging from the exact Git object passed:

```text
CUTOVER_SCRIPT_EXACT_BLOB=PASS
CORE_STAGE_PARITY=6/6 PASS
WEB_STAGE_PARITY=21/21 PASS
PRESENTATION_READ_ONLY_PREFLIGHT=PASS
```

No runtime path was modified by this preflight.

## Why automated cutover stopped

SentinelX has no sudo permission for this cutover.

Current allowed sudo commands are limited to SentinelX agent maintenance /
safe-edit functions and do not include:

```text
systemctl restart fresh-rotation-web.service
```

The controlled SEB-7 cutover requires root because:

```text
/home/coin_screener_v4_0_0_rc1_1/app
/home/coin_screener_v4_0_0_rc1_1/presentation/releases
```

are root-owned and the presentation service must be restarted after atomic
symlink cutover.

No partial runtime deployment was attempted.

## Operator command — retry V2

**Do not rerun the superseded `dd4fbc3c...` command.**

Run exactly:

```bash
sudo bash /mnt/spot/ext/tmp/seb7-detached-8d5dffa1a93d0661388916586848bacbba306d40/deploy/seb7_early_evidence_bridge_v1/cutover.sh 8d5dffa1a93d0661388916586848bacbba306d40
```

The script verifies its own blob against the supplied retry exact Git SHA
before any runtime mutation. The retry creates a new production forward
activation watermark; the rolled-back `22:52:01Z` watermark is not reused.

## Cutover behavior

The script:

```text
1. verifies exact SHA + cutover-script provenance;
2. verifies Unified BS / PAPER / web safety state;
3. stages exact Git blobs;
4. verifies core 6/6 + web full-tree stage parity;
5. performs compile/read-only preflight;
6. backs up existing runtime core files;
7. deploys six research-only runtime files;
8. verifies exact runtime hash parity;
9. runs the first production Early Evidence research cycle;
10. creates the real immutable SEB-6 activation watermark;
11. validates no historical backfill;
12. builds immutable presentation/releases/<SHA>;
13. atomically switches presentation/current;
14. restarts only fresh-rotation-web.service;
15. performs HTTP/authority acceptance;
16. verifies BS/PAPER timers and BE disabled state;
17. writes deployment receipt + rollback script.
```

If any post-cutover gate fails, automatic rollback restores the prior core
runtime files and prior presentation release.

## Safety boundary

```text
BS_AUTHORITY_CHANGE=NO
READY_CHANGE=NO
PAPER_CHANGE=NO
TELEGRAM_CHANGE=NO
BE_CHANGE=NO
LIVE_ORDER_CHANGE=NO
NEW_SCHEDULER=NO
THRESHOLD_CHANGE=NO
ANTI_CHASE_CHANGE=NO
```

Only `fresh-rotation-web.service` is allowed to restart.

## Binance documentation check

Before the deployment phase, the official Binance Spot API changelog was
rechecked. The latest production changelog remains dated 2026-09-18 and concerns
SBE/FIX lifecycle retirement notices. SEB-7 introduces no Binance API contract
change.

## Next action after operator command

Do not change source or thresholds.

The next session must first read the generated receipt under:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_SEB7_EARLY_EVIDENCE-dd4fbc3c-*/
deploy.receipt.txt
```

Then verify:

```text
FINAL_STATUS=PASS_SEB7_EARLY_EVIDENCE_EXACT_SHA_CUTOVER
real FORWARD_ACTIVATION_WATERMARK
core runtime parity 6/6
web release parity
presentation/current exact SHA
natural scheduler continuation
BS/PAPER timers active
BE timers enabled=0
READY/PAPER/Telegram/BE/LIVE mutation=NO
```

Only after those checks should SEB-7 be marked fully complete and final
post-deploy Git closeout be written.


---

## SEB-7 retry V2 — HTTP acceptance harness correction — 2026-10-02

The first exact-SHA cutover attempt at:

```text
dd4fbc3c438d3fd35e7dded28f3e6a4b7a6d3947
```

reached the HTTP acceptance stage and then rolled back automatically.

The failure was caused by a **deployment-harness assertion**, not by trading or
presentation authority.

Failed assertion:

```python
assert row.get("entry_now") is False
```

The bounded `early_evidence_candidates` contract intentionally does not define
an `entry_now` field. Its authority boundary is expressed by:

```text
attention_only=true
decision_authority=NONE
execution_effect=NONE
automatic_promotion=false
ready_mutation=false
paper_mutation=false
telegram_mutation=false
be_mutation=false
live_order_change=false
```

The V2 cutover therefore requires:

```python
row.get("entry_now") is not True
```

plus every explicit authority/mutation guard above.

The first attempt had already passed:

```text
CORE_RUNTIME_PARITY=6/6
EARLY_BRIDGE_RUNTIME_ACCEPTANCE=PASS
WEB_RELEASE_PARITY=21/21
```

before the over-strict assertion failed.

Auto-rollback then restored:

```text
presentation/current=ea7b9ac8ca5d72b388da02e4e57555b2954210a1
Early Evidence core=ABSENT
Forward validator core=ABSENT
Early Evidence state=ABSENT
Forward state=ABSENT
BS timer=active
PAPER timer=active
web service=active
```

Therefore the failed attempt's temporary production watermark:

```text
2026-10-01T22:52:01.846050Z
```

is **invalidated by rollback and must not be reused**.

The retry must create a new immutable activation watermark.

Regression added:

```text
tests/test_spot_v4_seb7_cutover_contract_v2.py
```

Pre-merge V2 validation:

```text
UI / SEB-7 = 24 / 24 PASS
Core       = 40 / 40 PASS
TOTAL      = 64 / 64 PASS
bash syntax = PASS
git diff --check = PASS
```
