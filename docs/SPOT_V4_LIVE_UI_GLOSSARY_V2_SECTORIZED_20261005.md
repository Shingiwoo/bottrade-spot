# Spot V4 Live UI — Arti Istilah V2 Sectorized

Status: ACTIVE_DEPLOYED / INDEPENDENT_RUNTIME_VERIFY PASS
Date: 2026-10-05
Base SHA: d9c5354e10323cf4d77cdcefc960dea557b9845e
Scope: presentation / explainability only

## Objective

Replace the historical flat Arti Istilah list with a searchable glossary
organized by canonical sector ownership while preserving every trading
authority boundary.

## Sector order

1. Market & Macro
2. Discovery & Rotation
3. Opportunity & Identity
4. Lane & Strategy
5. Profile
6. Entry & Structure
7. Qualification & Blockers
8. Target, Exit & Risk
9. READY, Signal Dev & Paper
10. Alert & Telegram
11. BS → BE Handoff
12. Observability & UI

The 12 groups align to the 11 canonical sector owners plus one Observability/UI presentation group. The glossary contains 124 unique operator terms with no duplicate term keys. The order follows the current system architecture rather than the historical order in which UI terms were added.

## Weekly Macro coverage

The glossary now explains M1 through M9 plus operator states including
AVAILABLE, STALE, UNAVAILABLE, WAIT_OFFICIAL, REFORECAST_REQUIRED, Event Risk,
Pre-Priced, Catalyst, Transmission, BTC Path, Macro Freshness, Source Complete
and Authority NONE.

Macro remains context/presentation only. No glossary term changes the M1–M9
runtime contract.

## Canonical authority clarity

The glossary explicitly states:
- Strategy may remain null/unpromoted under the current canonical contract;
- Profile overlays have no active canonical authority until promoted;
- Qualification is the canonical READY gate;
- Telegram is presentation/delivery only;
- BS determines WHAT and immutable plan content;
- BE determines HOW to execute mechanics only;
- Presentation Only / Quick Lens / Primary-4 cannot become authority.

## UX

Added:
- search across sector name, description, term and meaning;
- sticky sector navigation chips;
- result count;
- empty state;
- responsive 2-column desktop / 1-column mobile layout;
- safeText rendering for all glossary-derived visible strings.

No browser fetch or new API dependency was added.

## Validation

~~~text
UI2 targeted                                  = 8/8 PASS
UI2 + UI1 + M5 + K3 + K4 + K5 + K6          = 56 PASS / 1 deselected known stale K5 assertion
JavaScript syntax                             = PASS
git diff --check                              = PASS
~~~

The deselected K5 assertion predates UI2 and expects a tracker literal absent
from current main. UI2 does not modify Custom Signal tracking.

## Binance documentation review

Current Binance Developer documentation was rechecked before implementation.
The documented public market-data set still includes GET /api/v3/klines.
UI2 adds no Binance endpoint, collector, browser market fetch, or order path.

## Safety

~~~text
API_SCHEMA_CHANGE             = NO
NEW_BROWSER_FETCH             = NO
DISCOVERY_CHANGE              = NO
OPPORTUNITY_CHANGE            = NO
LANE_STRATEGY_CHANGE          = NO
ENTRY_CHANGE                  = NO
QUALIFICATION_CHANGE          = NO
TARGET_EXIT_CHANGE            = NO
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
~~~

Deployment uses an immutable exact-SHA presentation release and may restart
only fresh-rotation-web.service.

## Production closeout

~~~text
DEPLOY_SHA=9ebc7c8cb0fad8ce5eddfb3d1644f216f6f45e38
PRESENTATION_RELEASE=/home/coin_screener_v4_0_0_rc1_1/presentation/releases/9ebc7c8cb0fad8ce5eddfb3d1644f216f6f45e38
PRESENTATION_HASH_PARITY=40/40 PASS
CUSTOM_SIGNAL_RELEASE_UNCHANGED=2a88fec1b6ac917894eff4cc309777bcb1251a17
HTTP_LIVE_ROOT=200
HTTP_CANDIDATE=200
HTTP_CUSTOM_SIGNAL_FEED=200
UNIFIED_BS_TIMER=ACTIVE_ENABLED
CUSTOM_SIGNAL_TIMER=ACTIVE_ENABLED
LEGACY_MACRO_SHADOW=INACTIVE_DISABLED
MACRO_STATUS=AVAILABLE
MACRO_DECISION_AUTHORITY=NONE
MACRO_READY_EFFECT=NONE
MACRO_EXECUTION_EFFECT=NONE
MACRO_PRESENTATION_ONLY=true
NEW_BROWSER_FETCH=NO
NEW_SERVICE=NO
NEW_TIMER=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
FINAL_STATUS=PASS_LIVE_UI_UI2_GLOSSARY_V2_CUTOVER
INDEPENDENT_VERIFY=PASS
~~~

Receipts:

- `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1/ui2_glossary_v2.deploy.receipt.txt`
- `/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_LIVE_UI_UI2_GLOSSARY_V2-9ebc7c8c-20261004T182259Z/deploy.receipt.txt`

The production presentation pointer resolves to the exact merge SHA above.
The Custom Signal runtime pointer remained unchanged. The retired Macro Shadow
remained inactive/disabled.

CUTOVER_STATUS=COMPLETE
