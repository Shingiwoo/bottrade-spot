# BS Focused Position — WATCH_ONLY Contract Freeze V1

**Date:** 2026-10-06
**Status:** WOF-1 CONTRACT FROZEN / SOURCE-ONLY / NO RUNTIME CUTOVER
**Base main:** `0624c5fe29399246038c58633c9ce212642b21ca`
**Runtime baseline:** FPI-8 presentation `44369fef12d52da51b5fa26046e91b3d6cf751cb`

## Canonical change manifest

```text
CHANGE_ID: SPOT_V4_FOCUSED_WATCH_ONLY_WOF1_V1
PLAN: BS_FOCUSED_POSITION_INTELLIGENCE_V1 / WOF-1
SECTOR_OWNER: NONE_CANONICAL / USER_MANUAL_WATCH_ADVISORY
CHANGE_TYPE: CONTRACT_FREEZE
CANONICAL_BEHAVIOR_CHANGE: NO
DIRECTLY_AFFECTED: WATCH_ONLY semantic contract, state vocabulary, future event vocabulary
INDIRECTLY_AFFECTED: future WOF-2/WOF-3/WOF-5 implementations
EXPLICITLY_UNCHANGED: Unified BS, READY, PAPER, canonical Telegram, BE, LIVE order, active FPI-8 runtime
INPUT_CONTRACT_CHANGE: SOURCE_CONTRACT_ONLY
OUTPUT_CONTRACT_CHANGE: SOURCE_CONTRACT_ONLY
SCHEMA_VERSION_BEFORE: WATCH_ONLY_PRE_WOF_UNSCOPED
SCHEMA_VERSION_AFTER: SPOT_V4_FOCUSED_POSITION_WATCH_CONTRACT_V1 / 1.0.0
RESEARCH_EVIDENCE: current FPI-8 runtime + SOP-ANALISIS-CRYPTO-v2.1 + existing FPI contracts
HOLDOUT: NOT_APPLICABLE_CONTRACT_FREEZE
FORWARD_VALIDATION: NOT_APPLICABLE_WOF1
REPLACED_RULE: WATCH_ONLY_INHERITS_AMBIGUOUS_HOLDER_SEMANTICS
RETIRED_COMPONENTS: NONE
ROLLBACK_TARGET: REVERT_SOURCE_CONTRACT_ONLY
DOCUMENTATION_UPDATED: YES
```

## Scope

WOF-1 freezes semantics before WOF-2 evidence acquisition and WOF-3 watch intelligence.

The critical separation is:

```text
WATCH_ONLY
= a symbol/opportunity the operator wants BS to observe
= NOT an existing holder
= no actual entry / quantity / user P&L truth
= no MFE / MAE / giveback semantics
= no HOLD / PROTECT / EXIT semantics

ACTIVE_MANUAL_POSITION
= an existing holder
= actual entry exists
= position truth / MFE / MAE / giveback apply
= holder lifecycle states remain valid
```

## WATCH_ONLY state vocabulary

Reserved for WOF-3:

```text
WATCHING
SETUP_BUILDING
IGNITION_READY
IGNITION_ACTIVE
SETUP_DEGRADED
DATA_STALE
```

These names are intentionally separate from holder states such as
`HOLD_HEALTHY`, `PROFIT_PROTECTION`, `EXIT_WARNING`, and `INVALID`.

## WATCH_ONLY material event vocabulary

Reserved for WOF-5 projection:

```text
FOCUSED_WATCH_IGNITION_READY
FOCUSED_WATCH_IGNITION_ACTIVE
FOCUSED_WATCH_SETUP_DEGRADED
FOCUSED_WATCH_DATA_STALE
```

`WATCHING` and `SETUP_BUILDING` are normal observation states and are not
material Live Alert events by default.

Existing-holder event names must not be reused for WATCH_ONLY:

```text
FOCUSED_SECOND_IGNITION
FOCUSED_PROTECT
FOCUSED_EXIT_WARNING
FOCUSED_EXIT_RECOMMENDED
```

## Authority freeze

```text
authority            = USER_MANUAL_WATCH_ADVISORY
decision_authority   = NONE_CANONICAL
execution_effect     = NONE
automatic_promotion  = false

READY mutation       = NO
PAPER mutation       = NO
canonical Telegram   = NO
BE mutation          = NO
LIVE order change    = NO
```

WATCH_ONLY intelligence may advise the operator that a setup is building or
igniting. It must not create Canonical READY, mutate a canonical plan, or
execute an order.

## Data semantics

WOF-2 may attach live/current market evidence to WATCH_ONLY. This does not
create position truth.

Allowed future watch evidence includes current price, bounded 5M/15M/1H
market structure, BS/Sonar context, RS/flow evidence, and explicit freshness.

Forbidden position semantics remain:

```text
actual_entry
entry_at
quantity
manual-position mode
user invalidation / user targets
current_return_pct
MFE
MAE
profit_giveback
position_age
```

If the user later enters manually, the record must transition through an
explicit position-type conversion path in a later scoped change; WOF-1 does
not define or implement that mutation.

## Current-runtime baseline

The active FPI-8 runtime currently treats WATCH_ONLY as a minimal UI row and
short-circuits the holder state engine as `NOT_APPLICABLE_WATCH_ONLY`. That
is a valid pre-WOF baseline, not the target watch-intelligence behavior.

WOF-2 will supply watch evidence/current price. WOF-3 will consume it using the
reserved WATCH_ONLY states above. WOF-5 will project only material watch events.

## SOP v2.1 compatibility

The SOP v2.1 boundary is preserved:

```text
data packet / evidence
!= decision authority
```

WATCH_ONLY evidence may become richer while remaining advisory and causal.

## Binance documentation check

Binance documentation was rechecked before this freeze. WOF-1 does not add or
change any Binance endpoint, stream, authenticated account access, order path,
or collector. Existing backend market-data providers remain unchanged.

## Acceptance

```text
LATEST_MAIN_VERIFIED                  = PASS
RUNTIME_FPI8_BASELINE_VERIFIED        = PASS
WATCH_ONLY_NOT_EXISTING_HOLDER        = FROZEN
WATCH_ONLY_STATE_VOCABULARY           = FROZEN
WATCH_ONLY_EVENT_VOCABULARY           = FROZEN
WATCH_ONLY_AUTHORITY                  = NONE_CANONICAL
WATCH_ONLY_EXECUTION_EFFECT           = NONE
HOLDER_STATE_VOCABULARY_PRESERVED     = YES
READY/PAPER/TELEGRAM/BE/LIVE_MUTATION = NO
RUNTIME_CUTOVER                       = NO
```

Next scope: **WOF-2 — WATCH_ONLY evidence/live-price path**.
