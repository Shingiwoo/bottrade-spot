# Spot V4 Unified Opportunity V1 — Phase 1 Closeout

Status: **PASS_CONTROLLED_DEPLOY**

Date: **22 September 2026**

## Scope completed

Phase 1 consolidates the two discovery/admission views into one research-only
opportunity registry:

```text
PURE BS selected scheduler set
+
Fresh Rotation Top-10
        ↓
SPOT_V4_UNIFIED_OPPORTUNITY_V1
        ↓
stable opportunity_id
+
source provenance
```

No strategy, entry, SL/TP, READY, paper execution, Telegram trade signal,
Bottrade-execute, or Binance LIVE authority was added.

## Git provenance

```text
PR #193  implementation
PR #194  runtime hook + bounded tail reader
PR #195  research artifact observability
DEPLOYED_MAIN_SHA=962869aa689ead51ae088e58345eb272f0d9f8c8
```

Runtime Git-blob parity:

| Runtime file | Git blob | Result |
|---|---|---|
| `screener_v33/spot_v4/unified_opportunity_v1.py` | `c638a1734490f236c2bb46c3ca8ac318de8c23e2` | PASS |
| `scripts/spot_v4_unified_opportunity_v1.py` | `0f7a16b0419503a4118382706020f9e38fe10c4b` | PASS |
| `scripts/spot_v4_strategy_matrix_shadow_v1.py` | `4331e0927550acab57d9804a5a6a757c4395c714` | PASS |

## Runtime scheduling

No dedicated privileged timer was added. The registry is a fail-open sidecar
after the existing `spot-v4-strategy-matrix-shadow-v1` research cycle.

```text
timer enabled = YES
timer active  = YES
service Result = success
service exit   = 0
cadence        = 5 minutes
```

## Validation

Targeted tests:

```text
core contract tests = 5 PASS
runner tests        = 4 PASS
```

The runner uses bounded EOF tail reads on the approximately 1.2 GB Pure-BS
scheduler ledger and tolerates a partial concurrent append. Live smoke
completed in approximately 0.54 seconds.

## Forward runtime evidence

Cycle 1:

```text
evaluated_at=2026-09-22T02:50:07.916813+00:00
Pure BS selected=60
Fresh Rotation Top-10=10
BOTH=1
PURE_BS_ONLY=59
FRESH_ROTATION_ONLY=9
UNION=69
events_emitted=0
```

Cycle 2:

```text
evaluated_at=2026-09-22T02:52:06.913732+00:00
Pure BS selected=60
Fresh Rotation Top-10=10
BOTH=1
PURE_BS_ONLY=59
FRESH_ROTATION_ONLY=9
UNION=69
events_emitted=0
```

Scheduled cycle 3 demonstrated source-provenance mutation without identity churn:

```text
evaluated_at=2026-09-22T02:55:06.601532+00:00
Pure BS selected=60
Fresh Rotation Top-10=10
BOTH=0
PURE_BS_ONLY=60
FRESH_ROTATION_ONLY=10
UNION=70
events_emitted=2
service Result=success
service exit=0
```

The two new events were exactly one new Fresh Rotation opportunity and one
source-provenance change. TKO moved from `BOTH` to `PURE_BS_ONLY` while
retaining the same opportunity identity:

```text
TKOUSDT
opportunity_id=UO-8fcbde46f417d503b817
BOTH → PURE_BS_ONLY
ID_PRESERVED=YES
```

Latest registry integrity:

```text
opportunities=70
unique opportunity_id=70

event ledger=71
event types:
  OPPORTUNITY_CREATED=70
  SOURCE_PROVENANCE_CHANGED=1

unknown event type=0
execution-effect event=0
```

## Safety closeout

```text
execution_effect=NONE
decision_authority=NONE
shadow_only=true
strategy_mutation=false
ready_mutation=false
paper_mutation=false
telegram_mutation=false
live_order_change=false
BE change=false
```

## Phase verdict

**Phase 1 — Unified Opportunity is complete.**

This is a discovery/admission consolidation layer only. The next architectural
step is Phase 2 (Market Context), and it must consume Unified Opportunity as
input without retroactively changing Phase-1 source provenance or identity.
