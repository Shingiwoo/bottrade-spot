# SPOT V4 Canonical BS Plan / READY V1 — Phase 8B Runtime Closeout

**Status:** `PASS_PHASE8B_DEPLOY_WAIT_PHASE8C`  
**Date:** 2026-09-22  
**Implementation PR:** #215  
**Deployed source SHA:** `6d1015f5dc08110bb5e9265b42f1c118430466f7`  
**Deployed tree:** `7f1234787dcd906fe20ee74ea02da07d1030591a`

## 1. Scope

Phase 8 is intentionally split:

```text
8A — authority / contract audit
8B — CANONICAL_PENDING plan assembler
8C — natural complete-plan acceptance
8D — canonical READY authority cutover
```

This closeout covers **8A + 8B only**.

The active READY owner is still:

```text
LEGACY_V4_CANONICAL_READY_UNCHANGED
```

No duplicate READY authority was introduced.

## 2. Runtime files

Exact runtime Git blob parity:

```text
823a77dcd8b3fcf295809c370a4ba703f96afad2
screener_v33/spot_v4/canonical_bs_plan_ready_v1.py

24f60c358822fc7b2112d23059a7dfdcef5630aa
scripts/spot_v4_canonical_bs_plan_ready_v1.py

a0b488dcfa063035acd1ea89e3e299e2e8a99602
scripts/spot_v4_strategy_matrix_shadow_v1.py
```

Runtime parity:

```text
PASS 3/3
```

No new timer or service was created. The existing
`spot-v4-strategy-matrix-shadow-v1.timer` remains active and enabled.

## 3. Regression

Exact deployed source was validated before deployment:

```text
Python compile = PASS
Phase 1–8 targeted regression = 102/102 PASS
```

The targeted suite includes Phase 1–7 regression plus Phase-8 module and runner
tests.

## 4. Defect found before deployment

The first live-state dry-run found that some legitimate Phase-6 WAIT rows do
not yet carry a `generation_id`.

The initial Phase-8 exact-identity index rejected those rows globally.

This was repaired before deployment:

```text
Phase-6 WAIT row without generation
→ may remain incomplete / WAIT
→ does not abort Phase 8 registry

Phase-7 complete candidate
→ still requires exact opportunity_id + generation_id
```

No identity fallback or symbol-only join was introduced.

## 5. Outcome-leakage guard

Phase-1 opportunity source payload can contain post-discovery telemetry such as
`peak_move_pct`.

Phase 8 deliberately does not copy the raw source payload into a decision plan.

Only safe source provenance is carried:

```text
opportunity_id
first_seen_at
source_class
sources
source_count
```

Runtime contract remains:

```text
future_source_read = false
outcome_source_read = false
retrospective_join = false
symbol_only_join = false
```

## 6. Natural scheduler verification

Natural cycle 1 after deployment:

```text
evaluated_at = 2026-09-22T11:38:56.083109Z
activation_watermark = 2026-09-22T11:38:56.083109Z
service Result = success
ExecMainStatus = 0
```

Natural cycle 2:

```text
evaluated_at = 2026-09-22T11:40:33.580338Z
activation_watermark = 2026-09-22T11:38:56.083109Z
service Result = success
ExecMainStatus = 0
```

Current natural state:

```text
opportunities = 70
CANONICAL_PLAN_CANDIDATE = 0
WAIT_TARGET_EXIT_PLAN = 70
```

This is expected because Phase 7 still has zero natural
`TARGET_EXIT_PLAN_RESEARCH_CANDIDATE`.

The second cycle added one `CANONICAL_PLAN_PENDING_INITIALIZED` event for a
new upstream opportunity identity (`OPNUSDT`), not a repeated event for an
existing exact identity.

Frozen ledger check:

```text
REPEATED_EXACT_IDENTITY_EVENT_KEYS = 0
UNKNOWN_EVENT = 0
NON_NONE_EXECUTION_EFFECT = 0
READY_MUTATION_EVENT = 0
```

## 7. Authority and mutation boundary

```text
AUTHORITY_MODE=CANONICAL_PENDING
ACTIVE_READY_OWNER=LEGACY_V4_CANONICAL_READY_UNCHANGED
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
SHADOW_ONLY=YES

READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

Phase 8B therefore does not change current user-facing Signal Dev, Telegram,
paper lifecycle, UI, or BE intake.

## 8. GitHub Actions anomaly

PR #215 again showed:

```text
Canonical Governance = failure
Documentation Sync = failure
```

but both jobs exposed:

```text
steps = []
```

The exact repository check logic was executed independently against the exact
PR diff and PR manifest:

```text
CANONICAL_GOVERNANCE_EQUIVALENT=PASS
DOCUMENTATION_SYNC_EQUIVALENT=PASS
```

The hosted status is therefore recorded as the same pre-existing external
runner anomaly observed in Phase 6–7. It is not treated as a passing GitHub
Action.

## 9. VPS receipt

Frozen evidence:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_CANONICAL_BS_PLAN_READY_V1-8B-20260922T113616Z/
```

Final hashes at deployment closeout:

```text
manifest.json
db91056c1433e717ad4285738974f628439457028aee99802703ca089f66440d

deploy.receipt.txt
20f3c5d83915e554f73f9f297586ceecdf2fe3297c5ee331456c6bc8af26ce9c
```

## 10. Next gate

Phase 8 is **not complete**.

Phase 8C requires a genuinely post-activation natural generation to pass Phase
6 and Phase 7 and produce:

```text
CANONICAL_PLAN_CANDIDATE
```

Then the same exact generation must remain stable on a repeat cycle without a
spurious plan mutation/event.

Only after Phase 8C PASS may Phase 8D be designed to atomically supersede the
legacy READY owner.

Phase 8D must not change Signal Dev/Telegram/UI presentation. Presentation
cutover remains Phase 9.
