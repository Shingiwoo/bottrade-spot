# Market Context Contract

OWNER: `V4 market-context authority`

VERSION: **1.13.0**

INPUT: BTC, USDT.D, coin relative strength, volatility and relevant HTF observations.

OUTPUT: market regime/context fields only.

MAY NOT: create entry, change strategy/profile, set targets, emit READY, or execute orders.

All context used by a canonical decision must be point-in-time causal.


## Source-neutral decision identity — v1.1

A market-context observation consumed by an MSP decision snapshot must preserve the native owner identity:

```text
MACRO_SCALP_V1  -> detection_id
CONTINUATION_V4 -> generation_id
```

The normalized envelope is `SPOT_V4_CAUSAL_MARKET_CONTEXT_V1` and carries `source_identity_type` plus `source_identity`.

For prospective Continuation signals, context is captured from Binance Spot closed candles and the causal USDT.D history as-of `decision_at`, before the decision snapshot freeze. The analysis/export layer may not perform a later macro-tree lookup to fill a missing snapshot context.

This addition has observation authority only and does not become an admission, READY, target, Telegram or execution gate.


## Required-context completeness — v1.2

USDT.D is retained as market telemetry, but when its own policy is:

```text
NOT_APPLIED_TELEMETRY_ONLY_V1
```

it cannot make an otherwise complete causal market context incomplete.

Required context for the current Unified BS decision path is:

```text
BTC causal context
+ coin closed-bar context
+ coin-vs-BTC relative strength
+ causal boundary verification
```

USDT.D remains attached as telemetry:

```text
usdt_d_available
usdt_d_context_complete
usdt_d_sample_at
usdt_d_unavailable_reason
usdt_d_riskoff
```

but while policy is telemetry-only:

```text
usdt_d_gate_applied = false
```

If a future reviewed contract promotes USDT.D to a canonical gate, the policy
must change explicitly and an incomplete required USDT.D context must again fail
closed.

This change is a semantic bug fix. It does not relax entry, risk, anti-chase,
qualification, target, or READY thresholds.


## Unified USDT.D refresh ownership — v1.3

USDT.D freshness is owned by Unified Market Context itself.

```text
Unified BS scheduler
→ Unified Market Context
→ refresh USDT.D once
→ append causal history
→ derive 5M / 15M / 1H / 4H / 1D locally
→ freeze point-in-time context
```

The active Market Context consumer must not depend on a retired/independent
scheduler merely to keep USDT.D fresh.

Provider order:

```text
CoinPaprika public endpoint
→ CoinGecko /global fallback
→ last-known-good local history
```

CoinGecko Demo API key is read only from backend environment variables:

```text
COINGECKO_DEMO_API_KEY
COINGECKO_API_KEY   # compatibility alias
```

When no key is configured, current runtime may use explicitly labelled
`KEYLESS_COMPAT` fallback if the public endpoint still accepts it. This mode
is observable and is not treated as equivalent to configured Demo auth.

One provider snapshot is fetched per bounded Unified Market Context cadence.
5M/15M/1H/4H/1D are derived from the persisted local series and do not generate
one external request per timeframe.

A timeframe is ready only when causal history around its requested lookback is
continuous. A long collector gap must not make a newly restored point appear
mature at every timeframe.

Current USDT.D authority remains:

```text
policy             = NOT_APPLIED_TELEMETRY_ONLY_V1
decision_authority = NONE
ready_mutation     = false
execution_effect   = NONE
```

The original V1 opposition-oriented classifier is retained only as legacy
compatibility telemetry and is no longer the active research/promotion model.

## Market Pressure → Coin Response → Resilience — V2

BTC and USDT.D are context, not a blanket hard gate.

The active research interpretation is:

```text
BTC pressure + USDT.D direction
→ observe coin response
→ measure coin-vs-BTC relative strength
→ classify resilience / leadership
```

Timeframe policy:

```text
5M  = primary / earliest response
15M = tactical confirmation
1H  = context confirmation
```

The 5M coin/BTC return is derived from the same already-fetched closed 5M
candles. No additional per-symbol Binance request is introduced.

When BTC is down while USDT.D is rising, response classes are observational:

```text
RISING_AGAINST_PRESSURE
HOLDING_AGAINST_PRESSURE
DECLINING_LESS_THAN_BTC
TRACKING_BTC
UNDERPERFORMING_BTC
```

