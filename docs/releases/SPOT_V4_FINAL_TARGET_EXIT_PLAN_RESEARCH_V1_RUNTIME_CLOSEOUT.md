# SPOT V4 Final Target / Exit Plan Research V1 — Final Clean Closeout

**Status:** `PASS_PHASE7_CLEAN_CLOSEOUT`

**Date:** 2026-09-22

**Implementation PR:** #211  
**Runtime closeout PR:** #212  
**ExchangeInfo fail-closed hardening PR:** #213

**Final deployed Phase 7 source SHA:** `55a2187761567cf72812e52cd84cd2c9d038f5b8`

**Runtime:** `/home/coin_screener_v4_0_0_rc1_1`

## 1. Scope

Phase 7 is complete as the research-only target/exit stage after Phase 6:

```text
Phase 1 — Unified Opportunity
→ Phase 2 — Unified Market Context
→ Phase 3 — Unified Invalidation
→ Phase 4 — Generation / Requalification
→ Phase 5 — Final Entry Policy
→ Phase 6 — Final Qualification
→ Phase 7 — Final Target / Exit Plan
```

Phase 8 is **not started by this closeout**.

No new timer was added. The existing Strategy Matrix research scheduler remains the owner.

## 2. Final runtime blob parity

Exact deployed Git blobs:

```text
22647b903b688ede3717baea2d621bf7e05bb5f0
screener_v33/spot_v4/final_target_exit_plan_research_v1.py

c8d555b866b9c131ec5d310510a2d61f3f665d78
scripts/spot_v4_final_target_exit_plan_v1.py

7ead7ba738422b28038f99b5766c2a19097d9d97
scripts/spot_v4_strategy_matrix_shadow_v1.py
```

Runtime parity:

```text
PASS 3/3
```

Python compile:

```text
PASS
```

## 3. Final regression

Full Phase 1–7 regression was rerun against the final runtime and exact current Git tests:

```text
89 passed
```

Phase-7-specific target/exit + runner regression:

```text
19 passed
```

This includes the public Binance `exchangeInfo` outage path.

## 4. ExchangeInfo fail-closed hardening

The final runner no longer allows a temporary public Binance metadata failure to crash Phase 7.

Contract:

```text
exchangeInfo available
→ use PRICE_FILTER.tickSize

exchangeInfo unavailable
→ exchange_info_status = DEGRADED_FAIL_CLOSED
→ tick-size metadata is not synthesized
→ qualified row = WAIT_TARGET_EXECUTABILITY_METADATA
→ runner exit = success
→ no target generated on an unknown price grid
```

The synthetic outage regression passed.

## 5. Natural scheduler acceptance after final hardening

The existing timer remained:

```text
spot-v4-strategy-matrix-shadow-v1.timer
active
enabled
```

Post-hardening natural cycle 1:

```text
evaluated_at = 2026-09-22T10:20:31.647064Z
service Result = success
ExecMainStatus = 0
exchange_info_status = PASS
```

Post-hardening natural cycle 2:

```text
evaluated_at = 2026-09-22T10:25:31.535083Z
service Result = success
ExecMainStatus = 0
exchange_info_status = PASS
```

Natural cohort at closeout:

```text
opportunities = 70
target_exit_research_candidates = 0
WAIT_FINAL_QUALIFICATION = 70
```

Zero natural candidates is expected because Phase 6 had no fresh `QUALIFIED_RESEARCH_CANDIDATE` in those cycles.

Observed lifecycle events in the natural ledger were only:

```text
FINAL_TARGET_EXIT_INITIALIZED
FINAL_TARGET_EXIT_STATE_CHANGED
```

Integrity:

```text
UNKNOWN_EVENT = 0
NON_NONE_EXECUTION_EFFECT = 0
READY_MUTATION_EVENT = 0
PAPER_MUTATION_EVENT = 0
TELEGRAM_MUTATION_EVENT = 0
BE_MUTATION_EVENT = 0
LIVE_ORDER_CHANGE_EVENT = 0
```

Natural state-change events are allowed because upstream opportunity/generation identity can change between five-minute cycles.

## 6. End-to-end target integration smoke

Because the accepted natural cohort contained zero Phase-6-qualified candidates, a separate **isolated synthetic integration smoke** was run through the exact deployed Phase 7 runner.

The fixture used:

```text
symbol = BTCUSDT
entry = 100000
structural invalidation = 98000
risk = 2%
room = 12%
lane = FAST
```

The runner used live public Binance Spot exchange metadata and produced:

