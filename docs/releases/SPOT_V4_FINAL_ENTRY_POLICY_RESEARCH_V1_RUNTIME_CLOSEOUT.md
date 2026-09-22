# SPOT V4 — Final Entry Policy Research V1 Runtime Closeout

Status: **DEPLOYED / NATURAL FORWARD VERIFIED / RESEARCH-ONLY**

Date: 2026-09-22  
Repository: `Shingiwoo/bottrade-spot`

## Result

Phase 5 is operationally complete downstream of the Phase 1–4 research spine:

```text
SPOT_V4_UNIFIED_OPPORTUNITY_V1
        ↓
SPOT_V4_UNIFIED_MARKET_CONTEXT_V1
        ↓
SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1
        ↓
SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1
        ↓
SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1
```

Phase 5 converts Phase-4 lifecycle state into an explicit research entry-policy
candidate. It does not mutate canonical entry, READY, Paper, Telegram, BE, or
LIVE behavior.

## Git provenance

Implementation:

- PR #205
- deployed source SHA: `3862e42bb19217be4345552efdf7f14c90b7f27c`

Runtime Git blobs:

```text
screener_v33/spot_v4/final_entry_policy_research_v1.py
73afdeae23e1d4ff5f98c4649efa797380ffd1db

scripts/spot_v4_final_entry_policy_v1.py
5d6d5fa5796e2eab3cd1571bfbf390b76d358410

scripts/spot_v4_strategy_matrix_shadow_v1.py
b3daa08757591d51f62ed5e6019bf9bdaef6863e
```

Runtime Git-blob parity: **PASS 3/3**.

Runtime SHA256:

```text
module
2d0f088e846ef1a78c81bad43988bb9c1ed0aed98512dbd9d09fe2a8f8fc354c

runner
c9c30a082264f11ea8f766ea183d00e164197f5ccd8a1ec3bad96a779cf23ab4

strategy-matrix scheduler hook
eb316aded9688b94decbe011958dd982fb13f93c8e17dd74d9aecb43be8d6ca0
```

## Entry-policy contract

A Phase-5 entryable candidate requires a naturally opened post-activation
Phase-4 generation with:

- active research generation;
- live 15m thesis;
- complete Phase-3 geometry;
- accepted frozen generation geometry;
- micro invalidation guard CLEAR;
- no unresolved Phase-4 anti-chase rebase requirement.

The candidate entry reference is the frozen Phase-4 generation origin.

The candidate generation invalidation is the frozen 5m generation anchor.

The frozen 15m anchor remains a thesis invalidation reference and is not used
to silently widen the generation stop.

```text
STOP_WIDENING=FORBIDDEN
```

## Activation boundary

Activation watermark:

```text
2026-09-22T06:09:16.877497Z
```

Generations started before the watermark become:

```text
OBSERVE_PRE_ACTIVATION_GENERATION
```

They cannot become retroactive Phase-5 entry candidates.

This prevents deployment-time lookback from creating a synthetic entry.

## Phase-5 states

```text
WAIT_INTEGRITY
WAIT_GEOMETRY
WAIT_RETEST
WAIT_REQUALIFICATION
WAIT_REBASE
WAIT_THESIS_RESET
OBSERVE_PRE_ACTIVATION_GENERATION
ENTRYABLE_RESEARCH_CANDIDATE
```

Phase-4 mappings preserve lifecycle meaning:

- `WAIT_RETEST_CANDIDATE` → `WAIT_RETEST`
- `WAIT_REQUALIFICATION` → `WAIT_REQUALIFICATION`
- `WAIT_REBASE_CANDIDATE` → `WAIT_REBASE`
- `THESIS_INVALIDATED_RESEARCH` → `WAIT_THESIS_RESET`

Micro invalidation is not solved by automatic stop widening. It remains a
retest problem.

## Validation

Targeted Phase 1–5 regression:

```text
TOTAL = 50 / 50 PASS
```

Python compile: **PASS**.

The test environment reused an existing pytest venv plus runtime site-packages.
No package was installed into or removed from the active Spot runtime.

Pre-deploy/live-snapshot staging:

```text
Phase-4 IDs = 70
Phase-5 IDs = 70
identity parity = PASS

existing active generations:
OBSERVE_PRE_ACTIVATION_GENERATION = 20

ENTRYABLE_RESEARCH_CANDIDATE = 0

identical second cycle:
spurious events = 0
```

## Natural scheduler verification

No new Phase-5 timer or systemd unit was added.

Existing owner:

```text
spot-v4-strategy-matrix-shadow-v1.timer
enabled = YES
active  = YES
cadence = 5 minutes
```

