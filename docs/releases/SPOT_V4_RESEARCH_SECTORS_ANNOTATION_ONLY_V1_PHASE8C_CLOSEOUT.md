# SPOT V4 Research Sectors Annotation-Only V1 — Phase 8C Closeout

**Status:** `PASS_DEPLOY_PHASE8C_ACCEPTED`  
**Date:** 2026-09-22  
**Implementation PR:** #220  
**Deployed source SHA:** `d5aa66896ed8a53aad5f8e060fe717182b9532f4`

## Scope

This change removes unpromoted research sectors from BS decision dependencies.

Research-only fields now remain annotations until explicit canonical promotion:

- Strategy Matrix lane / strategy;
- profile;
- lane-specific research risk cap;
- current room / resistance proxy;
- research structural targets;
- research exit policy.

Core qualification and target safety remain fail-closed.

## Validation

```text
Python compile = PASS
Phase 1–8 relevant regression = 128/128 PASS
Runtime Git blob parity = PASS 4/4
```

Read-only live-chain dry-run before deployment:

```text
Phase 6 QUALIFIED = 5
Phase 7 COMPLETE PLAN = 5
Phase 8 CANONICAL_PLAN_CANDIDATE = 5
```

## Natural scheduler

First full natural cycle after deployment:

```text
Phase 6 QUALIFIED = 6
Phase 7 TARGET_EXIT_PLAN_RESEARCH_CANDIDATE = 6
Phase 8 CANONICAL_PLAN_CANDIDATE = 6
```

Phase 7 preserved:

```text
TP1 >= max(4%, 2R)
Binance PRICE_FILTER.tickSize normalization
FULL_TP1_V1
runner = false
trailing = false
stop widening = forbidden
```

Second natural cycle changed the broader cohort, but one exact generation
remained stable end-to-end:

```text
symbol = ZBTUSDT
opportunity_id = UO-799ee3a6938b4174de23
generation_id = UG-dc67185031e5f530c422

plan_hash =
90fe02a8e5af79884c85a804a60e58da732ee36aff3270acbb00f7bd31868c93

decision_at =
2026-09-22T13:35:54.827512Z
```

On the repeat cycle:

- Phase 6 remained `QUALIFIED_RESEARCH_CANDIDATE`;
- Phase 7 remained `TARGET_EXIT_PLAN_RESEARCH_CANDIDATE`;
- Phase 8 remained `CANONICAL_PLAN_CANDIDATE`;
- `plan_hash` stayed unchanged;
- `decision_at` stayed unchanged;
- no new exact-identity Phase-8 event was emitted.

Therefore:

```text
PHASE8C_STATUS=PASS
SPURIOUS_REPEAT_EVENT_COUNT=0
UNKNOWN_EVENT=0
NON_NONE_EXECUTION_EFFECT=0
READY_MUTATION_EVENT=0
```

## Authority boundary

Phase 8C does not grant READY authority.

```text
AUTHORITY_MODE=CANONICAL_PENDING
ACTIVE_READY_OWNER=LEGACY_V4_CANONICAL_READY_UNCHANGED

READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

Phase 8D is the next gate and must atomically replace the legacy READY owner
for new post-cutover generations. Duplicate READY ownership remains forbidden.

## GitHub Actions

PR #220 hosted jobs again failed before executing workflow steps:

```text
Canonical Governance: steps=[]
Documentation Sync: steps=[]
```

The exact repository checks were executed independently against the exact PR
diff and passed:

```text
CANONICAL_GOVERNANCE_EQUIVALENT=PASS
DOCUMENTATION_SYNC_EQUIVALENT=PASS
```

The hosted status is recorded as the existing external runner anomaly and is
not reported as a passing GitHub Action.

## VPS receipt

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_RESEARCH_SECTORS_ANNOTATION_ONLY_V1-20260922T133531Z/
```

Receipt hashes:

```text
manifest.json
155b663b7e48908c0f8e16a294bf52e0c3039c40314a0066a15f597c262c7978

deploy.receipt.txt
3524edb4a7bbd38d26053c69e341042c2f83c2f712607dba1f0a6b7680fd0a22
```

## Next gate

```text
PHASE8D = CANONICAL READY AUTHORITY CUTOVER
```

Phase 9 presentation cutover remains deferred until Phase 8D is cleanly closed.
