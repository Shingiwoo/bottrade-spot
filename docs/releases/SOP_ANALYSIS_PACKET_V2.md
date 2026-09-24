# SOP Analysis Packet V2 — Unified BS / Web UI Parity

Status: **IMPLEMENTED / VALIDATED / READ_ONLY**

## Purpose

SOP_ANALYSIS_PACKET_V2 provides an analysis/export interface over the exact
canonical snapshot consumed by the Unified BS Web UI.

It intentionally reuses the deployed Web adapter instead of rebuilding market,
rotation, READY, lifecycle, blocker, or PAPER logic independently.

```text
Unified BS persisted sources
        -> spot_v4_web.adapter.snapshot()
        -> SOP_ANALYSIS_PACKET_V2
```

This establishes data parity for analysis while preserving all decision and
execution boundaries.

## Surfaces

The full packet carries the exact Web snapshot, including:

- Fresh Rotation / Rotation Candidates
- Market Movers 1H / 4H / 24H
- Unified Opportunity identity
- BS development state and blocker chain
- Canonical READY count
- Open PAPER Positions
- READY-pending positions
- Observation monitoring
- Signal history / lifecycle
- lane, targets, TP progress, MFE and MAE when present in the Web snapshot

A bounded `symbol` view is available for focused analysis.

## Authority boundary

```text
READ_ONLY                    = YES
DECISION_AUTHORITY           = NONE
EXECUTION_EFFECT             = NONE
BS_DECISION_CHANGE           = NO
CANONICAL_READY_CHANGE       = NO
SIGNAL_LIFECYCLE_CHANGE      = NO
PAPER_EXECUTION_CHANGE       = NO
BE_MUTATION                  = NO
LIVE_ORDER_CHANGE            = NO
NEW_BINANCE_REQUEST          = NO
DECISION_FEEDBACK_ALLOWED    = NO
```

The packet fails closed if the Web snapshot reports decision authority,
execution effect, BE connection, legacy fallback, market-mover authority drift,
or invalid Fresh Rotation reserve identity.

## Runtime command

Full Web-parity packet:

```bash
python3 scripts/spot_v4_sop_analysis_packet_v2.py latest \
  --output research/sop_analysis_packet_v2/latest.json
```

Focused symbol view:

```bash
python3 scripts/spot_v4_sop_analysis_packet_v2.py symbol \
  --symbol MANTRAUSDT \
  --output research/sop_analysis_packet_v2/symbols/MANTRAUSDT.json
```

Default producer inputs:

```text
research root:
  /home/coin_screener_v4_0_0_rc1_1/research

Fresh Rotation:
  /home/market-intelligence-research/fresh_rotation_top10_latest.json

Web adapter:
  /home/coin_screener_v4_0_0_rc1_1/presentation/current/spot_v4_web/adapter.py
```

## Validation

Candidate validation on the production host:

```text
python compile                  = PASS
synthetic authority-boundary    = PASS
live Unified BS snapshot        = PASS
live symbol view MANTRAUSDT     = PASS
packet_version                  = SOP_ANALYSIS_PACKET_V2
web_model                       = SPOT_V4_CANONICAL_PRESENTATION_V1
web_status                      = FRESH
rotation_candidate_count        = 10
```

The host Python environments currently do not include pytest, therefore the
new pytest regression file is committed but candidate validation used
stdlib assertion smoke tests plus live runtime generation.

## Compatibility

SOP_ANALYSIS_PACKET_V1_2 remains unchanged for historical MSP decision/update
packets. V2 is the current Unified BS / Web parity analysis interface.
