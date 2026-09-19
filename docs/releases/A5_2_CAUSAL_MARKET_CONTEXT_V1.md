# A5.2 — Source-Neutral Causal Market Context V1

Status: **IMPLEMENTED_VALIDATED_PENDING_DEPLOY**

## Problem

SOP Analysis Packet V1.1 forward evidence showed that MACRO_SCALP_V1 could expose exact causal BTC/USDT.D context through a detection identity, while a natural CONTINUATION_V4 sample was generation-owned and had no detection_id. The exporter therefore could not prove an exact causal join for that Continuation decision.

## Root cause

The market-context lookup contract was detection-centric while MSP READY ownership is multi-source:

```text
MACRO_SCALP_V1   -> source_identity_type=detection_id
CONTINUATION_V4  -> source_identity_type=generation_id
```

## A5.2 contract

A causal market context is now identified by:

```text
source_identity_type
source_identity
symbol
decision_at
```

Supported identity types are `detection_id` and `generation_id`.

For prospective CONTINUATION_V4 decisions, BTC Spot closed-bar context, coin-vs-BTC relative strength, and the latest causal USDT.D sample are captured **as-of the decision timestamp and before the immutable MSP decision snapshot is frozen**.

The immutable snapshot stores the causal market context. SOP Analysis Packet consumes only that embedded snapshot context. It does not query the current macro-registration tree to reconstruct a missing Continuation context.

## Fail-closed rules

```text
FUTURE_SOURCE_READ = forbidden
OUTCOME_SOURCE_READ = forbidden
RETROSPECTIVE_JOIN = forbidden
IDENTITY_MISMATCH = hard error
DECISION_AT_MISMATCH = hard error
LEGACY_CONTINUATION_WITHOUT_CONTEXT = NOT_AVAILABLE
```

A telemetry capture failure does not cancel or mutate the existing READY signal. The decision snapshot records market context unavailable and remains fail-closed for market-dependent analysis.

## Authority

```text
STRATEGY_CHANGE       = NO
ENTRY_CHANGE          = NO
QUALIFICATION_CHANGE  = NO
READY_CHANGE          = NO
TARGET_CHANGE         = NO
TELEGRAM_CHANGE       = NO
LIVE_ORDER_CHANGE     = NO
BE_AUTHORITY_CHANGE   = NO
EXECUTION_EFFECT      = NONE
```

## Implementation

- `screener_v33/spot_v4/causal_market_context_v1.py`
- `screener_v33/spot_v4/multi_strategy_paper.py`
- `scripts/spot_v4_multi_strategy_paper_v1.py`
- `scripts/spot_v4_sop_analysis_packet_v1.py`
- `tests/test_spot_v4_causal_market_context_v1.py`

The MSP decision snapshot schema is additively advanced from 1.0.0 to 1.1.0.

## Validation before PR

Staging regression:

```text
6 passed
future bar rejection = PASS
generation identity parity = PASS
pre-freeze context freeze = PASS
legacy Continuation retrospective fallback = FORBIDDEN/PASS
embedded causal context consumption = PASS
```

Read-only historical smoke used the existing ZRX Continuation decision only to validate the causal builder without mutating/backfilling that decision:

```text
symbol = ZRXUSDT
generation_id = SG-94cac13d3d39f3f3d1ee
decision_at = 2026-09-19T11:29:59.999Z
context_complete = true
macro_regime = BTC_NEUTRAL_USDTD_FALLING
btc_cutoff <= decision_at = PASS
coin_cutoff <= decision_at = PASS
usdt_sample_at <= decision_at = PASS
retrospective_join = false
future_source_read = false
```

This smoke is **not** historical snapshot backfill and is not counted as A5.3 natural forward evidence.

## P2 isolation

P2 protected artifacts are not inputs to A5.2. No P2 outcome is read and no frozen P2 artifact is mutated.

## Forward acceptance

A5.3 remains a prospective evidence step after deployment. A newly-created natural CONTINUATION_V4 snapshot must demonstrate:

```text
AVAILABLE_CAUSAL_SOURCE_JOIN_RATE = 100% for observed new Continuation sample(s)
RETROSPECTIVE_JOIN = 0
POST_DECISION_CONTEXT_READ = 0
```

No historical MSP snapshot will be rewritten to manufacture this evidence.
