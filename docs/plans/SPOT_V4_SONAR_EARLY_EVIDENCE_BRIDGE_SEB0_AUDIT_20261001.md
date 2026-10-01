# SPOT V4 — SONAR EARLY EVIDENCE BRIDGE SEB-0 AUDIT

Date: 2026-10-01  
Status: **SEB-0 COMPLETE / READ-ONLY AUDIT PASS**  
Repository: `Shingiwoo/bottrade-spot`

## 1. Scope and safety

This session executed only:

```text
SEB-0 — read-only HEMI/MOVR timeline audit
```

No production or trading mutation was performed.

```text
RUNTIME_CHANGE       = NO
SERVICE_RESTART      = NO
BS_GATE_CHANGE       = NO
READY_CHANGE         = NO
PAPER_CHANGE         = NO
TELEGRAM_CHANGE      = NO
BE_CHANGE            = NO
LIVE_ORDER_CHANGE    = NO
THRESHOLD_CHANGE     = NO
ANTI_CHASE_CHANGE    = NO
```

## 2. Source-of-truth verified

Git:

```text
main = 88dd0bac9abab32c99eb2ade56799887ff6a88ea
PR   = #561
plan = docs/plans/SPOT_V4_SONAR_EARLY_EVIDENCE_BRIDGE_REPAIR_PLAN_V1_20261001.md
```

Current production presentation remains intentionally pinned to the previously deployed exact SHA:

```text
presentation SHA = babb063955cbdb80d73413f0aa6bfe1f57460b62
receipt =
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_COMPARISON_NOSCROLL_EQUAL_MOVERS_V1-babb0639-20261001T081723Z/
deploy.receipt.txt

STAGE_PARITY   = 21/21 PASS
RELEASE_PARITY = 21/21 PASS
HTTP_ACCEPTANCE= PASS
BE_TIMERS_ENABLED = 0
```

The newer Git commits are documentation-only for the SEB repair plan and do not imply a runtime cutover.

The old checkout `/home/bottrade-spot-sync` was also inspected and is stale on a September branch. It is not used as current production provenance.

## 3. Methodology alignment

The audit follows the causal evidence rules frozen by the SEB plan and SOP V2.1:

- source timestamp and runtime availability must be distinguished;
- latest/current state must not be used to invent historical first detection;
- missing exact evidence is recorded as unavailable;
- future outcomes are not used to reconstruct earlier detections;
- external evidence remains non-authoritative.

Latest Binance Spot public-data documentation was also checked. Aggregate trade streams expose event time and trade time, and rolling-window streams expose event/statistics timestamps. Therefore the bridge can preserve event-time provenance without changing current BS authority.

## 4. HEMIUSDT causal fixture

External CoinSonar V2 evidence is present in:

```text
/home/coin_screener_v4_0_0_rc1_1/research/
spot_v4_external_intelligence_shadow_v1/events.jsonl
```

Verified events:

| WIB | event_id | price | micro move | flow | alerts | runtime fetched_at |
|---|---|---:|---:|---|---:|---|
| 17:35:09 | `7183fe6795a5d599815a7943` | 0.00648 | +1.7% / 5m | BUYS 66% | 1 | 17:39:25 |
| 17:50:45 | `d4cf144f2e71a5275e81fec8` | 0.00656 | +0.6% / 1m | BUYS 79% | 2 | 17:54:32 |
| 18:01:15 | `0fdf6a0680eb496e23af46b1` | 0.00662 | +0.8% / 1m | BUYS 67% | 3 | 18:09:32 |

Important causal distinction:

```text
external source observed_at
!=
runtime fetched_at
```

For the first HEMI event, recorded source-to-runtime ingestion lag is approximately 4m16s.

A later HEMI CoinSonar event also exists at 19:24:04 WIB after the alert counter reset. It is not used to rewrite the earlier 17:35 episode.

### Internal Micro Sonar limitation

Current Micro Sonar state contains:

