# SOP Analysis Packet V1

Status: **SOURCE IMPLEMENTED / READ-ONLY EXPORT CONTRACT**  
Change ID: `SOP_ANALYSIS_PACKET_V1`

## Authority boundary

```text
SOP_ANALYSIS_PACKET_V1
= READ-ONLY CONSUMER / EXPORTER
≠ READY OWNER
≠ ENTRY OWNER
≠ STRATEGY OWNER
≠ QUALIFICATION OWNER
≠ TARGET OWNER
≠ EXECUTION OWNER
```

There is no feedback path from an analysis packet into canonical BS decisions.

```text
CANONICAL BS DATA
├─ READY / frozen pre-entry snapshot
├─ point-in-time structure provenance
├─ point-in-time target intelligence
├─ exact macro context when available
└─ post-decision paper telemetry (UPDATE only)
        ↓
SOP_ANALYSIS_PACKET_V1
        ↓
JSON / text packet
        ↓
human / ChatGPT analysis
```

Forbidden reverse edges:

```text
SOP packet ─X→ READY
SOP packet ─X→ Strategy
SOP packet ─X→ Entry
SOP packet ─X→ Qualification
SOP packet ─X→ P2 research cohort
```

No systemd timer is installed. V1 is on-demand only.

## A1 — Source mapping

### DECISION_PACKET sources

| Packet field | Runtime source | Causal rule |
|---|---|---|
| identity / lane / lifecycle | `paper/ready_feed.json` exact `signal_id` | canonical READY row only |
| entry / invalidation | READY row + exact pre-entry frozen snapshot | exact parity |
| target ladder | READY row; frozen ladder fallback | no recomputation |
| profile | frozen target profile | read-only |
| CHoCH/BOS | READY `structure_provenance` | existing point-in-time provenance |
| 5m/15m/1h/4h S/R | READY target-intelligence point-in-time namespace | no new candle fetch |
| EMA13 hold | READY `ex_ante_features` | partial availability only |
| BTC / USDT.D / relative strength | exact detection-id macro registration only | all source timestamps <= decision_at |
| flow | existing causal READY fields only | missing fields remain null |
| SOP 10% | deterministic derived presentation attribute | no qualification authority |

The exact frozen source is:

```text
paper/frozen/P4F-*.json
version = SPOT_V4_FORWARD_PRE_ENTRY_FROZEN_SHADOW_P4_V1
outcome_fields_present_at_freeze = []
```

The implementation does **not** read `paper/settlements` or
`research/spot_v4_multi_strategy_paper_v1/signals` while building a
`DECISION_PACKET`.

The field name `p2_target_ladder` inside the P4F frozen artifact is an existing
target-ladder namespace. It is not the frozen P2 profile-validation cohort.
The exporter does not read any P2 profile/holdout/outcome artifact.

### UPDATE_PACKET sources

Post-decision monitoring is physically separated.

Source order:

1. exact `research/spot_v4_multi_strategy_paper_v1/signals/<signal_id>.json`;
2. otherwise exact P4F snapshot → `paper/settlements/<snapshot_id>.json`;
3. otherwise explicit `NO_POST_DECISION_SOURCE`.

Only UPDATE may expose lifecycle/outcome fields such as:

```text
MFE
MAE
TP reached
invalidation hit
post-decision lifecycle
```

An UPDATE packet declares:

```text
decision_feedback_allowed = false
can_feed_decision_packet = false
```

## A2 — Decision Packet

Exporter:

```text
scripts/spot_v4_sop_analysis_packet_v1.py
```

Example:

```bash
python3 scripts/spot_v4_sop_analysis_packet_v1.py decision \
  --runtime-root /home/coin_screener_v4_0_0_rc1_1 \
  --signal-id <SIGNAL_ID> \
  --output research/sop_analysis_packet_v1/packets/<SIGNAL_ID>.decision.json
```

Decision output is deterministic for identical canonical input. It contains no
generation timestamp. `packet_sha256` is derived from canonicalized packet
content.

If any forbidden outcome field appears inside the READY source, the exporter
fails closed with `DECISION_OUTCOME_LEAKAGE`.

Unavailable values are represented as:

```json
{
  "value": null,
  "availability": "NOT_AVAILABLE...",
  "source": null
}
```

Missing data is never synthesized as zero.

## A3 — Update Packet

Example:

```bash
python3 scripts/spot_v4_sop_analysis_packet_v1.py update \
  --runtime-root /home/coin_screener_v4_0_0_rc1_1 \
  --signal-id <SIGNAL_ID> \
  --decision-packet research/sop_analysis_packet_v1/packets/<SIGNAL_ID>.decision.json \
  --output research/sop_analysis_packet_v1/updates/<SIGNAL_ID>.update.json
```

