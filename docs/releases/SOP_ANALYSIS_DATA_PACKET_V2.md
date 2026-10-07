# SOP Analysis Data Packet V2 — Canonical SOP V2 Requirements

Status: **IMPLEMENTED / READ_ONLY / DATA-ONLY**

## Purpose

`SOP_ANALYSIS_DATA_PACKET_V2` is the canonical analysis-data interface derived
directly from `SOP-ANALISIS-CRYPTO-v2.0.md` and its 24 Sep 2026 precision
addendum.

The architecture is:

```text
SOP-ANALISIS-CRYPTO-v2.0.md
        ↓
defines DATA REQUIREMENTS
        ↓
Binance live + public market sources
        +
Unified BS/VPS read-only context
        ↓
SOP_ANALYSIS_DATA_PACKET_V2
        ↓
assistant reasoning / analysis
        ↓
FORMAT ANALISIS STANDARD V2
```

The packet is **not** a decision engine. It supplies evidence and explicitly
marks evidence that is missing, partial, requires reasoning, or requires
external verification.

## Source policy

Primary live market data:

- Binance Spot public API
- Binance USD-M Futures public API

Public market context:

- CoinGecko global metrics for BTC.D / ETH.D / USDT.D when available

Supplemental context:

- Unified BS / Web UI snapshot from the production VPS
- Fresh Rotation / Market Movers / Unified Opportunity / canonical READY /
  PAPER lifecycle context when present

External enrichment remains required for:

- current macro / scheduled risk events
- fresh token-specific catalysts and token impact
- exact Astro / BaZi / lunar / planetary claims

If an external requirement is unavailable it is emitted as
`UNAVAILABLE` or `REQUIRES_EXTERNAL_VERIFICATION`; the packet never invents
the missing value.

## Direct SOP V2 requirement map

The schema requires these top-level analysis-data sections, in canonical order:

1. `market_regime`
2. `candidate_stage_inputs`
3. `fundamental_catalyst`
4. `technical_smc`
5. `relative_strength_vs_btc`
6. `flow_positioning`
7. `entry_quality_inputs`
8. `astronacci_inputs`
9. `astro_bazi`
10. `magnitude_inputs`
11. `hyper_pump_inputs`
12. `target_inputs`
13. `invalidation_inputs`

Technical / SMC contains the required timeframe order:

```text
D1 → 12H → 8H → 6H → 4H → 1H → 15M → 5M
```

Flow attempts to collect:

- volume / RVOL
- OI 1H / 8H / 24H
- 72H OI history as an input for OI-since-base reasoning
- current funding
- global long/short
- top-trader account ratio
- top-trader position ratio
- taker buy/sell ratio
- spot-vs-futures volume / taker comparison
- spot order-book depth

The packet deliberately does **not** declare a canonical price base from the
lowest OI point. It exposes that point as evidence and leaves price/OI base
alignment to analysis reasoning.

## Runtime command

```bash
python3 scripts/spot_v4_sop_analysis_data_packet_v2.py symbol \
  --symbol DYMUSDT \
  --output research/sop_analysis_data_packet_v2/DYMUSDT.json
```

The producer is on-demand only. No scheduler is required.

Use `--no-unified-bs` only when a pure Binance/public packet is desired.

## Authority boundary

```text
READ_ONLY                  = YES
DATA_ONLY                  = YES
REASONING_AUTHORITY        = ASSISTANT
DECISION_AUTHORITY         = NONE
EXECUTION_EFFECT           = NONE
BS_DECISION_CHANGE         = NO
CANONICAL_READY_CHANGE     = NO
SIGNAL_LIFECYCLE_CHANGE    = NO
PAPER_EXECUTION_CHANGE     = NO
BE_MUTATION                = NO
LIVE_ORDER_CHANGE          = NO
DECISION_FEEDBACK_ALLOWED  = NO
RUNTIME_MARKET_FETCH       = YES, PUBLIC READ ONLY
```

Unified BS is always marked `SUPPLEMENTAL_CONTEXT_ONLY`.

## Compatibility

