# SOP Analysis Packet V1.1 — Source Coverage Audit

Status: **PRE-IMPLEMENTATION AUDIT COMPLETE**
Audit date: **2026-09-19**
Runtime: /home/coin_screener_v4_0_0_rc1_1

## Population audited

    TOTAL MSP signals   = 329
    MACRO_SCALP_V1      = 181
    CONTINUATION_V4     = 148

No other strategy family was present in the current multi-strategy lifecycle history at audit time.

## Core field coverage

| Field | MACRO_SCALP_V1 | CONTINUATION_V4 |
|---|---:|---:|
| signal_id / symbol / decision_at | 181/181 | 148/148 |
| source identity | 181/181 | 148/148 |
| detection_id | 181/181 | 0/148 |
| generation_id | 0/181 | 148/148 |
| entry_reference / invalid_below | 181/181 | 148/148 |
| targets / targets_frozen_at / targets_sha256 | 181/181 | 148/148 |
| provenance | 181/181 | 148/148 |
| lane metadata | 157/181 | 101/148 |
| entry-type metadata | 157/181 | 101/148 |
| structure_provenance present | 162/181 | 101/148 |
| structure_provenance complete | 156/181 | 84/148 |

Older rows predate later provenance fields. V1.1 must not synthesize missing historical values.

## Macro Scalp causal source coverage

    Early Entry frozen registration  = 181 / 181
    Exact Macro Context registration = 181 / 181
    Causal Geometry V1.1 snapshot    =  76 / 181
    Rise Profile V3 registration     = 166 / 181
    Native owner provenance          =  51 / 181
    Telegram mapping                 = 175 / 181

Only evidence available at or before decision_at is eligible for DECISION_PACKET. Later research observers remain supplemental research and are not promoted to decision authority.

## Target authority audit

Target authority cannot be inferred from TP number.

Macro Scalp target rows:

    CANONICAL               = 181
    STRUCTURAL_OR_CANONICAL = 705
    RESEARCH_EXTENSION      = 923

Continuation V4 target rows:

    CANONICAL          = 148
    RESEARCH_EXTENSION = 1326

V1.1 therefore preserves level, label, raw_price, price, return_pct, rr, kind, source, and target_authority exactly.

## MINA reference

Signal MSP-929f5127e3770e2e3999e938:

    symbol           = MINAUSDT
    strategy         = MACRO_SCALP_V1
    strategy_version = 1.2.0-paper
    decision_at      = 2026-09-19T09:28:25.112747Z
    detection_id     = DET-3029a77e1ccc5750850e73d8
    lane             = FAST
    entry_reference  = 0.1130
    invalid_below    = 0.1107
    entry_type       = CURRENT_PRICE
    macro_regime     = BTC_NEUTRAL_USDTD_FALLING

MINA targets are TP1 CANONICAL and TP2–TP10 RESEARCH_EXTENSION. This is a property of this signal, not a global Macro Scalp rule.

The current MINA lifecycle file also has post-decision fill/MFE/MAE/TP-hit fields. Those are valid only for UPDATE_PACKET.

## Additional real signals sampled

    MSP-89065dea4a9050aa0c27e52c  MINAUSDT    MACRO_SCALP_V1
    MSP-fbcecec09e16b93c619b2e43  UNIUSDT     MACRO_SCALP_V1
    MSP-cae75051f6d0ad853d47ba7e  MANTAUSDT   CONTINUATION_V4
    MSP-eb07663e4d6ccf28088af0ef  ONDOUSDT    CONTINUATION_V4
    MSP-7db1cca8e4b1f96995b222f9  ARUSDT      MACRO_SCALP_V1
    MSP-1fd0177d7849bbff8600fa20  CTKUSDT     CONTINUATION_V4
    MSP-490b530853e539456f49d892  ACTUSDT     CONTINUATION_V4
    MSP-5cd2d80dfce02c0956271643  MORPHOUSDT  MACRO_SCALP_V1

## Root cause

The multi-strategy producer already creates a pristine signal before lifecycle processing:

    build_frozen_signal
      -> SignalStore.freeze
      -> Telegram READY
      -> apply_fill
      -> apply_1m_bar

The same signals/MSP-*.json file is later rewritten with lifecycle facts. Therefore V1.1 must freeze a separate immutable decision artifact at the original freeze boundary, not sanitize the later lifecycle file.

## V1.1 source policy

Prospective source:

    research/spot_v4_multi_strategy_paper_v1/decisions/MSP-<id>.json

The snapshot preserves the pristine frozen signal plus all available causal decision context. Macro Scalp captures exact Early Entry registration, exact Macro Context, observer price/time, full causal geometry, strategy plan, S/R, SMC and targets. Continuation captures the exact READY row used by the adapter.

Existing MSP rows created before V1.1 are not backfilled. If no immutable decision snapshot exists, Decision Packet fails closed with MSP_DECISION_SNAPSHOT_NOT_FOUND.

## Conclusion

The V1 blind spot is confirmed. V1.1 is a source-coverage/provenance extension only; no strategy, entry, qualification, target, READY-owner or execution policy change is required.