The update packet keeps the Decision Packet SHA for lineage but cannot mutate or
feed it.

## A4 — SOP 10% view

`SOP_10PCT_CANDIDATE=YES` only when every point-in-time check is proven:

```text
canonical READY
AND entry quality is not chase
AND target ladder contains target >= +10% from entry_reference
AND structural room to +10% is open
AND no active resistance exists before +10%
AND causal MTF structure is valid
AND exact BTC/USDT.D context is available and not FAIL
AND opposing volume is contracting / no distribution blocker
```

Missing evidence fails the SOP presentation attribute closed. It does **not**
invalidate the underlying BS signal.

Percent basis is fixed:

```text
10% threshold = entry_reference * 1.10
room_to_10pct_pct_from_entry = 10.0
```

No moving current-price basis is used by Decision Packet.

View generation:

```bash
python3 scripts/spot_v4_sop_analysis_packet_v1.py view \
  --decision-packet <SIGNAL_ID>.decision.json \
  --output-json <SIGNAL_ID>.sop.json \
  --output-text <SIGNAL_ID>.sop.txt
```

The text/JSON view declares `telegram_send_allowed=false`. V1 does not send a
Telegram message.

## Flow telemetry

Derivative telemetry is optional. V1 does not make new Binance REST/WebSocket
calls.

Current local causal coverage:

```text
spot_volume_acceleration = available when present in READY ex-ante features
opposing_volume_contracting = available when present

rvol = null unless an exact existing source is added later
OI delta = null
taker ratio = null
funding = null
global long/short = null
top trader long/short = null
```

A later provider integration requires a separate reviewed source contract and
must preserve event-time causality.

## Binance boundary

Current Binance exchange filters remain execution-boundary metadata. This
exporter does not reinterpret `PRICE_FILTER`, `LOT_SIZE`,
`MIN_NOTIONAL`/`NOTIONAL` as trading-thesis inputs and performs no exchange
order action.

## Tests

`tests/test_spot_v4_sop_analysis_packet_v1.py` covers:

- entry/invalidation/generation/target parity;
- packet reproducibility;
- exact macro join and missing-source semantics;
- no synthetic flow values;
- fail-closed Decision Packet outcome leakage;
- proof that Decision Packet does not read settlement;
- isolated UPDATE outcome namespace;
- presentation-only SOP 10% view.

## Acceptance

```text
CANONICAL_BEHAVIOR_CHANGE = NO

READY_MUTATION = NO
STRATEGY_MUTATION = NO
PROFILE_MUTATION = NO
ENTRY_MUTATION = NO
QUALIFICATION_MUTATION = NO
TARGET_MUTATION = NO

P2_FROZEN_ARTIFACT_MUTATION = NO
P2_OUTCOME_READ = NO

LIVE_ORDER_MUTATION = NO
BE_AUTHORITY_MUTATION = NO

DECISION_PACKET_OUTCOME_LEAKAGE = 0
MISSING_SOURCE_VALUES_SYNTHESIZED = 0

TARGET_PARITY_WITH_CANONICAL = PASS
ENTRY_PARITY_WITH_CANONICAL = PASS
INVALIDATION_PARITY = PASS
GENERATION_ID_PARITY = PASS
PACKET_IS_REPRODUCIBLE = PASS

SYSTEMD_TIMER_ADDED = NO
TELEGRAM_SEND_ADDED = NO
```


## Deployment closeout — 2026-09-19

Implementation PR: **#135**  
Implementation merge SHA: `4840b458ababd0d34efe13a793d2c60a317bb024`

PR gates:

```text
Canonical Governance = PASS
Documentation Sync   = PASS
```

The exact merged exporter was deployed on-demand only to:

```text
/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_sop_analysis_packet_v1.py
```

Git/runtime source provenance:

```text
GIT_BLOB_EXPECTED = 54e39503def3c6fc6810bae5bdd66ce5d5f93089
RUNTIME_GIT_BLOB  = 54e39503def3c6fc6810bae5bdd66ce5d5f93089
RUNTIME_SHA256    = 1d21d3c79b6e156b8f91363bf955fedfeb371b94cada571fcd9e5a3cb43f2f99
RUNTIME_GIT_PARITY = PASS
```

No timer/service was installed:

```text
SPOT_TIMER_COUNT = 12
SOP_TIMER_COUNT  = 0
SYSTEMD_TIMER_ADDED = NO
```

### Runtime validation

At validation time `paper/ready_feed.json` contained zero current READY rows.
A request for an expired/non-current signal therefore failed closed with:

