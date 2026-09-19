# A5.2 — Source-Neutral Causal Market Context V1

Status: **DEPLOYED / PASS_A5_2_DEPLOYED**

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


## Deployment closeout

Implementation PR: **#140**  
Implementation merge SHA: **176e21f7496b3ab39b3eec7a9ddfb4d7fd3a9444**  
Rollback target: **9198c2290e9ee6a29a48886eb518fe79017d97bb**

Runtime deployment used exact merged source bytes for all four affected runtime files.

```text
RUNTIME_GIT_PARITY = PASS
SERVICE_RESTART = NO
SYSTEMD_TIMER_ADDED = NO
SPOT_TIMER_COUNT = 12
SOP_TIMER_COUNT = 0
```

Runtime SHA256:

```text
causal_market_context_v1.py
a6739af3b1ce64b17fb246c3b1a79ae43884a34dbbab0e57ee126b5b35f1887b

multi_strategy_paper.py
95150bbc4fff7963df8da97803b70dd8c1e387a9fbaea61330c68026e551f2c9

spot_v4_multi_strategy_paper_v1.py
f02b10afef1dd55aaacfd1ec3765909d6612e9c5ca17e9aeb64167b0efe84604

spot_v4_sop_analysis_packet_v1.py
be2c406711ae9e7ac4d9e09d204fc6a2946e0143efbf812e5550cb1e58d28992
```

The first natural scheduled cycle after deployment completed successfully and loaded:

```text
causal_market_context_model = SPOT_V4_CAUSAL_MARKET_CONTEXT_V1
causal_market_context_source_neutral = true
error_count = 0
decision_snapshot_error_count = 0
```

That cycle created no new Continuation signal, therefore A5.3 prospective natural evidence remains intentionally:

```text
WAIT_NATURAL_CONTINUATION_SAMPLE
```

No backfill is permitted to manufacture the sample.

Legacy ZRX remains unchanged:

```text
signal_id = MSP-579cd90373c2dd7fb522b51d
snapshot_sha256 = 0306414a95001d922fac0281859f9393ee75df42d7678dabc1e76b28194d385b
historical_backfill = false
packet market availability = NOT_AVAILABLE_EXACT_JOIN
join semantics = NO_RETROSPECTIVE_FALLBACK
```

Macro Scalp backward compatibility was revalidated from its embedded pre-freeze macro context.

P2 protected hashes remained byte-identical and P2 outcome read remained **NO**.

Runtime receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/a5_2_causal_market_context_v1/deployment_receipt.json
```

Final A5.2 status:

```text
PASS_A5_2_DEPLOYED
```


## A5.3 natural forward evidence closeout

A natural CONTINUATION_V4 sample was created after A5.2 deployment:

```text
MSP-bbdcc7e5f690e64c98af6776
CELRUSDT
decision_at = 2026-09-19T19:14:59.999000Z
generation_id = SG-eda8bc29d7a2e4561707
```

Acceptance result:

```text
observed natural Continuation V2 samples = 1
AVAILABLE_CAUSAL_SOURCE_JOIN = 1 / 1 = 100%
RETROSPECTIVE_JOIN = 0
POST_DECISION_CONTEXT_READ = 0
TARGET_PARITY = PASS

A5_3_STATUS = PASS_NATURAL_FORWARD_EVIDENCE_N1
```

No historical backfill was performed. This closes the A5.3 causal-capture implementation evidence only; it is not trading-performance evidence.

Detailed evidence: `docs/releases/A5_3_CAUSAL_MARKET_CONTEXT_FORWARD_EVIDENCE.md`.
