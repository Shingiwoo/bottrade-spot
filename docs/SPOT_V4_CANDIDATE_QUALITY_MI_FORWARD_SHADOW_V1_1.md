# Spot V4 Candidate Quality + MI Forward Shadow V1.1

## Scope

CQMI V1.1 adds a separate research-only pre-READY candidate lane.

The currently active CQMI V1 remains unchanged and continues to own the
canonical READY candidate, exact MI annotation, and canonical settlement lane.

V1.1 does not change Spot strategy qualification, READY, ranking, execution,
Telegram, FAIR, Market Intelligence, or live-order behavior.

## Input

Pre-READY input is read from:

/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_pre_ready_quality_export_v1/records

Each PQR snapshot has:

- candidate_key
- symbol
- generation_id
- state
- trigger_at / accepted_at
- ex-ante quality_features

PQR does not contain a canonical READY signal_id.

## Snapshot identity versus opportunity identity

candidate_key is snapshot identity.

Because candidate_key includes the pre-READY state and accepted-at identity,
the same underlying generation may legitimately have more than one PQR state
snapshot.

Quality analysis must therefore aggregate independent opportunities by:

(symbol, generation_id)

State snapshots must never be counted as independent opportunities.

## READY transition

A pre-READY snapshot may transition to canonical READY only through an exact:

(symbol, generation_id)

match against the existing CQMI V1 canonical READY candidate lane.

Ambiguous generation matches fail closed.

No symbol-only or time-window matching is allowed.

## Market Intelligence identity

Before exact READY transition:

MI = PENDING

After exact READY transition:

canonical READY signal_id is available and MI may be joined only where:

consumer == SPOT
canonical_record_id == ready_signal_id

Symbol-only and timestamp-window MI joins are forbidden.

## Outcome identity

Before READY transition, canonical Spot settlement is unavailable.

A pre-READY candidate must not be labelled STOP, LOSS, unresolved settlement,
or any other canonical outcome merely because it never became READY.

After exact READY transition, finalized canonical Spot settlement may be
attached through the canonical READY signal_id and frozen Spot snapshot.

## Never-READY denominator

CQMI V1.1 does not solve the outcome denominator for candidates that never
become READY.

A separate point-in-time pre-READY forward outcome tracker is still required
for that denominator.

That future tracker must remain separate from the immutable candidate freeze
and must not introduce future outcome evidence into candidate selection.

## Safety

- MARKET_FETCH=NO
- READY_MUTATION=NO
- RANKING_MUTATION=NO
- EXECUTION_EFFECT=NONE
- TELEGRAM_EFFECT=NONE
- MI_MUTATION=NO
- production decision effect: none

## Activation

This change is source-only.

Do not replace or disable the active CQMI V1 timer during source qualification.


## Immutable snapshot rerun stability

`candidate_key` identifies an immutable pre-READY snapshot.

Run-time observer timestamps must not be embedded in that immutable snapshot,
because the same PQR record is consumed repeatedly by the periodic observer.

Therefore:

- immutable candidate payload is a deterministic function of the source PQR;
- a repeated run with a different consumer `observed_at` must be a duplicate,
  not an immutable collision;
- run-level `observed_at` belongs in `latest_summary.json`;
- changing consumer execution time must never change an existing candidate
  snapshot digest.

This invariant is required before timer activation.
