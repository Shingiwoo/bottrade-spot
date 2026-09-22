# SPOT V4 Final Target / Exit Plan Research V1 — Runtime Closeout

**Status:** `PASS_CONTROLLED_DEPLOY`

**Date:** 2026-09-22

**Implementation PR:** #211

**Deployed source SHA:** `e64858cfbbd17fbb0187cc1f30527d7864689303`

**Runtime:** `/home/coin_screener_v4_0_0_rc1_1`

## 1. Scope closed

Phase 7 is now deployed as the research-only target/exit stage after Phase 6:

```text
Phase 1 — Unified Opportunity
→ Phase 2 — Unified Market Context
→ Phase 3 — Unified Invalidation
→ Phase 4 — Generation / Requalification
→ Phase 5 — Final Entry Policy
→ Phase 6 — Final Qualification
→ Phase 7 — Final Target / Exit Plan
→ Phase 8 — Canonical BS Plan / READY (still deferred)
```

No new timer was added. The existing Strategy Matrix research scheduler remains the owner.

## 2. Runtime blob parity

Exact deployed Git blobs:

```text
22647b903b688ede3717baea2d621bf7e05bb5f0
screener_v33/spot_v4/final_target_exit_plan_research_v1.py

d720776fe4e58fcf5936a5817718607cbb6d093d
scripts/spot_v4_final_target_exit_plan_v1.py

7ead7ba738422b28038f99b5766c2a19097d9d97
scripts/spot_v4_strategy_matrix_shadow_v1.py
```

Runtime `git hash-object` parity:

```text
PASS 3/3
```

Python compile:

```text
PASS
```

## 3. Regression

Targeted Phase 1–7 regression was rerun against the deployed runtime modules and the frozen branch test suite:

```text
88 passed
```

This includes opportunity, market context, invalidation, generation/requalification, final entry policy, final qualification, and Phase 7 target/exit contract tests.

## 4. Natural scheduler acceptance

The existing timer remained:

```text
spot-v4-strategy-matrix-shadow-v1.timer
active
enabled
```

Natural Phase 7 cycle 1:

```text
evaluated_at = 2026-09-22T09:40:33.460513Z
activation_watermark = 2026-09-22T09:40:33.460513Z
opportunities = 70
target_exit_research_candidates = 0
WAIT_FINAL_QUALIFICATION = 70
events_emitted = 70
```

Natural Phase 7 cycle 2:

```text
evaluated_at = 2026-09-22T09:45:43.387830Z
activation_watermark = 2026-09-22T09:40:33.460513Z
opportunities = 70
target_exit_research_candidates = 0
WAIT_FINAL_QUALIFICATION = 70
events_emitted = 0
```

Acceptance:

```text
ACTIVATION_WATERMARK_IMMUTABLE=YES
SPURIOUS_REPEAT_EVENTS=0
UNKNOWN_EVENT=0
EXECUTION_EFFECT_EVENT=0
```

The zero-candidate state is expected because Phase 6 had no `QUALIFIED_RESEARCH_CANDIDATE` in the accepted natural cycles. Phase 7 candidate construction is covered by targeted tests and will activate only when a fresh post-activation Phase 6 qualification appears.

## 5. Target contract

Phase 7 V1 uses the qualified entry and generation structural invalidation:

```text
risk_pct =
(entry - structural_invalidation) / entry * 100

minimum_tp1_pct =
max(
    4%,
    2 × risk_pct
)
```

For LONG, TP1 is normalized upward to the Binance Spot `PRICE_FILTER.tickSize` grid so normalization cannot reduce a valid minimum-edge target below the contract.

Later structural targets use downward tick normalization of an already-existing structural level.

Target count remains dynamic:

```text
FAST   max 3
MEDIUM max 5
SWING  max 10
absolute max = 10
```

Later targets require exact `opportunity_id + generation_id` causal evidence. Phase 7 V1 does not invent a fixed 4/8/12 synthetic ladder when structural target evidence is absent.

## 6. Exit contract

The default exit policy is intentionally fail-closed:

```text
FULL_TP1_V1
TP1 = 100%
runner = NO
trailing = NO
```

Existing research showed that the current Rise Profile labels are not reliable enough to become a hard router between normal 5M management and 1H major-mover breathing.

Therefore:

```text
RUNNER_BIASED
MAJOR_MOVER_1H_STRUCTURAL_RUNNER
NORMAL_CONTINUATION_5M_TRAIL

→ DEFERRED_POST_TP2_RUNNER_HORIZON_SELECTOR
```

Phase 7 does not silently promote descriptive profile labels into execution policy.

## 7. Binance Spot documentation check

The official Binance Developer documentation was checked again before deployment.

The documented `PRICE_FILTER` contract states that `tickSize` defines the allowed price interval. Phase 7 only uses this exchange metadata to normalize research target prices to the exchange grid.

Quantity constraints such as `LOT_SIZE.stepSize`, notional constraints, partial fills, and order routing remain execution/BE responsibilities.

Official documentation reviewed:

```text
https://developers.binance.com/docs/binance-spot-api-docs/filters
```

The reviewed filter documentation was marked last modified 2026-09-07.

## 8. Safety boundary

Frozen acceptance:

```text
DECISION_AUTHORITY=RESEARCH_ONLY
EXECUTION_EFFECT=NONE
SHADOW_ONLY=YES

OPPORTUNITY_MUTATION=NO
MARKET_CONTEXT_MUTATION=NO
STRATEGY_MUTATION=NO
ENTRY_MUTATION=NO
INVALIDATION_MUTATION=NO
TARGET_MUTATION=NO

READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO

BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO

CANONICAL_READY=DEFER_PHASE8
```

## 9. GitHub Actions note

The implementation PR's `Documentation Sync` and `Canonical Governance` runs failed before any workflow step executed.

Observed GitHub job metadata:

```text
runner_id = 0
steps = []
```

The PR remained mergeable. The repository-side requirements were also checked through the deployment review: documentation was updated, the change was declared `CANONICAL_BEHAVIOR_CHANGE: NO`, and no canonical sector authority was changed.

This is recorded as a CI runner/pre-job anomaly, not as a passing GitHub Action.

## 10. VPS acceptance artifacts

Frozen operational evidence:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
  SPOT_V4_FINAL_TARGET_EXIT_PLAN_V1-20260922T094033Z/
    deploy.receipt.txt
    manifest.json
    acceptance/
      phase7.latest.json
      phase7.latest_summary.json
      phase7.events.jsonl
```

Pre-deploy scheduler backup:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/backups/
  SPOT_V4_FINAL_TARGET_EXIT_PLAN_V1/
```

## 11. Final status

```text
PHASE_1_STATUS=COMPLETE
PHASE_2_STATUS=COMPLETE
PHASE_3_STATUS=COMPLETE
PHASE_4_STATUS=COMPLETE
PHASE_5_STATUS=COMPLETE
PHASE_6_STATUS=COMPLETE
PHASE_7_STATUS=COMPLETE

FINAL_VERDICT=PASS_CONTROLLED_DEPLOY
```

The next architecture phase is Phase 8 — canonical BS Plan / READY assembly. Phase 7 itself has no authority to create canonical READY.