Natural post-deploy cycle:

```text
start          = 2026-09-22T06:10:03Z
exit           = 2026-09-22T06:10:25Z
Result         = success
ExecMainStatus = 0
```

Phase 4 completed immediately before Phase 5 on the same natural scheduler
cycle.

Natural Phase-5 state:

```text
opportunities                     = 70
ENTRYABLE_RESEARCH_CANDIDATE      = 2
OBSERVE_PRE_ACTIVATION_GENERATION = 18
WAIT_GEOMETRY                     = 11
WAIT_REQUALIFICATION              = 18
WAIT_RETEST                       = 13
WAIT_THESIS_RESET                 = 8
```

Identity parity:

```text
Phase 4 IDs = 70
Phase 5 IDs = 70
P4 == P5    = PASS
```

The first two genuine post-activation natural research candidates were:

```text
BANANAS31USDT
generation = UG-15418527ccf1b4c4e518
origin     = 0.008071
5m anchor  = 0.00792
risk       ≈ 1.8709%
thesis risk≈ 2.9736%

RVNUSDT
generation = UG-35e18b4758bce12a484d
origin     = 0.00234
5m anchor  = 0.00231
risk       ≈ 1.2821%
thesis risk≈ 1.2821%
```

Both have `requires_final_qualification=true`. They are not canonical READY
signals.

Current event ledger at frozen acceptance:

```text
ENTRY_POLICY_INITIALIZED = 72
ENTRY_POLICY_STATE_CHANGED = 4
UNKNOWN_EVENT = 0
EXECUTION_EFFECT_EVENT = 0
```

The two additional initializations reflect current opportunity membership
changes between activation and the natural cycle; the current Phase-4/Phase-5
identity sets remain exactly 70/70.

## Causal / Binance boundary

Phase 5 performs no new exchange market-data fetch.

It consumes the exact Phase-4 snapshot and inherits the already enforced
Phase-3 causal 5m/15m closed-candle boundary.

Binance symbol execution filters such as price, quantity, and notional filters
remain execution/BE concerns. Phase 5 does not mutate its research candidate
to satisfy exchange order mechanics.

## Deferred authority

Phase 5 intentionally does not decide:

```text
Phase 6 = FINAL QUALIFICATION
Phase 7 = FINAL TARGET / EXIT PLAN
Phase 8 = CANONICAL BS PLAN + READY
```

Therefore:

```text
DECISION_AUTHORITY = NONE
EXECUTION_EFFECT   = NONE
SHADOW_ONLY        = YES
```

## Frozen acceptance evidence

VPS receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/
SPOT_V4_FINAL_ENTRY_POLICY_V1-20260922/
```

Frozen acceptance hashes before documentation-sync update:

```text
phase5.latest.json
a1b627113a2877f0822ee0c7f05a3fa3af669d718fa5d45093db334310e154e1

phase5.latest_summary.json
aaded7920c73c8200c074dd12c557a43a4dcf97dd28fe6d0666c7076d0fd2640

phase5.events.jsonl
b125ac1dbf77ca10db7a478934ebcc60380396762e0eeb5f315f12e4ba2cd434
```

Pre-documentation-sync receipt hashes:

```text
deploy.receipt.txt
5ac4d29bd167e283e29110fdd89e98f3f9d5ec3d43dddb8c1e0ed74060e3d9e5

manifest.json
4fb279de5f9ae40e195748ce093740ae1d8363f8d03c102ccae9c122984efc82
```

## Safety boundary

```text
OPPORTUNITY_MUTATION    = NO
MARKET_CONTEXT_MUTATION = NO
STRATEGY_MUTATION       = NO
ENTRY_MUTATION          = NO
INVALIDATION_MUTATION   = NO
READY_MUTATION          = NO
PAPER_MUTATION          = NO
TELEGRAM_MUTATION       = NO
BE_MUTATION             = NO
LIVE_ORDER_CHANGE       = NO

STOP_WIDENING           = FORBIDDEN
DECISION_AUTHORITY      = NONE
EXECUTION_EFFECT        = NONE
SHADOW_ONLY             = YES
```

## Verdict

```text
FINAL_VERDICT=PASS_CONTROLLED_DEPLOY

PHASE_1_STATUS=COMPLETE
PHASE_2_STATUS=COMPLETE
PHASE_3_STATUS=COMPLETE
PHASE_4_STATUS=COMPLETE
PHASE_5_STATUS=COMPLETE
```

Phase 5 is operationally closed. The next separate architecture boundary is
Phase 6 Final Qualification. Phase 6 is not implemented by this change.
