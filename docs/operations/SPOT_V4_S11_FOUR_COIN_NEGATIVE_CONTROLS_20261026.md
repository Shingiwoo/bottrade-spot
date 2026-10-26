# Spot V4 Sesi 11 — Four-Coin + Negative-Control Regression

Status: PASS_S11_FOUR_COIN_NEGATIVE_CONTROLS_NO_PRODUCTION_CHANGE
Date: 2026-10-26

## Purpose

Freeze the roadmap's final behavioral regression after the upstream identity, structure, lifecycle, market-context, Generation, qualification, M37, Primary-4 and Telegram sessions.

No threshold tuning is allowed from the known future outcomes of TREE, BMT, DODO or ERA.

## Golden fixtures

| Fixture | Historical control | Required invariant |
| --- | --- | --- |
| TREE | Large mover after causal WAIT | Later expansion/rank cannot retro-promote WAIT; structural blockers remain authoritative |
| BMT | Historical exact FAST true positive | Exact M19-qualified row remains eligible; historical READY cannot replace missing/current Opportunity |
| DODO | Historical exact FAST +4% true positive | Old external evidence remains bound to its exact Opportunity |
| ERA | Old exact READY plus later new WAIT_RETEST episode | Old READY/RS cannot cross episode/Generation boundary; WAIT_RETEST is not bypassed by later pump |

## Negative controls

The merged regression explicitly locks:
- Sonar BUY with failed/incomplete breakout -> no READY override;
- transient RS -> no READY override;
- stale source -> NOT_NOW;
- false/incomplete breakout -> WAIT;
- same symbol, new Opportunity -> no old Generation inheritance;
- history READY with current WAIT -> no current promotion;
- extended high-rank candidate -> CAPTURED/NOT-NOW;
- HTF bearish plus LTF bounce with structural-reset blocker -> NOT_NOW.

## Positive-control preservation

DODO and BMT exact M19-qualified current-form fixtures remain NEAR_ENTRY eligible. The regression therefore rejects noise without globally suppressing valid exact qualifications.

## Causal replay rule

Post-decision Binance bars are outcome diagnostics only. They do not enter the decision fixture.

The relevant invariants remain:

    future_source_read = false
    outcome_source_read = false
    retrospective_join = false
    symbol-only current generation join = false
    generation ownership = EXACT_OPPORTUNITY_ID_V1
    cross-opportunity generation reuse = false

## Verification

PR #1688 / merge:
8c92a2518fbd9ad2bf31fd1661ee5a201569ce97

Focused merged-main regression:
172 PASS

Production code changed:
NO

Deployment:
NONE REQUIRED

Receipt:
 /mnt/spot/research/ops_audit_receipts/root/session11_four_coin_negative_controls_20261026.json

Receipt SHA256:
f4d50b61b9df734a526ede1d742269c24f218024a0e1f7099ea98cbd03b29a8d