These are summarized into:

```text
COUNTER_MARKET_LEADER
DEFENSIVE_OUTPERFORMER
RELATIVE_OUTPERFORMER
MARKET_FOLLOWER
UNDERPERFORMER
NOT_TESTED_RISK_OFF
```

Authority remains:

```text
hard_gate          = false
ranking_hint_only  = true
used_for_decision  = false
decision_authority = NONE
ready_mutation     = false
execution_effect   = NONE
```

The former `SPOT_V4_USDTD_SHADOW_QUALITY_EVIDENCE_V1` forward cohort is
frozen for audit history and is not continued toward its old opposition
promotion gate.

## Weekly Macro baseline publication plane — v1.4

MACRO-M1 adds an isolated upstream evidence publication capability:

SPOT_V4_MACRO_BASELINE_V1 -> validate -> content hash -> immutable weekly freeze -> active baseline pointer.

State root: research/spot_v4_weekly_macro_context_v1/

The legacy research/spot_v4_macro_context_v1/ namespace is forbidden for
Weekly Macro publication because it contains legacy evidence and the active
USDT.D history used by Unified Market Context.

M1 authority is fixed: decision_authority=NONE, ready_effect=NONE,
execution_effect=NONE.

A baseline may be published only when schema/SOP identity, seven-day week
bounds, causal timestamps, WIB/UTC consistency, source manifest, event schedule
provenance and calendar completeness validate. Released official actual values
may not be backfilled into the frozen weekly baseline.

Exact republish is idempotent. A different baseline for an already-frozen
week_id, mutation of a frozen baseline_id, or activation of a week older than
the current active pointer fails closed.

M1 is not yet consumed by SPOT_V4_UNIFIED_MARKET_CONTEXT_V1; that additive
integration belongs to MACRO-M4.

## Weekly Macro event-state plane — v1.5

MACRO-M2 adds point-in-time calendar and official-actual evidence above the M1
frozen weekly baseline.

The M2 contract provides stable event identity, explicit event-cluster
membership, consensus provenance, WAIT_OFFICIAL state, official actual/revision
evidence, numeric surprise versus consensus, and source-time conversion to UTC
plus WIB.

Official actual authority is restricted to explicit official source classes:
BLS, BEA, Census, Federal Reserve, U.S. Treasury, Department of Labor, or an
explicitly identified official publisher. Economic-calendar/consensus providers
may supply schedule and consensus evidence but cannot be promoted to official
actual authority.

M2 preserves these separations:

forecast != consensus != official actual
numeric surprise != BTC interpretation
calendar source != official publisher
source-local release time -> UTC causal time -> WIB operator display

Unknown or unpublished actual remains WAIT_OFFICIAL. No forecast, calendar-site
estimate, or consensus value is substituted into actual.

M2 is observational only. Transmission, rates/DXY/oil, BTC reaction timing and
catalyst acceptance remain MACRO-M3 scope. M2 event state is not yet consumed
by canonical Unified Market Context; that remains MACRO-M4.

## Weekly Macro transmission/reaction plane — v1.6

MACRO-M3 adds causal event reaction snapshots at:
T-24H, T-4H, T-1H, T-30M, T0, T+5M, T+15M, T+1H, T+4H.

M3 reuses BTC Spot/Futures evidence already collected by
SOP_ANALYSIS_DATA_PACKET_V2. It does not create a second Binance collector.

Each snapshot may preserve BTC price/returns, OI, funding, taker flow, spot
volume/RVOL, positioning, US2Y, US10Y, DXY, oil, technical acceptance,
source cutoffs, and freshness. Any evidence timestamp later than the snapshot
cutoff is rejected as look-ahead.

Priced-in and reaction classifications are policy-driven. Materiality thresholds
must be supplied explicitly; M3 does not hard-code a universal BTC/yield/DXY
threshold.

Reaction timing is separate from catalyst state. T+5M is immediate evidence,
T+15M initial acceptance/fade, T+1H primary intraday reaction authority, and
T+4H regime/weekly-path confirmation.

M3 remains observational:
decision_authority=NONE
ready_effect=NONE
execution_effect=NONE

Canonical CURRENT_MACRO_CONTEXT and Unified Market Context consumption remain
MACRO-M4 scope.

## Weekly Macro current-context integration — v1.7 / Unified Market Context 1.5.0

