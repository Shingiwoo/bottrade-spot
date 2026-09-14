# Spot V4 Wave1 Canonical Qualification V1

```text
STATUS = DEPLOYED / PAPER-ONLY / FAIL-CLOSED
DOC_IMPACT = MATERIAL
BASE_MAIN_SHA = 968869bb76ee493e5abd5b32ea535f037bb2c66e
IMPLEMENTATION_PR = 74
MERGED_SOURCE_SHA = 12705b6bdbc2935bd073e9a4fb4da121b4cb721a
EXECUTION_MODE = PAPER_ONLY
LIVE_EXECUTION = HARD_BLOCKED
BE_AUTHORITY_CHANGE = NO
BINANCE_ORDER_SEMANTICS_CHANGE = NO
SCHEDULER_OWNER = sentinelx
P12_OFFSET_SECONDS = 140
FSC_V2_OFFSET_SECONDS = 150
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

With no natural P4 reviewable sample, the correct state is fail-closed and canonical signal count stays zero.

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

## Deployment state

Controlled deployment from exact merge SHA `12705b6bdbc2935bd073e9a4fb4da121b4cb721a` passed Git/runtime parity and the targeted regression remained `7/7 PASS`.

The active scheduler chain is owned by the `sentinelx` user crontab, not root. Existing P4/Acceptance/FSC V1/Telegram dry-run entries remain unchanged at offsets 90/110/120/130 seconds, while Wave1 is appended at 140 seconds for P12 and 150 seconds for FSC V2.

Initial real-data deployment probe:

```text
P12_STATUS = WAIT_OR_SOFT_BLOCK
P12_ROUTE_COUNT = 1
P12_CANONICAL_READY_PAPER_COUNT = 0
FSC_V2_STATUS = WAIT_SAMPLE
FSC_V2_CANONICAL_READY_PAPER_COUNT = 0
```

This is expected fail-closed behavior, not a deployment failure.

Full deployment evidence: [`SPOT_V4_WAVE1_CANONICAL_QUALIFICATION_V1_DEPLOY_20260914.md`](SPOT_V4_WAVE1_CANONICAL_QUALIFICATION_V1_DEPLOY_20260914.md).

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

Pre-merge and exact-merge result: `7/7 PASS`.

## Deployment contract

Deployment is complete only when the exact merged Git SHA, Git/runtime file hashes, test result, documentation sync, P4/P12/FSC states, scheduler ownership/cadence, `LIVE_EXECUTION=HARD_BLOCKED`, and `BE_AUTHORITY_CHANGE=NO` are retained in the deployment receipt.

<!-- SPOT_V4_WAVE1_UPSTREAM_WAIT_TAXONOMY_V1_20260914 -->
## Upstream WAIT taxonomy and runtime owner correction

Runtime evidence confirmed the active P3→P4 chain is scheduled by user `sentinelx`, not root. Wave1 follows the same owner. The first autonomous attempt exposed root-owned bootstrap output files, so P12/FSC V2 runtime directories are normalized to `sentinelx:sentinelx` before autonomous acceptance.

P12 also preserves `WAIT / P4_ROUTE_NOT_REVIEWABLE` before the P4 reviewable boundary. Missing `signal_id` or causal provenance on an upstream-blocked route is maturation state, not a policy rejection. Full identity remains mandatory for reviewable routes and canonical READY remains fail-closed.

