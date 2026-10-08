# SPOT V4 Sonar Canonical Generation Bridge — Session 3 Phase-4 Consumer

**Date:** 2026-10-07  
**PR:** #942  
**Scope:** Session 3 only — Fresh Generation mint/rearm integration  
**Runtime deployment:** **NO**  
**READY / PAPER / Telegram / BE / LIVE mutation:** **NO**

## 1. Source-of-truth reconciliation

Before changing Session 3, the following were re-read:

- current Git `main` at `d861d2704a9bc00637cc325db12d4a881b205fb3`;
- PR #942 plan and Session 1/2 evidence;
- canonical Entry / Qualification / READY Plan contracts;
- Library `SOP-ANALISIS-CRYPTO-v2.1.md`;
- current Phase-4 generation owner source.

The PR branch was already divergent from `main` before this session. The
Phase-4 owner files modified by S3 were not changed by the newer `main`
commits, so the S3 implementation can be reviewed independently. The branch
must still be reconciled with current `main` before merge or deployment.

The SOP v2.1 requirements relevant to this repair are preserved:

- current fresh Sonar/entry-state evidence is current-state authority evidence;
- stale/historical READY cannot be rebound to a new episode;
- 15M structure and 5M precision remain causal entry evidence;
- anti-chase, room, RS/flow and current structure cannot be bypassed by an
  earlier signal or a rank/leader observation.

## 2. Session 3 implementation

Phase-4 model:

`SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1`

Schema:

`1.4.0 -> 1.5.0`

New optional input:

`SPOT_V4_SONAR_CANONICAL_GENERATION_BRIDGE_V1/latest.json`

Only rows with:

`state = GENERATION_REQUEST_READY`

and:

`request_ready = true`

are eligible for consumption.

### Exact identity rules

The consumer validates:

- `request_id`;
- symbol;
- `opportunity_id`;
- `fast_strength_episode_id`;
- `sonar_decision_id`;
- `sonar_action`.

The request must still bind to the **current** Unified Opportunity FAST Strength
episode. Symbol-only fallback is not allowed.

### Generation rules

1. Same request + already-created generation:
   - reuse the existing generation;
   - do not increment `generation_seq`;
   - mark request consumption idempotently.

2. New actionable Sonar episode under the same current opportunity:
   - use current Phase-3 generation/thesis anchors;
   - freeze current support/resistance at the new generation birth;
   - mint a new generation identity;
   - retain the old generation as terminal with
     `SUPERSEDED_BY_SONAR_ACTIONABLE_EPISODE`;
   - preserve parent generation lineage.

3. Terminal/inactive generation:
   - request does **not** bypass existing fresh-5m requalification;
   - existing 15M reset / anti-chase / WAIT_RETEST / geometry rules remain
     required.

4. Premium/chase case:
   - a new request does not bypass the existing Phase-4 15M rebase rule;
   - the request remains WAIT until the existing lifecycle is valid.

### Frozen provenance

Sonar-derived generations persist:

- `generation_source = SONAR_ACTIONABLE_CANONICAL_BRIDGE`;
- `request_id`;
- `sonar_decision_id`;
- `fast_strength_episode_id`;
- `sonar_action`;
- Sonar decision/evaluation timestamps.

Phase-4 also exposes request-ready/consumed counters and request-consumption
evidence without giving the request direct trading authority.

## 3. Runner integration

`scripts/spot_v4_unified_generation_requalification_v1.py` now reads the
request state optionally.

If the request artifact is absent, legacy/native Phase-4 behavior is preserved.

The consumer also applies a bounded request-snapshot freshness check. Stale
request snapshots are ignored rather than rebound.

## 4. Safety invariants

Still unchanged:

```text
entry_mutation        = false
invalidation_mutation = false
ready_mutation        = false
paper_mutation        = false
telegram_mutation     = false
be_mutation           = false
live_order_change     = false
```

S3 does not manufacture entry, SL, TP, Qualification PASS or Canonical READY.

MEDIUM/SWING behavior is not changed by this Session-3 patch.

## 5. Validation completed in this session

Python compile of the modified Phase-4 module, runner and focused test file:
**PASS**.

SentinelX standalone assertion harness:
**PASS**.

Covered cases:

1. exact request provenance frozen into a generation;
2. same request is idempotent;
3. new actionable episode creates a fresh generation identity;
4. existing anti-chase/15M rebase rule remains blocking;
5. current opportunity episode mismatch cannot symbol-only rebind;
6. stale request is ignored;
7. terminal generation still requires existing fresh-5m requalification.

Observed safety result:

```text
S3_ASSERTIONS=PASS
DUPLICATE_GENERATION_OBSERVED=0
READY_MUTATION=False
PAPER_MUTATION=False
LIVE_ORDER_CHANGE=False
```

The SentinelX system Python does not currently include `pytest`
(`No module named pytest`). Therefore **full pytest/broad regression is not
claimed** in this session.

## 6. GitHub checks and governance

The first post-code GitHub checks failed for governance/documentation metadata,
not for S3 runtime logic:

- Canonical Governance: PR Change Manifest was missing from PR body.
- Documentation Sync: `CHANGELOG.md` was missing from the changed-file set.

This session adds the required changelog and PR manifest.

## 7. Current stop point

Session 3 source work is complete as a **predeploy candidate**.

Not done in this session:

- merge/rebase PR #942 onto current `main`;
- repository-wide pytest regression;
- runtime deployment;
- natural scheduler acceptance;
- Session 4 Phase-5/6 continuity repair;
- Session 5 Signal Dev exact-lineage admission;
- Session 6/7 replay and broad regression;
- Session 8 cutover.

No deployment should be attempted until the branch is reconciled with current
`main` and affected/broad regression passes.
