# BS Focused Position — WATCH_ONLY WOF-3 Intelligence Engine

Date: 2026-10-06
Status: SOURCE VALIDATED / SHADOW ADVISORY / NO RUNTIME CUTOVER
Base main: `f3edd3a4545377baa08d0e2946910bbf36772d56`
Runtime baseline: FPI-8 presentation `44369fef12d52da51b5fa26046e91b3d6cf751cb`

## Canonical change manifest

```text
CHANGE_ID: SPOT_V4_FOCUSED_WATCH_ONLY_WOF3_INTELLIGENCE_V1
PLAN: BS_FOCUSED_POSITION_INTELLIGENCE_V1 / WOF-3
SECTOR_OWNER: NONE_CANONICAL / USER_MANUAL_WATCH_ADVISORY
CHANGE_TYPE: SHADOW_WATCH_INTELLIGENCE
CANONICAL_BEHAVIOR_CHANGE: NO
DIRECTLY_AFFECTED: WATCH_ONLY shadow state classification
INDIRECTLY_AFFECTED: future WOF-5 material watch events and UI semantics
EXPLICITLY_UNCHANGED: Unified BS, READY, PAPER, canonical Telegram, BE, LIVE order, ACTIVE_MANUAL_POSITION holder engine
INPUT_CONTRACT_CHANGE: WOF-2 evidence is consumed by a WATCH_ONLY-specific causal state engine
OUTPUT_CONTRACT_CHANGE: WATCH_ONLY state becomes WATCHING/SETUP_BUILDING/IGNITION_READY/IGNITION_ACTIVE/SETUP_DEGRADED/DATA_STALE
SCHEMA_VERSION_BEFORE: WATCH_ONLY engine not implemented
SCHEMA_VERSION_AFTER: SPOT_V4_FOCUSED_POSITION_WATCH_STATE_SHADOW_V1 / 1.0.0
RESEARCH_EVIDENCE: WOF-1 contract + WOF-2 evidence path + SOP-ANALISIS-CRYPTO-v2.1
HOLDOUT: NOT_APPLICABLE_SHADOW_ENGINE
FORWARD_VALIDATION: WOF-6 production cutover / natural runtime observation
REPLACED_RULE: NOT_APPLICABLE_WATCH_ONLY state engine
RETIRED_COMPONENTS: NONE
ROLLBACK_TARGET: source revert before WOF-3
DOCUMENTATION_UPDATED: YES
```

## Purpose

WOF-3 adds a dedicated causal intelligence engine for WATCH_ONLY.

It does not convert WATCH_ONLY into a position, a trade plan, or Canonical READY.

```text
WOF-2 evidence
→ WATCH_ONLY-specific state engine
→ advisory internal state
→ no execution / no canonical mutation
```

## State vocabulary

Exactly the WOF-1 frozen vocabulary is used:

```text
WATCHING
SETUP_BUILDING
IGNITION_READY
IGNITION_ACTIVE
SETUP_DEGRADED
DATA_STALE
```

Existing-holder states such as `HOLD_HEALTHY`, `PROFIT_PROTECTION`,
`EXIT_WARNING`, and `INVALID` are not emitted by this engine.

## Evidence hierarchy

Core evidence:

```text
1H closed-candle structure proxy
15M closed-candle setup/reclaim proxy
5M immediate flow
relative strength vs BTC
Unified Attention Sonar
```

Secondary/amplifier only:

```text
external intelligence
reservoir / derivatives positioning
```

The engine reuses the same deterministic feature extractors already validated
for FPI holder shadow intelligence, but applies a separate WATCH lifecycle.

## State semantics

### DATA_STALE

```text
data_quality = DATA_STALE
→ DATA_STALE
→ ignition classification blocked
```

### SETUP_DEGRADED

Examples:

```text
1H shadow structure BROKEN
or
1H DEGRADED + 15M failure / weak flow
or
15M failed reclaim + weak flow + weak RS
or
flow collapse + weak RS without accepted structure
```

A broken 1H shadow proxy does **not** become holder `INVALID`; WATCH_ONLY has
no holder invalidation semantics.

### IGNITION_ACTIVE

Requires all core confluence:

