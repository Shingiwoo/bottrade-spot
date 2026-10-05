# BS Focused Position Intelligence V1 — FPI-0 Contract Freeze

Status: **FPI-0 CONTRACT FROZEN / DOCUMENTATION ONLY / NO RUNTIME CHANGE**  
Date: **2026-10-05**  
Project: **BOTTRADE-SPOT / BS**  
Change ID: **SPOT_V4_FOCUSED_POSITION_INTELLIGENCE_V1_FPI0**

## 1. Purpose

This document freezes the implementation contract for FPI-0 before any Focused
Position code is introduced.

Product flow:

~~~text
USER MANUAL ENTRY
→ Focused Position Registry
→ BS Focused Position Intelligence
→ HOLD / EXTEND / WATCH / PROTECT / EXIT WARN / EXIT advisory
→ USER decides and executes manually
~~~

Focused Position Intelligence is not a second BS, not a canonical READY owner,
and not an executor.

## 2. Change-control declaration

~~~text
CHANGE_ID                    = SPOT_V4_FOCUSED_POSITION_INTELLIGENCE_V1_FPI0
PLAN                         = BS_FOCUSED_POSITION_INTELLIGENCE_V1
SECTOR_OWNER                 = NONE_CANONICAL / USER_MANUAL_POSITION_ADVISORY
CHANGE_TYPE                  = DESIGN_FREEZE_DOCUMENTATION
CANONICAL_BEHAVIOR_CHANGE    = NO
DIRECTLY_AFFECTED            = FPI design contract, future Web advisory surface
INDIRECTLY_AFFECTED          = future focused evidence adapters only
EXPLICITLY_UNCHANGED         = Unified BS, READY, PAPER, Telegram canonical path, BE, LIVE
INPUT_CONTRACT_CHANGE        = NO_ACTIVE_RUNTIME_CHANGE
OUTPUT_CONTRACT_CHANGE       = NO_ACTIVE_RUNTIME_CHANGE
SCHEMA_VERSION_BEFORE        = NOT_IMPLEMENTED
SCHEMA_VERSION_AFTER         = DESIGN_FROZEN_V1
RESEARCH_EVIDENCE            = SOURCE/RUNTIME BASELINE VERIFIED
HOLDOUT                      = NOT_APPLICABLE_FPI0
FORWARD_VALIDATION           = NOT_APPLICABLE_FPI0
REPLACED_RULE                = NONE
RETIRED_COMPONENTS           = NONE
ROLLBACK_TARGET              = DOCUMENTATION_REVERT_ONLY
DEPLOY_SHA                   = NONE
RUNTIME_PARITY               = NOT_APPLICABLE_NO_RUNTIME_CHANGE
DOCUMENTATION_UPDATED        = YES
~~~

## 3. Baseline freeze

Verified before this freeze:

~~~text
BS_GIT_MAIN
= 2e7d99d8a72a19d8ca4a821c3bab07e7209d0cb5

MI_GIT_MAIN
= dd4532be74e50ff3e64504c22939be1f114259e4

BF_GIT_MAIN
= d1fae6e7c4d0fb79385213bf63c817a9b28f9222

ACTIVE_BS_RUNTIME
= /home/coin_screener_v4_0_0_rc1_1

CURRENT_PRESENTATION
= /home/coin_screener_v4_0_0_rc1_1/presentation/releases/
  account-performance-v2-bd30faee84ba416bd2ebf9e648923591f23f6477

CURRENT_PRESENTATION_SOURCE_SHA
= bd30faee84ba416bd2ebf9e648923591f23f6477
~~~

The latest repository main is newer than the current production presentation.
That is expected under the canonical rule that Git reviewed state is not
automatically deployed state.

The preparation checkout at /home/bottrade-spot-sync was also observed on an
older September branch and is not used as active-runtime authority.

## 4. Canonical-authority compatibility

Current canonical registry remains authoritative.

FPI V1 declares:

~~~text
model              = SPOT_V4_FOCUSED_POSITION_INTELLIGENCE_V1
authority          = USER_MANUAL_POSITION_ADVISORY
decision_authority = NONE_CANONICAL
execution_effect   = NONE

DISCOVERY_MUTATION             = NO
OPPORTUNITY_MUTATION           = NO
MARKET_CONTEXT_MUTATION        = NO
LANE_MUTATION                  = NO
STRATEGY_MUTATION              = NO
PROFILE_MUTATION               = NO
ENTRY_MUTATION                 = NO
QUALIFICATION_MUTATION         = NO
TARGET_EXIT_CANONICAL_MUTATION = NO
READY_MUTATION                 = NO
PAPER_MUTATION                 = NO
CANONICAL_TELEGRAM_MUTATION    = NO
BE_MUTATION                    = NO
LIVE_ORDER_CHANGE              = NO
~~~

Strategy and Profile may remain explicitly unpromoted/null in canonical BS.
Focused Position must not backfill research Strategy/Profile into canonical
fields.