MACRO-M4 introduces SPOT_V4_CURRENT_MACRO_CONTEXT_V1 and integrates it
additively into SPOT_V4_UNIFIED_MARKET_CONTEXT_V1 schema 1.5.0.

One shared Current Macro Context is built per Unified BS market-context cycle
from the active frozen baseline plus the newest event/reaction evidence whose
timestamps are at or before the cycle cutoff. Future event/reaction evidence is
never backfilled.

Each Unified Market Context registry stores the full shared current_macro_context;
every opportunity row stores a bounded macro_context_ref containing:
- macro_context_id;
- macro_context_as_of;
- baseline_id;
- active_revision_id;
- event_state_id;
- reaction_snapshot_id;
- status/completeness/degradation evidence.

Macro availability is explicitly fail-open for the existing core market context.
AVAILABLE / STALE / UNAVAILABLE do not change the required BTC + coin closed-bar
+ relative-strength context_complete calculation. Stale/unavailable macro
evidence is exposed as degraded telemetry and may not fabricate missing facts.

The macro plane remains:
decision_authority=NONE
ready_effect=NONE
execution_effect=NONE

M4 does not add UI, alert routing, revision publishing, or accuracy scoring.


## Weekly Macro revision / reforecast bridge — v1.8

MACRO-M7 adds SPOT_V4_MACRO_REVISION_V1 and upgrades SPOT_V4_CURRENT_MACRO_CONTEXT_V1 to schema 1.1.0.

The frozen M1 baseline remains immutable. Operator/ChatGPT reasoning may publish only a new immutable revision in sequence: FROZEN_BASELINE → REVISION_1 → REVISION_2 → ...

Each revision binds its active baseline/week, revision number, parent revision identity/hash, source Macro Context identity/as-of, source event/reaction identity, operator reasoning provenance, path status, optional path overrides, and NONE authority fields.

The active pointer is mutable; revision bodies are not. Publishing a later revision never overwrites the baseline or an earlier revision.

REFORECAST_REQUIRED is conservative and observational. Explicit causal reaction evidence such as catalyst failure, negative-catalyst absorption, or rates/DXY catalyst conflict can request another operator reforecast. The system does not automatically convert that request into REBASE. path_status changes only after an operator-authored revision is validated and activated.

An active revision consumes only the exact event/reaction identities cited by that revision. Later causal reaction evidence may raise a new reforecast request. Future revisions are never backfilled into an earlier context.

Missing/ambiguous evidence remains unresolved rather than inferred. Macro revision and reforecast state remain additive telemetry: decision_authority=NONE, ready_effect=NONE, execution_effect=NONE.

M7 creates no candidate engine, READY owner, alert engine, service, timer, BE path, or LIVE-order path.


## Weekly Macro post-week accuracy audit — v1.9

MACRO-M8 adds SPOT_V4_MACRO_ACCURACY_AUDIT_V1 as a separated, immutable post-week audit.

The audit scores frozen baseline/revision predictions only against causal post-week realized evidence. It never rewrites the baseline, revisions, prior Current Macro Context, READY, Paper, Telegram, BE, or LIVE state.

Required metric families remain separate: DATA, TRANSMISSION, BTC_REACTION, and TECHNICAL_PATH. Every metric is coverage-aware and can be HIT, PARTIAL, MISS, INVALIDATED, or UNAVAILABLE. Missing forecast/evidence is UNAVAILABLE, never an inferred HIT/MISS.

An overall combined accuracy percentage is forbidden. Layer summaries expose coverage only and deliberately set combined_accuracy_pct=null.

Per-event audit retains predicted range, official actual where available, forecast error, predicted/actual DXY and yield direction, predicted/actual BTC path, path_status, explicit root_cause evidence, and source references.

Audit publication is immutable/idempotent and allowed only after baseline valid_until. A realized actual that conflicts with a verified official M2 actual fails closed.

M8 remains observational: decision_authority=NONE, ready_effect=NONE, execution_effect=NONE. No new trading shadow, service, timer, alert engine, candidate authority, READY authority, BE path, or LIVE-order path is created.


## Weekly Macro automation source verification — v1.10

MACRO-M9B introduces SPOT_V4_MACRO_WEEKLY_SOURCE_PACKET_V1.

