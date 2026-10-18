# Spot V4 Weekly Macro — M9B Weekly Source Packet / Verification V1

Status: COMPLETE / CONTROLLED-DEPLOYED / DARK
Date: 2026-10-04
Parent plan: docs/plans/SPOT_V4_WEEKLY_MACRO_M9_FULL_AUTOMATION_V1_20261004.md
Base SHA: 1c39e62273b755a41202d9f5963111e213b83d77

## Purpose

M9B implements the source-evidence plane between M9A scheduling and future M9C reasoning.

~~~text
M9A WEEKLY_PREFLIGHT
→ approved source adapters / existing BTC collector
→ SPOT_V4_MACRO_WEEKLY_SOURCE_PACKET_V1
→ source verification / freshness / completeness / weekend gate
→ READY_FOR_REASONING or explicit degraded state
~~~

M9B does not perform macro reasoning and does not publish or activate M1.

## Canonical source packet

~~~text
schema         = SPOT_V4_MACRO_WEEKLY_SOURCE_PACKET_V1
schema_version = 1.0.0
packet_version = WEEKLY_MACRO_BTC_SOURCE_PACKET_V1
packet_class   = BTC_WEEKLY_MACRO_SOURCE_EVIDENCE_PACKET
~~~

The packet preserves the seven-day WIB week, causal source cutoff, BTC state,
weekly calendar, historical macro series, macro-cluster inputs,
consensus/nowcast inputs, US2Y/US10Y/DXY/oil/equity evidence, liquidity,
institutional/ETF context, BTC technical and spot/futures flow, pre-pricing,
event clusters, weekend gate, source manifest, source errors and completeness.

## Packet versus reasoning

Reasoning-only Weekly Macro fields are forced to REQUIRES_REASONING with null
values. M9B cannot set final macro-cluster state, forecast ranges, surprise
scenarios, priced-in/absorption verdicts, daily/weekly paths, path switches,
invalidation, reaction timing, transmission conflict or rebase reason.

## BTC collector reuse

M9B does not implement another Binance HTTP collector. The CLI may invoke the
existing scripts/spot_v4_sop_analysis_data_packet_v2.py for BTCUSDT and projects
that evidence through the existing M3 BTC extractor.

~~~text
duplicate Binance full-market collector = false
~~~

The M9B model itself contains no Binance host, endpoint or HTTP client.

## Source review

Current official source documentation was rechecked on 2026-10-04.

Existing Binance endpoints used by the current repo collector remain documented:
- Spot GET /api/v3/klines
- USD-M GET /futures/data/openInterestHist
- USD-M GET /futures/data/globalLongShortAccountRatio
- USD-M GET /futures/data/takerlongshortRatio

Current BLS Public Data API, BEA Data API and FRED/ALFRED documentation were
also rechecked. M9B keeps provider-specific source adapters explicit because
official publishers do not share one source schema or authority role. API keys
remain environment/config secrets and are not committed.

## Calendar verification

Every weekly event requires identity/name/category/importance, schedule source,
UTC and WIB time, verification status, schedule_as_of and retrieved_at.
Consensus additionally requires source_consensus and consensus_as_of.

Released actual fields are forbidden from the frozen weekly source calendar.
Events outside the target seven-day WIB week fail validation. Stale calendar
metadata becomes PARTIAL.

## Event clusters

Cluster membership is validated: required metadata, known components and primary
driver, no duplicate cross-cluster membership and valid start/end ordering.
M9B does not infer cluster narrative.

## Source-specific freshness

One global TTL is forbidden. Separate freshness classes exist for BTC,
calendar metadata, historical macro series, US2Y/US10Y, DXY, oil, equity risk,
liquidity, institutional/ETF and pre-pricing evidence.

Older data remains STALE and delayed sources retain delayed=true.

## Cross-market provenance

Available US2Y/US10Y/DXY/oil/equity rows require source identity/type,
publisher/reference, value, as_of, fetched_at, freshness, delayed flag and
explicit error field. Missing evidence remains UNAVAILABLE.

## Weekend blocking gate

Before deadline:

~~~text
blocking weekend event + official result unavailable
→ WAIT_SOURCE
~~~

At deadline only the configured policy may apply:

~~~text
FAIL_CLOSED_NO_BASELINE
→ FAIL_CLOSED

PUBLISH_PARTIAL_WITH_WAIT_OFFICIAL
→ PARTIAL_READY_FOR_REASONING
~~~

M9B itself still does not publish M1.

## Persistence

Immutable source packets may be stored under:

~~~text
research/spot_v4_weekly_macro_context_v1/automation/source_packets/
research/spot_v4_weekly_macro_context_v1/automation/latest_weekly_source_packet.json
~~~

This is automation evidence only and does not mutate M1-M8 production pointers.
The legacy research/spot_v4_macro_context_v1 namespace is rejected.

## Validation

~~~text
M9B targeted                       = 24/24 PASS
relevant M1-M9B regression         = 151/151 PASS
Python compile                     = PASS
git diff --check                   = PASS
live existing-BTC-collector smoke  = PASS
~~~

Observed live source calls through the existing collector:

~~~text
Binance Spot = 12
Binance USD-M = 7
CoinGecko = 1
Other = 0
Total = 20
~~~

Observed bounded weekly BTC source probe:
- wall time: 3.72 s
- max RSS: 33,052 KB
- source errors: 0

The live smoke intentionally omitted calendar and cross-market adapter inputs,
so its source gate correctly remained PARTIAL_READY_FOR_REASONING.

## Authority boundary

~~~text
reasoning_authority = NONE
decision_authority  = NONE
ready_effect        = NONE
execution_effect    = NONE

READY_MUTATION              = NO
PAPER_MUTATION              = NO
CANONICAL_TELEGRAM_MUTATION = NO
BE_MUTATION                 = NO
LIVE_ORDER_CHANGE           = NO
~~~

M9C reasoning bridge remains out of scope.

## Final controlled-deploy closeout

M9B capability is controlled-deployed from exact Git SHA:

~~~text
DEPLOY_SHA=f46ee6a2348761c137729c43cb18e29b1236452f
TARGETED_TESTS=24/24_PASS
RELEVANT_M1_M9B_REGRESSION=151/151_PASS
STAGE_PARITY=2/2_PASS
RUNTIME_PARITY=2/2_PASS
PY_COMPILE=PASS
ISOLATED_SOURCE_PACKET_PUBLISH=PASS
LIVE_BTC_REUSE_SMOKE=PASS
LIVE_BTC_REUSE_SMOKE_MS=5097

PRODUCTION_SOURCE_PACKET_PUBLISHED=NO
PRODUCTION_SOURCE_POINTER_CREATED=NO
M9_ENV_FLAGS_SET=0
DUPLICATE_BINANCE_COLLECTOR=NO

NEW_SERVICE=NO
NEW_TIMER=NO
SERVICE_RESTART=NO
M1_PUBLISH=NO
M1_M8_POINTER_MUTATION=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
CANONICAL_TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO

LEGACY_MACRO_SHADOW_ACTIVE=NO
HTTP_LIVE_ROOT=200
HTTP_CANDIDATE=200
HTTP_CUSTOM_SIGNAL_FEED=200

FINAL_STATUS=PASS_MACRO_M9B_DARK_CONTROLLED_DEPLOY
~~~

The isolated publish acceptance used deployment-temporary state only. No real
production Weekly Macro source packet was created because a complete verified
seven-day macro/calendar/cross-market source bundle has not yet been supplied
by production adapters. This is intentional and preserves the no-inference
source boundary.

Runtime receipt:

/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_WEEKLY_MACRO_M9B-f46ee6a2-20261004T025459Z/deploy.receipt.txt

M9B=COMPLETE
NEXT=M9C_REASONING_BRIDGE

## 18 October 2026 — source-only reasoning-core readiness hardening (R0, NOT DEPLOYED)

Production audit W41 immutable source packet showed `gate_status=READY_FOR_REASONING` with `historical_macro_series=UNAVAILABLE`, `consensus_nowcast_inputs=REQUIRES_EXTERNAL_VERIFICATION`, and `macro_cluster_inputs=REQUIRES_EXTERNAL_VERIFICATION`. Its M9B original full-READY gate had checked BTC, calendar, US2Y/US10Y/DXY, and weekend but not those three reasoning-core families. Thus an apparently full-ready source could reach M9C without fully verified consensus/history.

The narrow source fix makes **full** `READY_FOR_REASONING` require all three core families to be `COMPLETE`; any missing core is marked by `REASONING_CORE_*_INCOMPLETE` and downgrades only full READY to `PARTIAL_READY_FOR_REASONING`. Existing M9C requires separate explicit `allow_partial_source_packet` approval, so incomplete sources cannot enter normal unattended reasoning. The validator also fail-closes old immutable packets mislabeled READY despite missing core evidence, without modifying their stored bytes.

Full 12-family status accounting, weekly calendar/market/BTC/weekend gates, original M9C explicit partial-approval path and Macro `NONE` authority remain intact. **This is source-only Git R0:** no W41 historical pointer edits, no W42/W43 baseline publication, no production runtime deploy, no reaction/reforecast/auto-publish flag switch, no READY/PAPER/BE/LIVE mutation. Any deployment into the shared Unified BS process requires exact-SHA pytest, canonical governance/docs checks, rollback and affected-writer safety gates.

### W43 WA primary publisher reuse (Git R0 only, not deployed)

Port of existing WebAnalisa **DoL/Michigan source discovery** with only local original BS `_week` import adaptation; this is independent evidence, NOT another calendar owner. `scripts/spot_v4_macro_m9b_primary_publisher_probe_v1.py` is explicit opt-in read-only, combines original BS BEA/Census/Fed official subset, and cannot upgrade original M9B full calendar or publish M1/M2. BLS selected publisher returned HTTP 403 in the genuine W43 cross-check. Full calendar, consensus and cross-market remain unverified, so W43 stays `WAIT_SOURCE`. See `docs/SPOT_V4_MACRO_W43_MONDAY_SOURCE_GAP_20261019.md` for source hashes and isolated acceptance. New parser and CLI tests are source-only; no timers/config flags modified.
