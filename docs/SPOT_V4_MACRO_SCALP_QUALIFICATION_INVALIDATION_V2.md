# Spot V4 Macro Scalp Qualification + Invalidation V2

```text
STATUS = HOLD / NOT PROMOTED
DOC_IMPACT = MATERIAL
BASE_SHA = 37ef5cccee2ce090c581f723bd7139e057cb63ee
ACTIVE_RUNTIME = /home/coin_screener_v4_0_0_rc1_1
EXECUTION_MODE = PAPER_ONLY
LIVE_ORDER_CHANGE = NO
GLOBAL_ROOM_CHANGE = NO
CONTINUATION_V4_CHANGE = NO
MAX_RISK_CHANGE = NO
```

## Problem

Two PAPER fixtures exposed different failure modes in the existing `MACRO_SCALP_V1` admission path.

### CTSI

`MSP-e4621f7d333b5f1ff772b5f2` was emitted READY at entry `0.02477` with invalidation `0.02463`, while the frozen structure provenance was incomplete: no causal CHoCH or BOS was present on the serialized 5m/15m structure channels. The trade then invalidated before price recovered above its target ladder.

### LSK

`MSP-7e3f8ec2c29f2009dec581f8` was emitted READY at entry `0.109` with local invalidation `0.1085548`. Unlike CTSI, LSK had complete causal structure provenance. Its 15m setup BOS level was `0.1044`. Therefore the `0.1085548` stop represented local execution geometry, not the structural setup thesis boundary. Treating that micro stop as the risk-defining structural invalidation understated risk from about 4.22% to about 0.41%.

Historical post-signal appreciation is forensic evidence only and is not forward edge proof.

## Repair contract

`MACRO_SCALP_V1` is advanced to strategy version `1.2.0-paper` with policy:

```text
MACRO_SCALP_QUALIFICATION_INVALIDATION_V2
```

The policy preserves the existing Macro Scalp TP/room/chase ceilings:

```text
min TP1 edge = 2.0%
min RR = 2.0
max TP1 edge = 4.0%
max risk = 2.0%
max local chase = 1.5%
room model = DYNAMIC_REQUIRED_TP1
```

New fail-closed admission semantics:

1. A fresh causal 15m setup `CHoCH -> BOS` sequence is required for CURRENT_PRICE Macro Scalp qualification.
2. The local S&R invalidation remains observable as `local_execution_invalid_below`.
3. The causal 15m setup BOS level becomes `setup_bos_thesis_anchor`.
4. Qualification/canonical invalidation is `min(local_execution_invalid, setup_bos_thesis_anchor)` for a LONG setup. This prevents a micro stop above the setup BOS from manufacturing artificially small risk.
5. Existing 2% Macro Scalp risk cap is then evaluated against that structural invalidation. The cap is not widened.
6. Mature support is now fail-closed for Macro Scalp admission.
7. The adapter independently rejects `structure_provenance_complete=false` as defense in depth.

This means LSK-style geometry does **not** receive a wider unsafe stop. If the actual structural invalidation makes risk exceed 2%, CURRENT_PRICE READY is rejected and the opportunity must wait for a later/requalified entry geometry.

## Preserved boundaries

```text
GLOBAL_SNR_4_PERCENT_ROOM_CHANGE = NO
CONTINUATION_V4_CHANGE = NO
SMC_DIRECTION_GLOBAL_HARD_GATE = NO
MAX_RISK_RELAXATION = NO
ANTI_CHASE_RELAXATION = NO
LIVE_ORDER_CHANGE = NO
HISTORICAL_BACKFILL = NO
```

Directional SMC remains a quality overlay. Only the causal setup structure sequence itself becomes mandatory for Macro Scalp CURRENT_PRICE admission.

## Source provenance reconciliation

The active runtime core existed in Git history but had fallen out of current `main`:

```text
historical_source_commit = 99a514432c18d5150d0ff37c75e7e71daa474046
runtime_core_blob = 1d253931be901a280185a85a73d2f5bf917fe99a
runtime_runner_blob = df33830a1c89d71a41c8ec4aab2df2dcdcf183fd
```

This branch restores the exact active runtime core/runner into current source control before applying V2. No runtime is mutated by the branch itself.

## Regression evidence

Targeted lifecycle suite:

```text
28 passed
```

Broader Macro Scalp / owner / signal-union related regression:

```text
77 passed
```

Golden regressions include:

- CTSI: missing causal setup structure must block READY;
- LSK: 15m BOS `0.1044` must become the structural risk anchor rather than reusing local stop `0.1085548`; the resulting >2% risk blocks CURRENT_PRICE READY;
- adapter: incomplete frozen structure provenance is rejected independently.

## Promotion/deployment state

This document does not claim forward performance improvement. Promotion remains `HOLD / NOT PROMOTED` until an exact merged Git SHA is deployed to the frozen PAPER runtime, runtime blob parity passes, and a subsequent autonomous cycle proves the V2 policy is loaded without new operational errors.


## 2026-09-20 correction note — target semantics

The original V2 document above records the policy as it was introduced. Later
canonical TP1/room work superseded its old 2% target/room description.

Current active Macro policy is:

```text
policy_id       = MACRO_SCALP_QUALIFICATION_INVALIDATION_V2
policy_version  = 2.1.0
strategy_version intended = 1.2.1-paper

min TP1 edge    = 4.0%
min RR          = 2.0
max raw TP1 edge= 4.0%
max risk        = 2.0%
finite resistance distance = observational
inside active resistance   = hard block
```

Macro Target Tick Ceiling V1 corrects the remaining exchange-grid issue:
canonical minimum TP1 is ceil-normalized to `tickSize` so a valid raw 4%/2R
plan is not floored below its minimum. Later targets retain floor normalization.

Historical V2 signals are immutable and are not rewritten.
