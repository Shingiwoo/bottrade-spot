# P8-WEB-R03 — Preflight /health Timeout Hold and Safe Retry Correction (2026-10-10)

**Incident:** Operator attempted approved Web-only controlled cutover using the former script SHA256 `2cd9c41eace901b2a3dd40e33c36cffc205fa02400b34822b70fbef18b49adac` and exact **Web application source SHA** `795a8f571ffe66ce267432ee8cd6cab103c1815b`. Command returned:

```text
/root/p8-web-r03-controlled-cutover-795a8f5.sh: OK
curl: (28) Operation timed out after 8002 milliseconds with 0 bytes received
BLOCKED_P8_R03: old health not 200
```

The failure occurred in **verify_staged preflight**, **before** any `/root` backup, symlink flip, unit override, systemctl reload/restart, or observer/job mutation. No rollback was needed.

## Independent VPS forensic findings

- `presentation/current` remained `releases/b6d970054fa7012ebe23d7b2bb9a1a2232fb5277`.
- `fresh-rotation-web.service` remained `active`, same PID `338672`, original nontrusted ExecStart, port 8877 listening.
- No `98-p8-web-r03-trusted-runtime.conf`; no `r03_cutover_receipt.txt`; revised root-owned new release still staged.
- Separate probe at 2026-10-10T09:52:55Z: `/health` HTTP 200 in **0.00265 seconds**, `/candidate` HTTP 200 in **0.00523 seconds**, old `.../MAGICUSDT/history` HTTP 404 in **0.00316 seconds** (old baseline behavior).
- Five consecutive additional `/health` HTTP 200, ~3–7 ms. Health JSON `{"ok":true,"status":"FRESH","decision_authority":"NONE",...}`.
- **Supported cause class, not proven single-event causality:** the pre-existing `/health` is not a cheap liveness route. It calls `_snapshot_cached()`, whose `_snapshot_with_transient_retry()` may perform up to 10 attempts with 2-second sleeps on `CONSUMER_SNAPSHOT_IN_PROGRESS`. A fixed 8-second curl timeout is therefore shorter than its intended bounded transient retry window; the exact internal reason for this specific timeout was not observed (agent lacks journal access). No producer or Web source change was authorized to "fix" this.

## Bounded Web-only operational fix

Modified **only** `scripts/ops/p8_web_r03_controlled_web_only_cutover.sh` (same corresponding VPS copy `/mnt/spot/ext/tmp/p8-web-r03-controlled-cutover-795a8f5.sh`):

- Preflight probes old `/health` with a **30-second per-probe deadline**, up to **4 attempts**, requiring **2 consecutive** JSON `ok=true`, `status=FRESH` responses. HTTP 200 with `status=UPDATING` is **not** acceptable. If no two consecutive healthy responses: fail closed; no cutover.
- Static `/candidate` HTTP 200 and old history HTTP 404 checks remain mandatory with explicit 12-second bounded deadlines and no proxy.
- After Web restart, production smoke health requires JSON `FRESH` (not merely HTTP 200), with a bounded maximum of 8 attempts × 30-second max each; failures trigger existing automatic Web-only rollback.
- Exact source code SHA, rollback target, root-owned venv, security checks, four existing Web drop-ins, service boundary and all nine-coin GET assertions **unchanged**.

**Updated script SHA256:** `6b9a42ff73b88c4e132d19ae9ee1e7fe942a2896c2e9fa69f9576092f89270a3` (the operator's pre-existing `/root` copy is **outdated**; replace from staged file only after checking this new hash). The root command MUST use the new hash; never reuse former hash as authorization.

## Verification after correction

- `bash -n` PASS.
- Actual connected VPS `--preflight` **PASS** (unprivileged, zero mutation), with output:

```text
PREFLIGHT_HEALTH_FRESH 1 1.841
PREFLIGHT_HEALTH_FRESH 2 0.004
PASS_OLD_HEALTH_TWO_CONSECUTIVE_FRESH
PASS_EXACT_SHA_PREFLIGHT
FINAL_STATUS=PASS_R03_DEPLOY_PREFLIGHT_NO_CUTOVER
```

- New smoke body extracted from updated script and executed against localhost `8898` started with **exact root-owned source release 795a8f...** + trusted Python. `PASS_NEW_WEB_HEALTH_FRESH`; nine `PASS_HISTORY` across MAGIC/KAIA/BAT/ZK/RLC/PIXEL/C98/ALT/LUMIA; `PASS_PRODUCTION_WORKSPACE_RECONCILIATION`; `PASS_PRODUCTION_9_SYMBOL_HISTORY_AND_WORKSPACE_GET`. Still staging, **not production**.
- Original R03 targeted regression `17/17` PASS; browser QA `36/36` PASS; root code trust & source checks PASS. These code artifacts were not modified by this incident.

## Operator root command (not executed yet)

```bash
sudo sh -c 'install -o root -g root -m 0700 /mnt/spot/ext/tmp/p8-web-r03-controlled-cutover-795a8f5.sh /root/p8-web-r03-controlled-cutover-795a8f5.sh && echo "6b9a42ff73b88c4e132d19ae9ee1e7fe942a2896c2e9fa69f9576092f89270a3  /root/p8-web-r03-controlled-cutover-795a8f5.sh" | sha256sum -c - && bash /root/p8-web-r03-controlled-cutover-795a8f5.sh --preflight && bash /root/p8-web-r03-controlled-cutover-795a8f5.sh --deploy'
```

**Safety:** script changes only `fresh-rotation-web.service` with Web-only exact SHA; no P6/S8/S7/READY/PAPER/BE/LIVE changes. If preflight fails again, **do not blindly repeat**; hold and diagnose producer snapshot freshness and Web health. If cutover fails after mutation, script attempts automatic rollback to `b6d9700...` while keeping trusted interpreter and preserving all four previous drop-ins.

**Current verdict:**
```text
PREVIOUS_ROOT_DEPLOY_ATTEMPT=BLOCKED_PRE_CUTOVER
PRODUCTION_SOURCE=OLD_B6D9700_UNCHANGED
TIMEOUT_CAUSE=PREEXISTING_SNAPSHOT_RETRY_PLAUSIBLE_NOT_PROVEN
SAFETY_FIX=BOUND_30S_REQUIRE_TWO_FRESH_FAIL_CLOSED
NEW_SCRIPT_PREFLIGHT=PASS
NEW_SCRIPT_ROOT_SOURCE_STAGING_SMOKE=PASS
CURRENT_RELEASE_ROOT_STAGE=PASS_795A8F
NEW_DEPLOY_COMMAND=READY_NOT_EXECUTED
PR1063=DRAFT_NOT_MERGED
```
