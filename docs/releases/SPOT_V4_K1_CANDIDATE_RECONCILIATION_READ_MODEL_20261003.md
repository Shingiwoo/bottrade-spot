# Spot V4 — K1 Candidate Reconciliation Read Model

Status: **PRODUCTION RUNTIME CUTOVER PASS**  
Date: **2026-10-03**

## Objective

Implement K1 from the Four-Candidate Reconciliation Funnel plan after PR #723.

K1 does **not** select the future four primary candidates. It creates the
presentation-only union required before shortlist selection so a candidate
cannot disappear merely because the Live page is currently dominated by one
source.

## Sources reconciled

The K1 model consumes the already-available BS/Web read sources:

```text
Unified Opportunity
  ├─ PURE_BS
  ├─ FRESH_ROTATION
  └─ FAST_STRENGTH
+ current Canonical Plan context
+ current Canonical READY pending
+ Early Evidence / Sonar bridge
+ recent Canonical READY history
+ market-wide gainers
```

This follows the current SOP V2.1 requirement that candidate union must be
formed before shortlist narrowing.

## Identity policy

Primary identity is:

```text
opportunity_id
```

Generation identity is retained when available. Symbol-only evidence is attached
to an exact opportunity only when exactly one current opportunity exists for the
symbol. If multiple exact opportunities exist, symbol-only market evidence stays
separate with:

```text
identity_quality = AMBIGUOUS_SYMBOL_MULTIPLE_CURRENT_OPPORTUNITIES
```

No symbol-only join is allowed to collapse separate opportunity episodes.

## Explicit dispositions

Every K1 row receives exactly one presentation disposition:

```text
PRIORITY_NOW
NEAR_ENTRY
REENTRY_WATCH
WATCH_BUILDING
CAPTURED_BUT_EXTENDED
CURRENTLY_INVALID
STALE_OR_SUPERSEDED
HISTORY_ONLY
```

K1 also emits:

```text
included_in_primary_4 = null
exclusion_reason = PRIMARY4_SELECTOR_NOT_ACTIVE_K1
primary4_selection_state = NOT_EVALUATED_K1
```

This is deliberate. K2 owns the omission guard and deterministic Primary-4
selector; K1 must not silently pretend selection already exists.

## Web exposure

The additive read model is exposed inside:

```text
/api/v3/live-root
  └─ candidate_reconciliation
```

Existing UI remains unchanged in K1.

## Safety

```text
decision_authority        = NONE
execution_effect          = NONE
presentation_only         = true
canonical_ready_mutation  = false
paper_mutation            = false
telegram_mutation         = false
be_mutation               = false
live_order_change         = false
primary4_active           = false
```

No new scheduler, market fetcher, alert engine, or execution path is created.

## Validation

Targeted tests cover:

- source union;
- explicit current disposition;
- current READY precedence;
- re-entry/reclaim handling;
- extension and stale fail-closed states;
- recent historical READY separation;
- exact opportunity identity preservation;
- ambiguous symbol-only evidence not merged;
- no Primary-4 selection in K1;
- no trading authority;
- additive live-root exposure.

## Next

K2 may consume this model to implement:

```text
Omission Guard
+ deterministic four-slot selector
+ ONE / SAND / GLMR / AI regression fixture
```

K2 must remain presentation/read-model work and must not mutate canonical
trading authority.

## Governance

PR #727 carries the mandatory G0 Change Manifest. K1 is classified as an
additive Web presentation read-model change with
`CANONICAL_BEHAVIOR_CHANGE: NO`. No trading-sector authority is transferred.

## Runtime acceptance

```text
DEPLOY_SHA=a251aaecf316671e49a30a8df9306f1a8f6ed765
RELEASE_HASH_PARITY=40/40_PASS
HTTP_LIVE_ROOT=200
POSTDEPLOY_ROWS=86
PRIMARY4_ACTIVE=NO
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
SERVICE_ACTIVE=PASS
FINAL_STATUS=PASS_K1_CANDIDATE_RECONCILIATION_RUNTIME_CUTOVER
```

The row count is dynamic by design as current discovery and evidence change. K1 changed presentation only; trading authority remained unchanged.