```text
READY_SIGNAL_MATCH_COUNT:0
```

This is intentional. V1 does not promote a research/canary checkpoint,
Telegram rendering or outcome-bearing lifecycle file into canonical READY
authority merely to reconstruct a Decision Packet after the rolling READY row
has disappeared.

A representative prior READY projection was copied into an isolated research
fixture solely to exercise the merged exporter against real plan bytes. The
fixture is validation evidence only and is not a production source. Exact
pre-entry P4F state was used for parity.

Representative validation:

```text
signal_id = V4R1-1e0d0432ea08b94d36
symbol    = MORPHOUSDT

DECISION_PACKET_OUTCOME_LEAKAGE = 0
ENTRY_PARITY_WITH_CANONICAL     = PASS
INVALIDATION_PARITY             = PASS
GENERATION_ID_PARITY            = PASS
TARGET_PARITY_WITH_CANONICAL    = PASS
PACKET_IS_REPRODUCIBLE          = PASS
MISSING_SOURCE_VALUES_SYNTHESIZED = 0

MARKET_AVAILABILITY = NOT_AVAILABLE_EXACT_JOIN
FUNDING_VALUE       = null
FUNDING_AVAILABILITY = NOT_AVAILABLE_NO_LOCAL_CAUSAL_SOURCE

SOP_10PCT_CANDIDATE = FALSE
SOP_REASONS         = btc_usdt_d_not_fail

VIEW_TELEGRAM_SEND_ALLOWED = FALSE
```

The MORPHO representative has a target above +10%, but the SOP view correctly
remains false because an exact causal BTC/USDT.D join was not available. Missing
market evidence is not reconstructed from later/current macro state.

UPDATE_PACKET was separately validated using an existing lifecycle signal:

```text
signal_id = MSP-fbcecec09e16b93c619b2e43
source_kind = MULTI_STRATEGY_SIGNAL_LIFECYCLE
can_feed_decision_packet = FALSE
p2_sources_read = FALSE
TP_REACHED = TP1,TP2,TP3,TP4
```

Outcome-bearing monitoring remains confined to UPDATE_PACKET.

### P2 isolation

Protected P2 checksums after deployment remain byte-identical:

```text
prereg receipt
99b5086cd9bb0cb92fa99b5ef8d48ed9e350f1ef23856d8b76b6175652dd7004

profile V2 tree
b4ecc734a23db8ecf36b02e47f6ae8e063cd86a7d1b4a1e855d26ad6a3ebcb61

independent holdout tree
9375263c3bff3191e50e97921288be2478f37823b8702a34a719dcef5cd7ed8f

point-in-time profile tree
ccdb670dd17d4f933c98eb2b326d8919be09d11671b0f5e54c05f550e129e234
```

```text
P2_FROZEN_ARTIFACT_MUTATION = NO
P2_OUTCOME_READ              = NO
```

P2 earliest legal evaluation remains `2026-09-20T00:00:00Z`
(`2026-09-20 07:00 WIB`).

### Runtime receipt

```text
/home/coin_screener_v4_0_0_rc1_1/research/sop_analysis_packet_v1/deployment_receipt.json
/home/coin_screener_v4_0_0_rc1_1/research/sop_analysis_packet_v1/latest.txt
```

VPS runtime venv does not contain pytest, so no dependency was installed merely
for validation. The source passed Python compile validation on deployment; the
development unit suite passed 7 tests, and VPS validation used direct functional
smokes of the merged exporter.

### Final acceptance

```text
CANONICAL_BEHAVIOR_CHANGE = NO

READY_MUTATION = NO
STRATEGY_MUTATION = NO
PROFILE_MUTATION = NO
ENTRY_MUTATION = NO
QUALIFICATION_MUTATION = NO
TARGET_MUTATION = NO

P2_FROZEN_ARTIFACT_MUTATION = NO
P2_OUTCOME_READ = NO

LIVE_ORDER_MUTATION = NO
BE_AUTHORITY_MUTATION = NO

DECISION_PACKET_OUTCOME_LEAKAGE = 0
MISSING_SOURCE_VALUES_SYNTHESIZED = 0

TARGET_PARITY_WITH_CANONICAL = PASS
ENTRY_PARITY_WITH_CANONICAL = PASS
INVALIDATION_PARITY = PASS
GENERATION_ID_PARITY = PASS
PACKET_IS_REPRODUCIBLE = PASS

SYSTEMD_TIMER_ADDED = NO
SPOT_TIMER_COUNT = 12

FINAL_STATUS = PASS_SOP_ANALYSIS_PACKET_V1
```