```text
exchange_info_status = PASS
target_exit_status = TARGET_EXIT_PLAN_RESEARCH_CANDIDATE
target_exit_complete = true

PRICE_FILTER.tickSize = 0.01

TP1 = 104000
TP1 return = 4.0%
TP1 RR = 2.0

exit policy = FULL_TP1_V1
```

A second run against the exact same frozen input emitted:

```text
STATIC_REPEAT_EVENTS = 0
```

The smoke state is isolated under SentinelX staging and never feeds BS/Paper/Telegram/BE.

## 7. Target contract

Phase 7 uses the qualified entry and frozen generation structural invalidation:

```text
risk_pct =
(entry - structural_invalidation) / entry × 100

minimum_tp1_pct =
max(
    4%,
    2 × risk_pct
)
```

For LONG, TP1 is normalized upward to the Binance Spot `PRICE_FILTER.tickSize` grid so normalization cannot reduce the minimum-edge contract.

Later structural targets are normalized downward to the existing exchange price grid.

Target count remains dynamic:

```text
FAST   max 3
MEDIUM max 5
SWING  max 10
absolute max = 10
```

Later targets require exact `opportunity_id + generation_id` causal evidence. Phase 7 does not invent a fixed synthetic 4/8/12 ladder when structural evidence is absent.

## 8. Exit contract

Default exit policy remains deliberately fail-closed:

```text
FULL_TP1_V1
TP1 = 100%
runner = NO
trailing = NO
```

Current Rise Profile evidence is not promoted into an unsupported hard router.

These remain explicitly deferred:

```text
RUNNER_BIASED
MAJOR_MOVER_1H_STRUCTURAL_RUNNER
NORMAL_CONTINUATION_5M_TRAIL

→ DEFERRED_POST_TP2_RUNNER_HORIZON_SELECTOR
```

No automatic stop widening is introduced.

## 9. Binance documentation verification

Official Binance Developer documentation was rechecked during the final hardening.

The documented `PRICE_FILTER` contract states that `tickSize` is the allowed price interval. Phase 7 uses only this public exchange metadata for research target price-grid normalization.

Quantity sizing, `LOT_SIZE.stepSize`, notional rules, partial fills, and order construction remain BE/execution concerns.

Reference:

```text
https://developers.binance.com/docs/binance-spot-api-docs/filters
```

The reviewed documentation was marked last modified 2026-09-07.

## 10. Documentation Sync and Canonical Governance validation

GitHub-hosted workflow jobs for PRs #207 through #213 were observed ending before any workflow step started. Current failed jobs expose no workflow steps, matching the same pre-existing repository CI runner anomaly from Phase 6.

This is not accepted as a PASS GitHub Action.

The exact repository check logic was therefore evaluated separately against the Phase 7 changes.

Documentation Sync equivalent:

```text
MATERIAL_CHANGE = TRUE
REQUIRED_DOCS = CHANGELOG.md
MISSING_DOCS = none
DOCUMENTATION_SYNC_EQUIVALENT = PASS
```

Canonical Governance equivalent:

```text
required sectors missing = none
sector docs missing = none
registry schema = 1.0.0
global invariant markers = PASS
PR manifest fields missing = none
CANONICAL_BEHAVIOR_CHANGE = NO
CANONICAL_GOVERNANCE_EQUIVALENT = PASS
```

The hosted-runner condition is classified as:

```text
PREEXISTING_EXTERNAL_CI_INFRA_ANOMALY
PHASE7_DEFECT = NO
```

## 11. Safety boundary

Final Phase 7 acceptance:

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
PHASE8_STARTED=NO
```

## 12. Final frozen acceptance

Final acceptance root:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_FINAL_TARGET_EXIT_PLAN_V1-FINAL-20260922T102031Z/
```

It contains:

```text
deploy.receipt.txt
manifest.json

acceptance/
  phase7.natural.latest.json
  phase7.natural.latest_summary.json
  phase7.natural.events.jsonl
  phase7.synthetic.latest.json
  phase7.synthetic.latest_summary.json
  phase7.synthetic.events.jsonl
  governance_validation.json
  regression.txt
```

Final operational verdict:

```text
FINAL_VERDICT=PASS_PHASE7_CLEAN_CLOSEOUT

PHASE_1_STATUS=COMPLETE
PHASE_2_STATUS=COMPLETE
PHASE_3_STATUS=COMPLETE
PHASE_4_STATUS=COMPLETE
PHASE_5_STATUS=COMPLETE
PHASE_6_STATUS=COMPLETE
PHASE_7_STATUS=COMPLETE
PHASE_8_STATUS=NOT_STARTED

PHASE7_ERROR_COUNT=0
PHASE7_FAILURE_COUNT=0
```
