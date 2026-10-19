# Spot V4 Weekly Macro — M9E Event Dispatcher / Automatic M2 V1

Status: IMPLEMENTED / PREDEPLOY VALIDATION PASS / ROOT CUTOVER PENDING
Date: 2026-10-05
Base SHA: 4466ca8f78ae46b54c45cb195b8f7a0315d3cd12

## Objective

Turn the existing M2 event-state capability into a scheduled, source-aware
automatic event path without changing any trading authority.

Flow:
active frozen M1 baseline -> deterministic T0 job -> approved official source.
If actual is unavailable, persist WAIT_OFFICIAL once and retry with bounded
backoff. If the official actual is verified, reuse existing build_event_state()
and publish_event_state() to publish immutable SPOT_V4_MACRO_EVENT_STATE_V1.

## Preconditions

M9E requires the macro automation master flag, EVENT_AUTO, persisted M9D
real-canary verification with broad_auto_publish_unlocked=true, and a valid
active frozen M1 baseline. Missing prerequisites cause zero official-source
network work.

## Due-job contract

Each baseline event gets one deterministic M2_OFFICIAL_ACTUAL job at checkpoint
T0. due_at/not_before equal scheduled_at_utc; expiry is T0+6h. Repeated cycles
are idempotent. No official source is polled before T0.

## Official-source adapters

M9E V1 does not use a fake generic parser. Initial reviewed adapters:
- BEA U.S. International Trade in Goods and Services: official bea.gov release,
  published trade balance parsed as USD-billion balance.
- Federal Reserve FOMC Minutes: official federalreserve.gov minutes page,
  qualitative actual FOMC_MINUTES_RELEASED.

Unsupported source families remain UNSUPPORTED_OFFICIAL_SOURCE and cannot
become inferred actuals.

## WAIT_OFFICIAL

Unavailable/not-yet-published official data produces M2 WAIT_OFFICIAL and a
bounded retry. The same WAIT state is not republished on every retry. Invalid
source payloads fail closed. BS core continues.

## Authority

decision_authority=NONE
ready_effect=NONE
execution_effect=NONE
READY_MUTATION=NO
PAPER_MUTATION=NO
CANONICAL_TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO

## Binance recheck

Current Binance Developer documentation was rechecked before implementation.
Spot public market-data documentation still includes GET /api/v3/klines. M9E
adds no Binance request; Binance market data remains existing M3+ collector
scope.

## SOP alignment

SOP-ANALISIS-CRYPTO-v2.1 requires missing evidence to remain explicit rather
than filled by inference. M9E follows that rule for official macro actuals.

## Validation

M9E + M9A + M9D + M2 = 77/77 PASS
M2/M3/M4/M7/M8/M9A/M9D/M9E regression = 124/124 PASS
Python compile = PASS
git diff --check = PASS
disabled 1000 ticks total = approximately 1.20 ms
disabled per tick = approximately 0.0012 ms
disabled network calls = 0
disabled pointer mutation = false

## Controlled activation

Only AUTOMATION_ENABLED=1 and EVENT_AUTO=1 are enabled. WEEKLY_AUTO,
REACTION_AUTO, REFORECAST_AUTO, POSTWEEK_AUTO and AUTO_PUBLISH remain 0.

The exact-SHA root cutover waits for a natural Unified BS cycle and requires
the W41 BEA/FOMC T0 jobs to exist with zero pre-T0 network calls.

After activation M9E remains ACTIVE_CANARY_PENDING_REAL_EVENT until one real
scheduled official event proves the T0 path.

## W43 19–25 October 2026 official actual repair (Git-only, not deployed)

Problem: official actual adapter allowlist and parsers were hard-coded to DoL 8 October claims and 9 October Michigan preliminary. After valid W43 M1 was activated, M9A EVENT_AUTO could not verify the new claims/final events, even if data were later published. The original M9E cannot repurpose older actual as a forecast correction.

W43 source additions are strictly **date/phase-aware**: 22 October DoL claims from original `oui.doleta.gov` calendar → official dated `www.dol.gov/newsroom/releases/eta/eta20261022` and exact **week ending 17 October** marker; 23 October University of Michigan `Final Results for October 2026`, not 9 October preliminary. Both fail closed before T0 and when official page is stale; no guessed numbers or fallback previous. Original Oct 8/9 branches remain supported. NAHB, Census new residential construction and flash S&P PMI **remain unsupported** by M9E actual parser; ChatGPT operator source review must verify those from publisher before M2/M7, not infer from consensus.

The original M9B/M9C/M1/M9D/M4 path successfully published W43 from an operator provisional pre-release candidate on 19 Oct and verified natural UMC/M5, `source_complete=false`, `macro_confidence=LOW`, original AUTO_PUBLISH OFF. Code PR does not deploy M9E to shared BS runtime or switch scheduler flags; an independent scoped controlled release is required before native M2 auto follows W43. Four targeted source-date/phase tests PASS.