Manual focused positions are also separate from Signal Dev / PAPER positions.

## 5. Manual position schema freeze

Primary identity:

~~~text
focused_position_id
~~~

It must not reuse signal_id, opportunity_id, or generation_id as its primary
identity.

Optional exact links may be stored when available:

~~~text
linked_opportunity_id
linked_generation_id
linked_signal_id
linked_plan_hash
~~~

ACTIVE MANUAL POSITION minimum input:

~~~text
symbol        REQUIRED
actual_entry  REQUIRED
mode          REQUIRED: SCALP | HOLD | SCALP_HOLD
entry_at      RECOMMENDED; defaults to ADD time if omitted
~~~

Strongly recommended trade-plan input:

~~~text
initial_invalidation
targets[]
~~~

Optional:

~~~text
quantity
note
manual_tag
~~~

Rules:

~~~text
USER_SL absent
→ USER_SL = UNSET
→ BS structural invalidation may be shown separately
→ it may not be relabeled as the user's SL

USER_TARGETS absent
→ USER_TARGETS = UNSET
→ FPI may emit advisory SYSTEM CHECKPOINTS
→ those checkpoints may not be relabeled as user TP

one active focused position per symbol in V1
→ duplicate ADD is rejected
→ operator must EDIT the existing position
~~~

## 6. Persistence contract freeze

Planned state root:

~~~text
research/spot_v4_focused_position_intelligence_v1/
├── registry.json
├── latest.json
├── events.jsonl
├── history.jsonl
└── audit.json
~~~

Mutation safety contract:

~~~text
validate
→ write temp
→ fsync where appropriate
→ atomic replace
~~~

History is preserved by default; stop-monitoring is not destructive deletion.

## 7. Evidence/source-priority freeze

Hard position truth is always first:

~~~text
1. actual manual entry / current price / user hard invalidation
2. canonical BS structure and thesis evidence
3. 5M/15M immediate flow + volume/RS evidence
4. BS internal Unified Attention Sonar
5. BTC / USDT.D / macro context
6. external SonarV2/CoinSonar amplifier
~~~

Derivatives / reservoir-flow source contract is conditional on runtime health:

~~~text
MI LIVE provider active + fresh + runtime-compatible
→ consume existing MI derived frame through an adapter

MI unavailable / inactive / stale
→ do NOT create a new collector
→ use existing BS positioning / Sonar / market sources
→ mark missing MI fields UNAVAILABLE

BF
→ replay/reference/historical source only
→ never a live FPI trading-lifecycle dependency
~~~

No browser-side Binance market connection is permitted.

## 8. MI runtime finding

At FPI-0 audit time:

~~~text
market-intelligence-live-provider.service
ACTIVE  = inactive
ENABLED = disabled
STATE   = dead

MI runtime checkout
= detached ef592f233a08...
~~~

The runtime checkout is older than current MI Git main.

Therefore FPI-1/FPI-2 may not assume MI live evidence exists in production.
MI may be integrated later only after explicit runtime/provenance validation.
This finding does not authorize starting or enabling MI in FPI-0.

## 9. BF historical-cache finding

Historical/reference cache is available:

~~~text
funding symbol directories = 230
klines symbol directories  = 528
mark symbol directories    = 230
exchangeInfo.json          = PRESENT
~~~

BF remains read-only historical/reference evidence for FPI.

## 10. Binance data-contract verification

Official Binance Developer documentation was rechecked on 2026-10-05 for the
USDⓈ-M market-data families used by existing BS/MI evidence, including:

~~~text
GET /futures/data/openInterestHist
GET /futures/data/globalLongShortAccountRatio
GET /futures/data/topLongShortAccountRatio
GET /futures/data/topLongShortPositionRatio
GET /futures/data/takerlongshortRatio
GET /fapi/v1/premiumIndex
~~~

The current API contract and security classification must be respected by the
backend provider at implementation time. Historical windows and rate limits are
bounded by Binance documentation.

FPI hard rule:

~~~text
endpoint/source unavailable
→ field = UNAVAILABLE

never:
missing source
→ fabricate evidence

never:
existing provider available
→ build duplicate derivatives collector
~~~

## 11. SOP compatibility

SOP-ANALISIS-CRYPTO-v2.1.md was reviewed as an input to this freeze.

The relevant boundary is preserved:

~~~text
SOP determines data requirements
→ data packet presents evidence
→ reasoning produces a conclusion

data packet != decision engine
~~~

Focused Position may consume compatible evidence but receives no canonical
decision authority by doing so.

## 12. Data-quality enum freeze

~~~text
DATA_FRESH
DATA_PARTIAL
DATA_STALE
~~~

Hard behavior:

~~~text
DATA_STALE
→ no new aggressive recommendation
→ UI may remain WATCH / DATA STALE
→ hard invalidation stays visible
~~~

