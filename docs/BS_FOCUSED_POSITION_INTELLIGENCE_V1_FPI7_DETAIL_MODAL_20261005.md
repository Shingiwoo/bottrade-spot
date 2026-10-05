# BOTTRADE-SPOT — FPI-7 Focused Detail Modal

Date: **2026-10-05**
Change ID: **SPOT_V4_FPI7_FOCUSED_DETAIL_MODAL_V1**
Scope: **manual focused-position observability / SHADOW advisory only**

## Objective

FPI-7 closes the next gap after FPI-6B: the compact root remains lightweight, while clicking a Focused Position lazy-loads a bounded deep intelligence view.

The detail surface is explicitly **not** a trading/execution authority.

## Data flow

~~~
Focused Position row
        ↓ click
GET /api/v2/focused-positions/{focused_position_id}
        ↓
existing FocusedPositionEvidenceAdapter
        ↓
actual-entry Position Truth
        ↓
FPI-4 State Engine SHADOW
        ↓
bounded derived detail projection
        ↓
Focused Detail Modal
~~~

No new Binance browser connection, market collector, systemd timer, READY gate, PAPER path, Telegram path, BE path, or live-order path is introduced.

## Detail sections

The modal is decision-first and then exposes:

- current position: actual entry, current price/return, MFE, MAE, peak, giveback and age;
- health: 1H setup, 15M pullback/reclaim, 5M immediate flow, RS vs BTC, BTC and USDT.D context;
- Sonar: state, pulse, prior state, supportive/reacceleration and major-mover evidence;
- continuation: ACTIVE / READY / STALLED / FAILED, next ignition when evidence provides it, second ignition;
- target path: advisory checkpoints, price and percentage from actual manual entry;
- protection/exit: profit protection, warning, hard invalidation, exit evidence and SHADOW rotation eligibility;
- provenance/freshness: registry, price, BS snapshot, Sonar, macro and external-intelligence ages.

## Lazy-load and bounded payload contract

Compact root remains:

~~~
GET /api/v2/focused-positions
deep_evidence_loaded=false
browser_binance_connections=0
~~~

Detail is requested only after user interaction:

~~~
model=SPOT_V4_FOCUSED_POSITION_DETAIL_SHADOW_V1
deep_evidence_loaded=true
deep_evidence_scope=BOUNDED_DERIVED_DETAIL
raw_candles_returned=false
browser_binance_connections=0
~~~

Existing backend evidence/candle sources may be used to derive state, but raw candles are not serialized into the detail response.

## Operator actions

Allowed: Open Candidate Workspace, Copy Analysis, Edit Position, Stop Monitoring, Close.

Explicitly absent: SELL, CLOSE ORDER, SEND TO BE, or any exchange execution action.

## Authority invariants

~~~
SHADOW_ONLY                  = YES
AUTOMATIC_PROMOTION          = NO
DECISION_AUTHORITY           = NONE_CANONICAL
EXECUTION_EFFECT             = NONE
CANONICAL_READY_MUTATION     = NO
PAPER_MUTATION               = NO
CANONICAL_TELEGRAM_MUTATION  = NO
BE_MUTATION                  = NO
LIVE_ORDER_CHANGE            = NO
NEW_MARKET_COLLECTOR         = NO
NEW_SYSTEMD_TIMER            = NO
~~~

FPI-7 is presentation/explainability for the existing FPI shadow engine. It does not promote FPI-4/FPI-5 thresholds.

## Validation before PR

- Python compile: **PASS**
- JS syntax: **PASS**
- pure bounded detail projection smoke: **PASS**
- lazy endpoint smoke: **PASS**
- endpoint registry mutation: **NONE / PASS**
- static UI authority contract: **PASS**
- relevant FPI targeted pytest: **114/114 PASS**
- deploy helper bash syntax: **PASS**

Controlled cutover additionally requires exact merged Git SHA, stage/release/runtime blob parity, compact observer first cycle, lazy detail HTTP acceptance against an active Focused Position when present, and automatic rollback on failure.

## Deployment

After merge, controlled helper:

~~~bash
sudo bash /mnt/spot/ext/worktrees/fpi7-focused-detail-modal/deploy/fpi7_focused_detail_modal/cutover.sh <EXACT_MERGED_SHA>
~~~

Do not run against an unmerged SHA. The helper requires the SHA to equal current origin/main.

## Deferred

**FPI-8 Focused Events → Live Alert is not part of this change.**


## Production closeout

FPI-7 was deployed from the exact merged Git SHA:

```
896042be666256096234769a5b7615f75bbe8331
```

Production cutover and independent post-cutover verification both passed. Runtime/source parity is **46/46 PASS**; compact root remains lazy with `deep_evidence_loaded=false`; per-position detail loads bounded derived evidence with `deep_evidence_loaded=true` and `raw_candles_returned=false`.

Safety remains unchanged: FPI is SHADOW-only, automatic promotion is disabled, BE timers remain zero, and READY/PAPER/canonical Telegram/BE/live-order mutation flags remain false.

See `docs/BS_FOCUSED_POSITION_INTELLIGENCE_V1_FPI7_PRODUCTION_CLOSEOUT_20261005.md` for the receipt path, rollback path, exact runtime acceptance evidence, and final safety boundary.

**Closure: FPI-7 PRODUCTION ACTIVE / VERIFIED / DOCUMENTED.**
