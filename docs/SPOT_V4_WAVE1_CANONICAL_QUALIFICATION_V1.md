# Spot V4 Wave1 Canonical Qualification V1

```text
STATUS = SOURCE_IMPLEMENTED / PRE-DEPLOY
DOC_IMPACT = MATERIAL
BASE_MAIN_SHA = 968869bb76ee493e5abd5b32ea535f037bb2c66e
EXECUTION_MODE = PAPER_ONLY
LIVE_EXECUTION = HARD_BLOCKED
BE_AUTHORITY_CHANGE = NO
BINANCE_ORDER_SEMANTICS_CHANGE = NO
```

## Objective

Wave1 fills the previously missing P12 Final Qualification and P13 final signal contract for the first two Strategy Matrix families:

- `FAST_MOMENTUM`
- `MEDIUM_MOMENTUM`

The layer consumes only natural, causal P4 reviewable routes. It does not bypass P2/P3/P4, reconstruct historical structure, use post-outcome information for selection, or create a second strategy engine.

## Canonical path

```text
Discovery / Market Context
  -> Strategy Matrix Shadow
  -> Promotion Arbitrator
  -> native causal owner/provenance
  -> P3 causal provenance gate
  -> P4 planner + paired timing intake
  -> P4 acceptance
  -> native Rise Profile V3 exact identity join
  -> P12 Final Qualification V1
  -> Final Signal Contract V2
  -> CANONICAL READY PAPER (only when all gates pass)
```

FAST/MEDIUM timing remains `15M primary structure -> 5M execution refinement -> 1H secondary context`.

## Identity and requalification

- `detection_id` is the opportunity/detection join key across Strategy Matrix, owner, P3/P4 and Rise Profile V3.
- `signal_id` is the current causal generation identity.
- provenance hash is the evidence identity for the frozen route.
- final contract id is created only after P12 passes.

A terminal or soft-blocked generation does not permanently invalidate the symbol. A fresh `signal_id` may be evaluated again from fresh causal evidence. No symbol blacklist is introduced.

## Rise Profile policy

Rise Profile joins by exact native `detection_id`; symbol-only joins are forbidden. `NO_EDGE_UNCLASSIFIED` or weak profile confidence soft-blocks only the current generation.

## Fail-closed rules

Canonical PAPER READY requires all of the following:

1. P4 intake accepted and reviewable.
2. Wave1 cell is `FAST_MOMENTUM` or `MEDIUM_MOMENTUM`.
3. Planner/timing/provenance identity is intact.
4. P4 Acceptance is descriptively ready and in an allowed review state.
5. Exact Rise Profile V3 registration exists for the same detection.
6. Current generation is not Rise-Profile soft-blocked.
7. Complete trade-plan evidence exists; missing stop/target/risk evidence remains WAIT.
8. Outcome data is never used for runtime selection.

With no natural P4 reviewable sample, the correct state is `WAIT_SAMPLE` and canonical signal count stays zero.

## Evidence snapshot before implementation

- `FAST_MOMENTUM`: +4% = 34/63 = 53.968254%.
- `MEDIUM_MOMENTUM`: +4% = 47/92 = 51.086957%.

These values support the already-frozen research registry only; they are not runtime qualification inputs.

Latest VPS integration probe at implementation time:

```text
P4 acceptance = WAIT_SAMPLE
P4 route_count = 0
P4 reviewable_count = 0
P12 = WAIT_SAMPLE
P12 canonical_ready_paper_count = 0
FSC V2 = WAIT_SAMPLE
final signal files = 0
```

## Safety invariants

```text
PAPER_ONLY = YES
LIVE_EXECUTION = HARD_BLOCKED
BE_AUTHORITY_CHANGE = NO
BINANCE_ORDER_CHANGE = NO
READY_FROM_P4_DIRECTLY = NO
SELECTION_USES_OUTCOME = NO
HISTORICAL_BACKFILL = NO
SYMBOL_BLACKLIST = NO
MACRO_SCALP_V2_CHANGE = NO
CONTINUATION_V4_CHANGE = NO
```

## Verification

Targeted Wave1 regression covers zero-route fail-closed, positive FAST/MEDIUM qualification, current-generation Rise Profile soft block, fresh-generation requalification, acceptance gating, incomplete trade-plan rejection, and LIVE/BE hard-block invariants.

Pre-PR result: `7/7 PASS`.

## Deployment contract

Deploy only from an exact merged Git SHA. The receipt must retain merged SHA, Git/runtime file hashes, tests, documentation sync result, P4/P12/FSC states, scheduler ownership/cadence, `LIVE_EXECUTION=HARD_BLOCKED`, and `BE_AUTHORITY_CHANGE=NO`.