```text
first_observed_at = 2026-09-26T09:59:24.506238Z
best_rank_1m      = 1
last_state        = MICRO_WATCH
```

but its retained `history` is a bounded rolling window and no event log exists in that component.

Therefore:

```text
HEMI internal first detection for the 2026-10-01 episode
= NOT AVAILABLE from Micro Sonar state alone
```

The September `first_observed_at` is symbol/observer lifetime provenance, not the current HEMI ignition episode.

Threshold-shadow registrations are also older symbol-level registrations and cannot be reinterpreted as the Oct-1 first-detection timestamp.

## 5. MOVRUSDT causal fixture

Verified CoinSonar sequence:

| WIB | event_id | price | micro move | flow | alerts | runtime fetched_at |
|---|---|---:|---:|---|---:|---|
| 11:46:59 | `9dbc583bc16b6100d55ca92b` | 2.131 | +2.2% / 1m | SELLS 53% | 4 | 12:10:01 |
| 11:57:26 | `ebfdd223a937770fcb534743` | 2.168 | +3.6% / 1m | BUYS 75% | 5 | 12:10:01 |
| 11:57:44 | `2aa0da4e3d75b315bbe4e162` | 2.201 | +1.5% / 18s | BUYS 61% | 6 | 12:10:01 |
| 11:59:44 | `4f5b49bdbaf37a4752b3f1a7` | 2.234 | +1.8% / 1m | BUYS 74% | 7 | 12:10:01 |
| 12:00:45 | `b2040c78703f4a4c5c9253f8` | 2.268 | +1.6% / 1m | BUYS 62% | 8 | 12:10:01 |
| 12:01:06 | `8b01c74b0d51cee1544bf63e` | 2.315 | +2.3% / 20s | BUYS 61% | 9 | 12:10:01 |
| 12:02:28 | `86814ee471c8974084615c9a` | 2.318 | +1.6% / 1m | BUYS 58% | 10 | 12:10:01 |
| 12:04:08 | `c8a0f0233a8e515d8233f279` | 2.321 | +1.8% / 1m | BUYS 55% | 11 | 12:10:01 |

The plan fixture is therefore correct about the repeated source-side acceleration sequence, with one correction preserved by the raw evidence: the first 11:46:59 event was **SELLS 53%**, not buy-dominant.

The runtime external-intelligence log first records the above batch with `fetched_at=12:10:01 WIB`. Therefore the eventual bridge must preserve both source event time and runtime ingestion/bridge availability. It must not claim that BS knew the 11:46 event at 11:46 merely because the Telegram post timestamp says so.

MOVR has additional later external events; these do not erase the earlier multi-hit episode.

### Internal state limitation

Micro Sonar currently stores symbol-level:

```text
first_observed_at = 2026-09-26T09:59:24.506238Z
last_state        = MICRO_WATCH
```

Threshold-shadow registration exists from 2026-09-29. Neither value is an Oct-1 episode-first timestamp.

Unified Attention currently retains MOVR as a continuing Pure-BS opportunity originating before Oct-1 and marks the current market state as highly extended. That continuity is useful current context but does not preserve the Oct-1 ignition sequence as an operator-readable episode.

Therefore:

```text
MOVR exact internal first detection for the Oct-1 acceleration episode
= NOT AVAILABLE from current retained Micro/Threshold state
```

## 6. Current visibility pipeline — exact gap

Current production presentation source code at exact deployed SHA `babb063...` was inspected.

### External Intelligence path

```text
External collectors
  -> spot_v4_external_intelligence_shadow_v1/latest.json
  -> GET /api/v2/external-intel
  -> presentation-only external-intel view
  -> STOP
```

The external endpoint validates:

```text
decision_authority = NONE
execution_effect   = NONE
```

and is not consumed by the Trade Decision Board source universe.

### Rotation / Decision Board path

The adapter currently builds `rotation_candidates` from:

```text
Fresh Rotation snapshot
+ exact Unified Opportunity
+ presentation-only reserve backfill
```

