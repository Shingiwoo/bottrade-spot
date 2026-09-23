# SPOT V4 — Phase 9D Presentation UI Migration V1

**Status:** DEPLOYED / ACCEPTED / COMPLETE  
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


## Deployment closeout — 2026-09-22 23:29 UTC

The earlier SentinelX sudo attempt was blocked before script execution and
caused no partial mutation. A later root-authorized exact-SHA cutover completed
successfully.

```text
IMPLEMENTATION_PR                  = 230
REVIEWED_DEPLOY_SHA               = d042109fd2078c73b5b985c3ab003bf26088cfba
IMPLEMENTATION_MERGE_SHA          = 631d3f41ff55228913d5b71032ac8ace8928a90c
FINAL_STATUS                      = PASS_PHASE9D_PRESENTATION_UI_CUTOVER
STARTED_AT                        = 20260922T232936Z

READ_ONLY_PREFLIGHT               = PASS
CANDIDATES                        = 10
CANONICAL_READY_COUNT             = 11
PAPER_ACTIVE_COUNT                = 0

HTTP_CANONICAL_ACCEPTANCE         = PASS
RUNTIME_SOURCE_PARITY             = PASS
SYSTEMD_DROPIN_PARITY             = PASS
BS_BE_SCHEDULER_BOUNDARY          = UNCHANGED

LIVE_ORDER_CHANGE                 = NO
BE_MUTATION                       = NO
```

Canonical deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_PHASE9D_UI-20260922T232936Z/deploy.receipt.txt
```

Current presentation release:

```text
/home/coin_screener_v4_0_0_rc1_1/presentation/current
→ /home/coin_screener_v4_0_0_rc1_1/presentation/releases/
  d042109fd2078c73b5b985c3ab003bf26088cfba
```

The live systemd service uses the canonical Phase 9D drop-in and remains
loopback-only. Live acceptance confirmed:

```text
GET /api/latest                           = HTTP 200
GET /health                               = HTTP 200
GET /                                     = HTTP 200
GET /performance                          = HTTP 200
GET /static/runtime/active_signals.json   = HTTP 404
```

The canonical API reports `SPOT_V4_CANONICAL_PRESENTATION_V1`, fresh status,
no legacy fallback, and BE disconnected.

Scheduler boundary after cutover:

```text
spot-v4-unified-bs-v1.timer                  = active / enabled
spot-v4-canonical-signal-dev-paper-v1.timer  = active / enabled
fresh-rotation-top10.timer                   = inactive / disabled
fresh-rotation-signal-dev.timer              = inactive / disabled
BE mutation                                  = NO
live-order change                            = NO
```

Rollback remains available from the receipt directory:

```text
bash /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_PHASE9D_UI-20260922T232936Z/rollback.sh
```

GitHub Actions for Documentation Sync and Canonical Governance did not execute
workflow steps on the reviewed head (`runner_id=0`, `steps=[]`). The manual
documentation/governance checks and Phase 9D tests passed before deployment;
the hosted-runner failure is therefore recorded as infrastructure-only, not as
a code/test failure.

Phase 9D is complete.


## UI density polish — V1

**Scope:** presentation-only refinement after Phase 9D production cutover.

The desktop monitor was too large at browser zoom 100%. User comparison showed
that approximately 90% browser zoom produced the desired information density,
while Candidate Detail still had an uneven final row.

Root cause for Candidate Detail was a CSS namespace collision: a later generic
`.detail-grid` rule intended for the Signal Performance trade-detail panel
overrode the candidate-detail grid and used `auto-fit`. With 21 candidate
detail cards this produced an unstable wide layout such as 10 + 10 + 1 cards.

The polish changes:

```text
body base font                 12px → 10.75px
desktop shell                  98vw / 1540px → 99vw / 1680px
table font                     10.5px → 9.25px
table cell padding             7x6px → 5x5px
headline / metrics / buttons   reduced proportionally
Candidate Detail               fixed 7 columns × 3 rows on wide desktop
Candidate Detail label/value   reduced and tightened
reason chips                   compacted
Performance detail selector    scoped to .trade-detail-panel
static cache key               9d1 → 9d2
```

No global CSS `zoom` or browser transform is used. The intent is to obtain the
same practical density as browser zoom ~90% while preserving normal layout,
hit targets, and responsive behavior.

Safety boundary:

```text
adapter change                  = NO
API contract change             = NO
BS decision change              = NO
Canonical READY change          = NO
Signal Dev lifecycle change     = NO
BE mutation                     = NO
live-order change               = NO
```

Pre-deploy validation:

```text
Phase 9D adapter/API tests       = 22/22 PASS
JavaScript syntax                = PASS
Python compile                   = PASS
density static contract          = PASS
runtime mutation during tests    = NO
```

Production deployment completed successfully.

```text
FINAL_STATUS                    = PASS_PHASE9D_UI_DENSITY_CUTOVER
DEPLOY_SHA                      = 99de310e45e9dae907c5614098f86e3882db887e
STARTED_AT                      = 20260923T001234Z

STAGING_BLOB_PARITY             = 9/9 PASS
READ_ONLY_PREFLIGHT             = PASS
CANDIDATES                      = 10
CANONICAL_READY_COUNT           = 11
PAPER_ACTIVE_COUNT              = 0
DENSITY_CONTRACT                = PASS

HTTP_DENSITY_ACCEPTANCE         = PASS
UI_MODEL                        = SPOT_V4_CANONICAL_PRESENTATION_V1
UI_STATUS                       = FRESH
RUNTIME_SOURCE_PARITY           = PASS
SYSTEMD_DROPIN_PARITY           = PASS
BS_BE_SCHEDULER_BOUNDARY        = UNCHANGED
BE_ENABLED_TIMERS               = 0
LIVE_ORDER_CHANGE               = NO
```

Current production release:

```text
/home/coin_screener_v4_0_0_rc1_1/presentation/current
→ /home/coin_screener_v4_0_0_rc1_1/presentation/releases/
  99de310e45e9dae907c5614098f86e3882db887e
```

Live verification confirmed:

```text
GET /api/latest                           = HTTP 200
GET /                                     = HTTP 200
GET /performance                          = HTTP 200
GET /static/runtime/active_signals.json   = HTTP 404

Candidate Detail 7-column contract        = PASS
Performance detail selector scoping       = PASS
Static cache key 9d2                      = PASS
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_PHASE9D_UI_DENSITY-20260923T001234Z/deploy.receipt.txt
```

Rollback:

```text
bash /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_PHASE9D_UI_DENSITY-20260923T001234Z/rollback.sh
```

The density polish is presentation-only and did not change BS, Canonical READY,
Signal Dev lifecycle, BE, or live-order behavior.


## Signal Dev observability follow-up — 2026-09-23

A presentation/PAPER observability follow-up restores current move and improves
lifecycle timing without changing canonical BS authority.

```text
NOW source        = closed 1m bar already processed by Signal Dev PAPER
Durasi Aktif      = fill_at -> current UI server time
Invalid duration  = fill_at -> invalid_at
TP duration       = fill_at -> first_hit_at[TPn]
TP filters        = TP1+ .. TP10+
Performance detail= structured target/timing view
MFE/MAE           = percent-formatted
```

The adapter remains read-only and has no Binance client or independent market
fetch. Existing immutable BS plan/target hashes remain unchanged.