## 13. Internal state-enum freeze

The initial FPI state vocabulary is frozen as:

~~~text
HOLD_HEALTHY
HOLD_STALLED
CONTINUATION_READY
CONTINUATION_ACTIVE
SECOND_IGNITION_READY
SECOND_IGNITION_ACTIVE
PROFIT_PROTECTION
HOLD_DEGRADED
EXIT_WARNING
INVALID
DATA_STALE
~~~

User-facing actions remain:

~~~text
HOLD
EXTEND
WATCH
PROTECT
EXIT WARN
EXIT
~~~

FPI-0 freezes vocabulary only. Transition thresholds are not promoted here;
they belong to shadow implementation and replay validation.

### WOF-1 clarification — WATCH_ONLY is a separate semantic domain

The state vocabulary above is frozen for `ACTIVE_MANUAL_POSITION` / existing-holder
intelligence. It must not be projected onto `WATCH_ONLY`.

WOF-1 freezes a separate WATCH_ONLY vocabulary:

~~~text
WATCHING
SETUP_BUILDING
IGNITION_READY
IGNITION_ACTIVE
SETUP_DEGRADED
DATA_STALE
~~~

WATCH_ONLY is observation of a symbol/opportunity before the user has an actual
manual position. Therefore it has no holder P/L, MFE/MAE, giveback, HOLD,
PROTECT, EXIT WARN, or EXIT semantics. Full contract:
`docs/BS_FOCUSED_POSITION_WATCH_ONLY_WOF1_CONTRACT_20261006.md`.

## 14. Position-truth contract freeze

For each active position:

~~~text
actual_entry
entry_at
current_price
current_return_pct
highest_price_since_entry
lowest_price_since_entry
mfe_pct
mae_pct
profit_giveback_pp
bars_since_entry
position_age
~~~

For LONG:

~~~text
return_pct  = (current / entry - 1) × 100
MFE_pct     = (highest / entry - 1) × 100
MAE_pct     = (lowest / entry - 1) × 100
giveback_pp = MFE_pct - current_return_pct
~~~

Quantity is optional. Without quantity, FPI reports percentage P/L only.

## 15. API contract freeze

Compact list:

~~~text
GET /api/v2/focused-positions
~~~

Add:

~~~text
POST /api/v2/focused-positions
~~~

Lazy detail:

~~~text
GET /api/v2/focused-positions/{focused_position_id}
~~~

Metadata correction:

~~~text
PATCH /api/v2/focused-positions/{focused_position_id}
~~~

Stop monitoring:

~~~text
POST /api/v2/focused-positions/{focused_position_id}/stop
~~~

No destructive DELETE is part of V1.

Compact responses must declare:

~~~text
decision_authority = MANUAL_ADVISORY
execution_effect   = NONE
~~~

## 16. Failure/fail-open boundary

~~~text
Focused registry unavailable
→ Focused panel UNAVAILABLE
→ Unified BS unaffected

Sonar unavailable
→ Sonar UNAVAILABLE
→ structure/position truth may continue
→ EXTEND confidence downgraded

external CoinSonar unavailable
→ amplifier ignored

market price stale
→ DATA_STALE
→ no new aggressive recommendation

Focused observer failure
→ FAIL OPEN relative to Unified BS
~~~

## 17. Fixture freeze

Positive fixtures required before recommendation logic can leave shadow:

~~~text
healthy pullback then continuation
second ignition / reacceleration
vertical move that must not force premature exit
failed reclaim that should warn/exit
major mover / delayed move protection case
~~~

Negative controls:

~~~text
false acceleration
single wick
one weak taker print
stale Sonar
external-only alert
~~~

LSK-style major-mover evidence may be used as a protection fixture, but
production data may not be outcome-labeled into a decision feature.

## 18. FPI-0 acceptance

~~~text
LATEST_BS_GIT_VERIFIED        = PASS
LATEST_MI_GIT_VERIFIED        = PASS
LATEST_BF_GIT_VERIFIED        = PASS
PRODUCTION_PRESENTATION       = VERIFIED
MI_RUNTIME_AVAILABILITY       = VERIFIED_INACTIVE_DISABLED
BF_CACHE_AVAILABILITY         = PASS
CANONICAL_REGISTRY_REVIEWED   = PASS
SOP_V2_1_REVIEWED             = PASS
BINANCE_DOCS_RECHECKED        = PASS
MANUAL_POSITION_SCHEMA        = FROZEN
SOURCE_PRIORITY               = FROZEN
STATE_ENUMS                   = FROZEN
AUTHORITY_FLAGS               = FROZEN
API_CONTRACT                  = FROZEN
TEST_FIXTURES                 = FROZEN
CANONICAL_CONFLICT            = NONE_FOUND
RUNTIME_CHANGE                = NO
~~~

Next implementation phase after this documentation is merged: **FPI-1 Focused
Position Registry**.