```text
1H healthy
+ 15M accepted / reclaimed
+ 5M flow STRONG
+ RS stable or improving
+ internal Sonar supportive
+ internal Sonar causal reacceleration
→ IGNITION_ACTIVE
```

External intelligence and reservoir positioning may add supporting reason
codes, but they cannot create ignition.

### IGNITION_READY

Requires:

```text
1H + 15M structure accepted
+ 5M flow recovering/strong
+ RS stable or improving
+ internal Sonar supportive
+ reacceleration not yet confirmed
→ IGNITION_READY
```

This is still observation intelligence, not entry authority.

### SETUP_BUILDING

Used when structure is not broken and at least one additional constructive
signal exists, but full ignition confluence is not present.

Typical evidence:

```text
HTF/setup acceptable
+ flow recovering and/or RS supportive and/or Sonar supportive
→ SETUP_BUILDING
```

### WATCHING

Safe fallback when no material transition is confirmed.

Missing core features lower confidence and remain WATCHING instead of
fabricating an ignition state.

## Causal safeguards

```text
closed candles only
future/open candle excluded by existing feature layer
stale evidence blocks ignition
RS required for IGNITION_READY/ACTIVE
Sonar required for IGNITION_READY/ACTIVE
external source cannot independently promote state
reservoir source cannot independently promote state
no outcome label
no future MFE/MAE
```

Historical compact fuel is used only for prior-vs-current RS/Sonar transition
comparison; it does not inject future outcomes.

## Authority boundary

Every result remains:

```text
shadow_only = true
automatic_promotion = false
recommendation = null
user_visible_action = null
decision_authority = NONE_CANONICAL
execution_effect = NONE

READY mutation              = false
PAPER mutation              = false
canonical Telegram mutation = false
BE mutation                 = false
LIVE order change           = false
```

## Holder isolation

`ACTIVE_MANUAL_POSITION` continues to use the existing holder state engine.

WATCH_ONLY rejects leaked holder truth such as:

```text
actual entry
return %
MFE
MAE
giveback
unrealized P&L
position age
```

## UI / event boundary

WOF-3 does not implement WOF-5.

The compact observer carries the new internal WATCH state, while existing UI
label semantics remain `WATCH` / `WATCH ONLY` for now.

Material watch event mapping and removal of legacy holder-oriented alert labels
remain WOF-5 scope.

## Binance documentation verification

Binance Developer documentation was rechecked on 2026-10-06. Current public
Spot market-data families still include `GET /api/v3/klines` and
`GET /api/v3/ticker/price`.

WOF-3 adds no endpoint, network client, market collector, scheduler, account
access, or order path. It consumes only WOF-2 evidence already acquired by
existing backend providers.

## Validation target

```text
WATCH STATE VOCABULARY       = EXACT WOF-1
DATA_STALE FAIL-CLOSED       = REQUIRED
IGNITION RS CONFIRMATION     = REQUIRED
IGNITION SONAR CONFIRMATION  = REQUIRED
EXTERNAL AMPLIFIER ONLY      = REQUIRED
HOLDER TRUTH LEAK            = REJECT
HOLDER ENGINE REGRESSION     = PASS REQUIRED
NEW MARKET COLLECTOR         = NO
NEW SCHEDULER                = NO
READY/PAPER/TELEGRAM/BE/LIVE = UNCHANGED
RUNTIME CUTOVER              = NO
```

## Source validation result

```text
TARGETED_WOF3_REGRESSION       = 52/52 PASS
FOCUSED_POSITION_REGRESSION    = 135/135 PASS
PY_COMPILE                     = PASS
GIT_DIFF_CHECK                 = PASS
WATCH_STATE_VOCABULARY         = PASS_EXACT_WOF1
HOLDER_ENGINE_REGRESSION       = PASS
HOLDER_TRUTH_LEAK_REJECTION    = PASS
STALE_FAIL_CLOSED              = PASS
EXTERNAL_ONLY_NO_IGNITION      = PASS
READY/PAPER/TELEGRAM/BE/LIVE   = UNCHANGED
RUNTIME_CUTOVER                = NO
```

Next scope: **WOF-4 — Focused → MI demand continuity**.