M9B verifies weekly source evidence before any automated reasoning request. It
preserves the target calendar, historical evidence, BTC evidence reused from
SOP_ANALYSIS_DATA_PACKET_V2, rates/DXY/oil/equity evidence,
liquidity/institutional inputs, event clusters, provenance, freshness and
completeness.

Missing evidence is explicit, stale evidence is not upgraded, and future
evidence is rejected. Unresolved blocking weekend catalysts remain WAIT_SOURCE
until the configured deadline policy.

M9B does not reason, publish M1, modify Current Macro Context or alter BS
qualification. Authority remains NONE.


## Weekly Macro restricted reasoning bridge — v1.11

MACRO-M9C introduces immutable reasoning request/result contracts and a
deterministic M1 baseline-candidate extractor.

The bridge consumes only M9B evidence bound by exact packet/source-manifest
hash and cutoff. WAIT_SOURCE/FAIL_CLOSED packets are not eligible for
reasoning. PARTIAL input requires explicit authorization.

Provider output cannot introduce unknown source IDs or rewrite weekly calendar
identity/provenance. Existing M1 validation remains the final candidate
validator.

M9C creates no active baseline and has no decision/READY/execution authority.
M9D owns future publication and activation verification.


## Weekly Macro M9D activation boundary — v1.12

M9D publishes only an already validated M9C baseline candidate through the
existing M1 publisher.

The first candidate requires exact canary authorization. After publication,
M9D waits for valid_from and a natural Unified Market Context cycle, then
verifies M4 baseline identity, UMC additive-only policy and M5
presentation-only authority.

Hard identity/authority mismatches trigger pointer rollback. Missing/not-yet-
fresh downstream evidence remains a wait state.

M9D does not change candidate selection, READY, Paper, canonical Telegram, BE
or LIVE orders.


## Live presentation normalization — v1.12.1

Operator-facing market/macro timestamps must render in WIB (Asia/Jakarta).
Machine payload timestamps remain ISO-8601 and are not rewritten.

Weekly Macro regime arrays remain canonical machine data. The Live Monitor may
project a bounded human-readable form such as:

~~~text
Rates Restrictive · BTC Recovery · +1
~~~

without changing the underlying tokens, ordering, authority, candidate ranking,
blockers, READY, Paper, Telegram, BE or LIVE execution.

The full macro context remains presentation-only.

## Omitted weekend event reconciliation — v1.12.2

A frozen baseline remains immutable when a later audit discovers an omitted
weekend catalyst.

A reconciliation-only M2 event state may represent the newly verified official
event only when the event is absent from frozen M1, official actual provenance
is verified, and the effective event time is the first official observation
available to the system rather than an inferred earlier timestamp.

M3/M7 then consume post-observation evidence causally. Presentation, READY,
Paper, Telegram, BE and LIVE execution remain unchanged.


## M9E automatic official event state — v1.13.0

Macro event states may be scheduled from frozen M1 and populated automatically
at T0 from reviewed official-source adapters. Missing actuals remain
WAIT_OFFICIAL. Unsupported sources remain unresolved. No result may be inferred
from consensus, market price, calendar provider or another non-official source.
Authority remains NONE.


## 2026-10-06 — S6 causal RS-slope extension

Unified Market Context now exports short-horizon relative-strength change without adding per-symbol Binance requests. Existing Phase-2 coin/BTC candle fetches compute current and immediately-prior 15M/1H returns; the adapter derives `rs_slope_15m_pp` and `rs_slope_1h_pp` from coin-minus-BTC return change.

Static RS remains descriptive context. Negative static RS or negative RS slope alone does not create a BUY/SELL decision; the values are consumed downstream only as one evidence family in the fresh-entry momentum/flow guard.

## 2026-10-08 — A3 multi-horizon RS telemetry

Market Context may expose additive causal RS telemetry for
15M/1H/4H/24H and RS slope for 15M/1H/4H from the existing Spot closed-candle
collector. The extension does not create a decision gate by itself.

The prior relative_strength_complete gate remains unchanged; the broader
projection has its own relative_strength_multi_horizon_complete flag.
Missing projection fields remain unresolved/null rather than inferred.

Capital Rotation may consume this projection for research observability.
Its existing Live RS score continues to use the 1H RS field only until a
separate validated calibration/promotion change explicitly says otherwise.

Authority remains DECISION_AUTHORITY=NONE for the research projection, with
no READY/Paper/Telegram/BE/LIVE-order mutation.