The earlier `SOP_ANALYSIS_PACKET_V2` remains a historical/read-only
**Unified Web parity export**. It is no longer the canonical data contract for
full SOP V2 analysis.

New analysis should use:

```text
SOP_ANALYSIS_DATA_PACKET_V2
schema_version = 2.1.0
packet_class   = SOP_V2_DATA_REQUIREMENTS_PACKET
```

The old packet may still be used as one supplemental upstream source.

## Completeness behavior

Each SOP section reports one of:

- `COMPLETE`
- `PARTIAL`
- `UNAVAILABLE`
- `REQUIRES_REASONING`
- `REQUIRES_EXTERNAL_VERIFICATION`

The packet contains an explicit completeness matrix and an
`external_enrichment_requests` list.

This is intentional: completeness must be visible rather than replaced by
implicit assumptions.


## Production deployment closeout — 2026-09-25

Exact merged/deployed implementation SHA:

```text
b16ef7cfb142730a03c8542deb595d7941f60a54
```

Runtime acceptance:

```text
FINAL_STATUS                 = PASS_SOP_ANALYSIS_DATA_PACKET_V2_DEPLOYED
RUNTIME_BLOB_PARITY          = PASS
PYTHON_COMPILE               = PASS
RUNTIME_ASSERTIONS           = PASS
JSONSCHEMA_VALIDATE          = PASS (pre-merge production-host candidate)
LIVE DYMUSDT                 = PASS
LIVE POLUSDT                 = PASS
LIVE ALICEUSDT               = PASS
TECHNICAL TF COVERAGE        = D1/12H/8H/6H/4H/1H/15M/5M
RS                           = COMPLETE
OI                           = COMPLETE
FUNDING                      = COMPLETE
POSITIONING                  = COMPLETE
TAKER                        = COMPLETE
SPOT VS FUTURES              = COMPLETE
ORDER BOOK                   = COMPLETE
BTC.D / USDT.D CONTEXT       = COMPLETE
SOURCE ERRORS                = 0
```

The three intentionally non-complete sections are explicit by design:

- `market_regime = PARTIAL` because macro / broad-market research may require external enrichment
- `fundamental_catalyst = REQUIRES_EXTERNAL_VERIFICATION`
- `astro_bazi = REQUIRES_EXTERNAL_VERIFICATION`

They are not silently inferred.

Runtime paths:

```text
/home/coin_screener_v4_0_0_rc1_1/app/screener_v33/spot_v4/sop_analysis_data_packet_v2.py
/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_sop_analysis_data_packet_v2.py
/home/coin_screener_v4_0_0_rc1_1/research/sop_analysis_data_packet_v2/
/home/coin_screener_v4_0_0_rc1_1/research/sop_analysis_data_packet_v2/deployment_receipt.json
```

No scheduler was installed. The producer remains on-demand to avoid unnecessary
system and exchange load.

Safety boundary:

```text
READ_ONLY                  = YES
DATA_ONLY                  = YES
REASONING_AUTHORITY        = ASSISTANT
DECISION_AUTHORITY         = NONE
EXECUTION_EFFECT           = NONE
LIVE_ORDER_CHANGE          = NO
DECISION_FEEDBACK_ALLOWED  = NO
```


## S1 analytical adapter — 2026-09-25

The canonical packet may now be additively enriched by
`SOP_V2_ANALYTICAL_ADAPTER_V1`.

Architecture:

```text
live/public SOP data requirements
        +
Unified BS supplemental context
        ↓
SOP_ANALYSIS_DATA_PACKET_V2
        +
frozen A3/F2 PRECALIBRATION research evidence
        ↓
five section-local analytical_research blocks
        ↓
assistant reasoning
        ↓
FORMAT ANALISIS STANDARD V2
```

Only these sections may receive S1 research evidence:

```text
candidate_stage_inputs
magnitude_inputs
target_inputs
hyper_pump_inputs
invalidation_inputs
```

The adapter does not alter existing section status/verdict/input values and
does not read A2 outcomes. It cannot set final stage, canonical TP, final
magnitude, hyper phase/status, or selected invalidation.

