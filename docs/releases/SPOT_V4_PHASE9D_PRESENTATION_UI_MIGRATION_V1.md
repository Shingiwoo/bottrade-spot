# SPOT V4 — Phase 9D Presentation UI Migration V1

**Status:** IMPLEMENTED / REVIEWED / DEPLOYMENT PENDING  
**Scope:** presentation/UI consumer only  
**Canonical behavior change:** NO trading-decision change  
**Implementation branch:** `feat/spot-v4-phase9d-presentation-ui-v1`

## Purpose

Phase 9D changes the existing Fresh Rotation web surface into a read-only
presentation consumer of Unified BS and the Canonical Signal Dev / PAPER
producer. It does not create a READY owner, recompute entry, change
invalidation/targets/exit, or connect BE.

The UI now reads:

```text
Unified BS discovery output
        +
Canonical BS READY feed
        +
Canonical Signal Dev PAPER lifecycle
        ↓
SPOT_V4_CANONICAL_PRESENTATION_V1
```

The adapter is `spot_v4_web/adapter.py`. It performs projection and
consistency checks only. It has no Binance client, no admission function, no
lifecycle mutation, no Telegram send, and no exchange order path.

## Source and ownership contract

The adapter requires all of the following:

- `SPOT_V4_UNIFIED_OPPORTUNITY_V1` for discovery candidates;
- `SPOT_V4_CANONICAL_BS_PLAN_READY_V1` for canonical ownership and immutable
  plan identity;
- `SPOT_V4_CANONICAL_SIGNAL_DEV_PAPER_V1` for post-activation paper
  lifecycle state;
- `SPOT_V4_BS_FRESH_ROTATION_REFRESH_V2` with
  `source_ownership=BOTTRADE_SPOT_INTERNAL`;
- the exact Fresh Rotation snapshot path recorded by the BS refresh producer.

The adapter joins BS information by `opportunity_id`. A symbol-only join is
not accepted as a decision join. Unpromoted lane, strategy, and profile fields
remain null.

Each paper row is checked against its Canonical READY row by:

```text
signal_id + opportunity_id + generation_id + plan_hash
```

The plan hash, entry reference, structural invalidation, target ladder, exit
profile, exit plan, and target hash must match. Baseline rows before the Signal
Dev activation watermark are excluded. Duplicate IDs, pre-activation rows,
corrupt files, stale source snapshots, and inconsistent producer counts fail
closed.

## UI behavior

The live monitor keeps the existing presentation shape while changing its
source label to Unified BS / Signal Dev / PAPER. The performance page is
served at `/performance` and uses the same canonical API. It reports TP1
hits separately from realized PnL; realized PnL is shown as unavailable until
an execution consumer supplies an authoritative realized ledger.

The API exposes:

- `GET /api/latest` — canonical presentation snapshot;
- `GET /health` — read-only health and authority status;
- `GET /` — live monitor;
- `GET /performance` — canonical paper history.

Responses use `Cache-Control: no-store`. When a source is missing, stale,
corrupt, or inconsistent, the API returns HTTP 503 with empty presentation
collections. There is no static runtime snapshot fallback and no legacy
Market Intelligence Signal Dev fallback.

## Safety invariants

```text
decision_authority = NONE
execution_effect   = NONE
be_connected       = false
legacy_fallback    = false
live_order_change  = false
```

The UI remains loopback-only through the existing systemd service. The supplied
cutover script checks that Unified BS and Canonical Signal Dev timers are
active, legacy Fresh Rotation timers are inactive, and the service boundary
does not change. It records source parity, scheduler state, HTTP acceptance,
and a rollback script in the deployment receipt.

## Validation

```text
Phase 9D adapter/API tests              = 22/22 PASS
Phase 9C consumer connection tests      = 4/4 PASS
Phase 9C unified discovery tests         = 6/6 PASS
Phase 9 Signal Dev tests                = 6/6 PASS
Live VPS read-only source projection    = PASS (10 candidates, 11 READY baseline, 0 active paper)
Browser Chromium visual loop             = PENDING (browser executable unavailable in the runtime)
```

The browser limitation is an environment limitation, not a claimed UI PASS.
The source/API and JavaScript syntax checks are still required before cutover.

## Deployment

Deployment is intentionally separate from BS/BE schedulers. The root operator
runs the exact-SHA `deploy/phase9d/cutover.sh` after the PR is merged or after
the reviewed branch commit is available in the VPS worktree. The script is
idempotent for the SHA, uses a release directory plus a `current` symlink,
installs a systemd drop-in for `fresh-rotation-web.service`, runs a
read-only preflight, and writes:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_PHASE9D_UI-<UTC>/deploy.receipt.txt
```

BE remains disconnected and no live-order behavior changes.


## Safe boundary after automated cutover attempt — 2026-09-23

```text
SAFE_BOUNDARY       = SOURCE_READY / NOT_DEPLOYED
CUTOVER_ATTEMPT     = BLOCKED_BEFORE_SCRIPT_BODY
BLOCK_REASON        = SentinelX sudo policy rejected root elevation
PARTIAL_MUTATION    = NO
```

The exact-SHA cutover invocation was attempted from the SentinelX worktree.
The host rejected `sudo` before the root-only script could execute. A
post-attempt read-only boundary check confirmed:

```text
fresh-rotation-web.service                  = active / enabled
spot-v4-unified-bs-v1.timer                  = active / enabled
spot-v4-canonical-signal-dev-paper-v1.timer  = active / enabled
fresh-rotation-top10.timer                   = inactive / disabled
fresh-rotation-signal-dev.timer               = inactive / disabled
new Phase 9D deployment receipt               = none
```

The reviewed source and rollback script remain ready at the exact commit. A
root operator can complete the controlled cutover with:

```bash
bash /home/sentinelx-bot-worktrees/spot-v4-phase9d-ui-v1/deploy/phase9d/cutover.sh 3b64be71e2302e6f189cecc27154232ef67ddb7d
```
