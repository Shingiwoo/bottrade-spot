# SPOT V4 — Phase 8C Natural Complete-Plan Acceptance Closeout

**Status:** `PASS_PHASE8C`  
**Date:** 2026-09-22  
**Implementation PR:** #220  
**Deployed source SHA:** `d5aa66896ed8a53aad5f8e060fe717182b9532f4`

## 1. Scope

This closeout records the first natural post-deploy Phase-8 complete-plan
acceptance after removing unpromoted research sectors from BS decision
dependencies.

Phase 8D canonical READY authority cutover was **not** started.

## 2. Policy active during acceptance

Unpromoted research sectors are annotation-only:

```text
Strategy Matrix lane / strategy
Profile
Lane-specific research risk cap
Current room / resistance proxy
Research structural targets
Research exit policy
```

They cannot create WAIT/REJECT, change target geometry, change exit policy, or
create READY until explicitly promoted to canonical authority.

Core checks retained:

```text
exact opportunity + generation
post-activation Phase-5 ENTRYABLE
causal Phase-2 market-context identity
anti-chase
positive structural generation risk
canonical owner conflict
Spot TRADING + valid best bid/ask
TP1 >= max(4%, 2R)
Binance PRICE_FILTER.tickSize normalization
FULL_TP1_V1 fail-closed exit
no runner
no stop widening
```

## 3. Validation before deploy

```text
Python compile = PASS
Phase 1–8 relevant regression = 128/128 PASS
Canonical governance equivalent = PASS
Documentation sync equivalent = PASS
```

GitHub-hosted Canonical Governance and Documentation Sync jobs again ended
before executing a workflow step (`steps=[]`). They are not recorded as
passing GitHub Actions.

## 4. Runtime parity

Exact deployed source:

```text
d5aa66896ed8a53aad5f8e060fe717182b9532f4
```

Runtime Git blob parity:

```text
5537e805358a2f64d035e6180d8a0674aa45906d
screener_v33/spot_v4/final_qualification_research_v1.py

b4bec882ea407725e1deebbd2c16796ed96f6d97
screener_v33/spot_v4/final_target_exit_plan_research_v1.py

002e25334921151f935192a37c4a4b50fe6041a1
screener_v33/spot_v4/canonical_bs_plan_ready_v1.py

9dddbac6132123bee316064c818dcf941e7ffee2
scripts/spot_v4_final_qualification_v1.py

PARITY = PASS 4/4
```

No new timer or service was created. Existing
`spot-v4-strategy-matrix-shadow-v1.timer` remained active/enabled.

## 5. Natural Phase 8C acceptance

Natural pipeline after deployment produced:

```text
Phase 6 QUALIFIED_RESEARCH_CANDIDATE = 6
Phase 7 TARGET_EXIT_PLAN_RESEARCH_CANDIDATE = 6
Phase 8 CANONICAL_PLAN_CANDIDATE = 6
```

A later natural evaluation at:

```text
2026-09-22T15:00:46.747678Z
```

verified stable repeat for all six complete plans.

Stable candidates included:

```text
EGLDUSDT
GIGGLEUSDT
SAHARAUSDT
SANDUSDT
TSTUSDT
WIFUSDT
```

For each accepted identity:

```text
same opportunity_id
same generation_id
same plan_hash
decision_at preserved across later natural evaluation
no additional exact-identity mutation event after the accepted plan
```

Global event integrity:

```text
UNKNOWN_EVENT = 0
NON_NONE_EXECUTION_EFFECT = 0
READY_MUTATION_EVENT = 0
```

## 6. Phase 8C verdict

```text
PHASE8C_STATUS=PASS

CANONICAL_PLAN_CANDIDATE >= 1         PASS
STABLE_REPEAT_CANDIDATE >= 1         PASS
PLAN_HASH_STABLE                     PASS
DECISION_AT_STABLE                   PASS
SPURIOUS_REPEAT_EVENT                0
UNKNOWN_EVENT                        0
EXECUTION_EFFECT                     NONE
READY_MUTATION                       NO
```

The frozen acceptance contained **6** stable repeat candidates.

## 7. Authority boundary after Phase 8C

Still unchanged:

```text
AUTHORITY_MODE=CANONICAL_PENDING
ACTIVE_READY_OWNER=LEGACY_V4_CANONICAL_READY_UNCHANGED

READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

Phase 8C proves the new BS pipeline can naturally produce and preserve a
complete immutable-shaped plan candidate. It does not itself transfer READY
authority.

## 8. Frozen evidence

Receipt directory:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_RESEARCH_SECTORS_ANNOTATION_ONLY_V1-20260922T133531Z/
```

Phase-8C evidence:

```text
phase8c_acceptance/PHASE8C_ACCEPTANCE.json
phase8c.acceptance.receipt.txt
```

Hashes:

```text
PHASE8C_ACCEPTANCE.json
1749476687d71bdaca0f085245a2aaef8e30c1334e6603cb0981c39b261ee88d

phase8c.acceptance.receipt.txt
46857991399291e3ce0a895335319f2a52baeac265636965e07118654c2c646c
```

## 9. Next boundary

Phase 8D may now be designed.

Phase 8D must perform an atomic READY-authority cutover:

```text
LEGACY_V4_CANONICAL_READY
        ↓
NEW_UNIFIED_BS_CANONICAL_READY
```

Requirements:

- no duplicate READY owner;
- explicit cutover watermark;
- only new post-cutover generations;
- historical legacy episodes preserved;
- no retroactive READY;
- complete plan frozen;
- `canonical_ready=true` only after cutover;
- `immutable=true` only after cutover;
- regression + natural verification + receipt + Git documentation.

Phase 9 presentation / Signal Dev / Telegram / UI work remains deferred until
Phase 8D is cleanly closed.