See:
`docs/releases/SPOT_V4_SOP_V2_ANALYTICAL_ADAPTER_S1.md`.


## V2.2 Sonar handoff upgrade — 2026-09-30

Status: IMPLEMENTED / PREDEPLOY VALIDATION

    packet_version = SOP_ANALYSIS_DATA_PACKET_V2
    schema_version = 2.2.0
    packet_class   = SOP_V2_1_DATA_REQUIREMENTS_PACKET
    requirements  = SOP-ANALISIS-CRYPTO-v2.1.md

V2.2 fixes an analysis-handoff gap without changing Sonar detection or trading
authority. New blocks are sonar_context and sonar_transition.

Sources are existing persisted causal artifacts only: Micro Sonar, Unified
Attention Sonar, FAST Strength Ingress, Major-Mover Precursor, Sonar FAST
Qualification, and Sonar Entry Decision / Fresh Registry.

The runner remains on-demand and adds no scheduler. Missing/stale detail stays
explicitly unavailable/null and is never reconstructed from later outcomes.

MOVR/ARK are regression fixtures for the handoff contract. MOVR verifies
repeated fresh-strength episodes and SECOND_LEG/revalidation evidence can reach
assistant reasoning. ARK verifies earlier ignition/Market-Mover evidence remains
auditable while stale live flow/RS/execution detail is not falsely treated as
current.

The S1 Analytical Adapter accepts both historical 2.1.0 and current 2.2.0 base
packets and preserves both Sonar blocks byte/value-equivalent.

No Sonar detector/capacity, READY, PAPER, Telegram, BE, or live-order change is
introduced.


## V2.2 production activation closeout — 2026-09-30

Status: PRODUCTION ACTIVE / EXACT-SHA CUTOVER PASS

Merged and deployed source SHA: da590e3e97a7219cf13ac24c8cb9345b5ecad656 (PR #521).

Runtime files:

- /home/coin_screener_v4_0_0_rc1_1/app/screener_v33/spot_v4/sop_analysis_data_packet_v2.py
- /home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_sop_analysis_data_packet_v2.py
- /home/coin_screener_v4_0_0_rc1_1/app/screener_v33/spot_v4/sop_v2_analytical_adapter_v1.py

Runtime SHA256 parity: PASS. py_compile: PASS.

Production acceptance:

- MOVRUSDT: analysis_ready=true, source_errors=0, sonar detected, REACCEL lane, MARKET_MOVER_CONFIRMED, 15M structure PASS, 5M execution PASS, flow PASS.
- ARKUSDT: analysis_ready=true, source_errors=0, sonar detected, MARKET_MOVER_CONFIRMED, 15M structure PASS, 5M execution PASS, flow PASS.
- S1 adapter with Data Packet 2.2.0: PASS; A2 outcome read remains false.

Deployment receipt:
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SOP_ANALYSIS_DATA_PACKET_V2_2-da590e3e-20260930T084038Z/deploy.receipt.txt

Rollback:
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SOP_ANALYSIS_DATA_PACKET_V2_2-da590e3e-20260930T084038Z/rollback.sh

No service/timer restart, no new scheduler, no Sonar detector/capacity change, and no READY/PAPER/Telegram/BE/LIVE-order mutation.
---

## 2026-10-07 — V2.1 RSI/MACD multi-TF momentum contract completion

Session 4 adds the mandatory SOP v2.1 momentum block to SOP_ANALYSIS_DATA_PACKET_V2 schema 2.2.0.

technical_smc now requires momentum_status, momentum for D1/12H/8H/6H/4H/1H/15M/5M, and momentum_contract.

Each TF carries RSI14, RSI slope, MACD(12,26,9) line/signal/histogram, previous histogram, histogram slope, zero-line state, and closed-candle authority.

Live candles are provisional/developing only and are excluded from authoritative momentum calculations using Binance close_time.

Decision authority remains NONE, execution effect remains NONE, and all_timeframes_must_agree remains false.

Research validation: 32/32 targeted tests PASS plus a read-only BTCUSDT live smoke packet with all eight momentum TF complete.