READY and OPEN rows are added separately.

The Trade Decision Board base rows are created from:

```text
rotation_candidates
+ ready_pending_positions
+ open_positions as rotation context
```

There is no `external_intel` source admission in the board builder.

### Internal Sonar path

The UI function `decisionSonarSupport(candidate)` reads current Sonar only **after a candidate row already exists**.

Therefore Internal Sonar currently acts as:

```text
annotation / ranking support on an existing candidate
```

not:

```text
candidate-source admission
```

A Sonar-only symbol cannot originate a Trade Decision Board row.

### Candidate Detail

Candidate Detail first resolves the selected symbol from:

```text
rotation_candidates
or
open_positions
or
ready_pending_positions
```

and only then joins current Sonar detail.

External intelligence is not causally joined into Candidate Detail.

Therefore an external-only symbol is not guaranteed to have a Candidate Detail path until it independently appears in the BS/rotation/plan universe.

## 7. Exact first visibility break

SEB-0 diagnosis:

```text
EXTERNAL COINSONAR EVENT
        |
        v
external intelligence shadow
        |
        v
/api/v2/external-intel
        |
        X  <-- FIRST EXACT HANDOFF BREAK
        |
Trade Decision Board candidate universe
```

A parallel internal limitation exists:

```text
MICRO / ATTENTION SONAR
        |
        v
current Sonar state
        |
        X  <-- not a candidate-source
        |
Trade Decision Board
```

Market Movers are also optional presentation telemetry and are not a Decision Board source universe.

This explains the operator symptom without changing any canonical trading rule:

```text
DETECTED
!=
BOARD-VISIBLE
!=
ACTIONABLE
!=
READY
```

## 8. SEB-0 acceptance verdict

```text
GIT_MAIN_VERIFIED              = PASS
RUNTIME_PRESENTATION_SHA       = babb063955cbdb80d73413f0aa6bfe1f57460b62
DEPLOYMENT_RECEIPT_VERIFIED    = PASS

HEMI_EXTERNAL_TIMELINE         = PASS
MOVR_EXTERNAL_TIMELINE         = PASS

HEMI_INTERNAL_FIRST_TIMESTAMP  = NOT_AVAILABLE_CAUSALLY
MOVR_INTERNAL_FIRST_TIMESTAMP  = NOT_AVAILABLE_CAUSALLY

SOURCE_TIME_VS_INGEST_TIME     = MUST_REMAIN_DISTINCT
EXTERNAL_TO_BOARD_HANDOFF_GAP  = CONFIRMED
INTERNAL_SONAR_ADMISSION_GAP   = CONFIRMED
CANDIDATE_DETAIL_EXTERNAL_JOIN = ABSENT
READY_AUTHORITY_DEFECT         = NO
THRESHOLD_DEFECT               = NOT ESTABLISHED
ANTI_CHASE_DEFECT              = NOT ESTABLISHED

SEB0_FINAL_STATUS = PASS_READ_ONLY_AUDIT
```

## 9. Required SEB-1 constraints

The next session may start **SEB-1 only**.

The Early Evidence Ledger must preserve at least three distinct clocks:

```text
source_observed_at
runtime_ingested_at / fetched_at
bridge_first_seen_at
```

and must not collapse them into one ambiguous `first_seen_at`.

It must also preserve:

```text
first detection
peak early state
current state
```

as separate fields.

Required fail-closed rule:

```text
if exact internal episode-first timestamp cannot be reconstructed
=> internal_first_seen_at = null / NOT_AVAILABLE
```

Do not:

- change thresholds;
- change anti-chase;
- change canonical gate;
- change READY;
- change PAPER;
- change Telegram;
- change BE;
- change live order behavior;
- use symbol-only identity as the final episode identity;
- rewrite source event time from later state;
- use later outcome/MFE to reconstruct earlier evidence.

Next exact task:

```text
SEB-1 — EARLY EVIDENCE LEDGER V1
```
