# Spot V4 Owner Continuity V1.2 — Historical Causal Replay 2026-09-14

```text
STATUS = PASS_RESEARCH_REPLAY
BASE_MAIN_SHA = 364b10101c0d23fb1965d01efd3acc26f1e37370
OWNER_POLICY = FROZEN_REGISTRATION_POST_ACTIVATION_V1
AUTHORITY = COUNTERFACTUAL_DIAGNOSTIC_ONLY
PRODUCTION_MUTATION = NO
READY_MUTATION = NO
PAPER_EXECUTION_MUTATION = NO
TELEGRAM_MUTATION = NO
LIVE_ORDER_CHANGE = NO
LIVE_EXECUTION = HARD_BLOCKED
SELECTION_USES_OUTCOME = NO
P3_RELAXATION = NO
P4_RELAXATION = NO
```

## Purpose

This replay answers a narrow question raised after the live pipeline produced no new canonical PAPER signal: if Strategy Owner Continuity V1.2 had already been active for the historical P2 owners, would durable owner identity have allowed native 15M→5M provenance to appear after the transient P2 route disappeared, and how far would those routes reach through the current P3 / Entry Timing / P4 contracts?

The result is diagnostic only. It does not revive old registrations in production, does not backfill canonical state, does not create READY, and does not count as forward promotion evidence.

## Source state checked before replay

Latest Git main at replay start:

`364b10101c0d23fb1965d01efd3acc26f1e37370`

Owner Continuity V1.2 was already deployed from source merge:

`c624d9075332e2f29bd814d73be1934551f2ba28`

Production activation watermark:

`2026-09-14T04:01:16Z`

At approximately 06:31 UTC the live V1.2 owner runtime remained healthy but still had no post-policy owner registration:

```text
PRE_POLICY_REGISTRATIONS = 11
POST_POLICY_REGISTRATIONS = 0
OWNER_PERSISTENCE_ELIGIBLE = 0
OWNER_NATIVE_SIGNAL_FILES = 0
OWNER_STATE_COUNTS = {WAIT_P2_OWNER_RECONFIRMATION: 11}
P3_ROUTE_COUNT = 0
P12_STATUS = WAIT_SAMPLE
P13_STATUS = WAIT_SAMPLE
CANONICAL_READY_PAPER_COUNT = 0
```

Therefore the live deployment had not yet received a natural post-activation owner with which to exercise frozen-owner continuation.

## Replay method

The counterfactual replay used the same historical `SPOT_V4_STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V2` scheduler log and admitted only safe snapshots with:

- `integrity=PASS`;
- `outcome_used_for_arbitration=false`;
- `execution_effect=NONE`;
- no production/strategy/READY/LIVE mutation;
- `ready_allowed=false`.

For every first safe promotable route, the replay froze the exact detection/symbol/cell/lane/strategy identity as if V1.2 had been active at that first owner observation. This is a research-only counterfactual registration; it does not mutate the real registration store.

The replay then stepped through every later safe P2 snapshot. If the exact route remained present, binding source was `CURRENT_P2_ROUTE`. After disappearance, the same frozen identity continued as `FROZEN_REGISTRATION`, matching V1.2 semantics. Any current-route identity drift would fail closed.

Market reconstruction used the unchanged native owner detector and Binance Spot 5m/15m klines. Only candles whose close time was at or before the replay observation were admitted. At each simulated owner cycle, the detector used the same last-300-bar context as the live owner path:

```text
15M primary structure
  bullish CHoCH strictly after registration
  later bullish BOS
5M refinement at/after accepted 15M BOS
1H context unchanged / non-invented
```

No TP, MFE, MAE, stop result, later outcome, or terminal performance was available to owner selection, provenance selection, P3 validation, Entry Timing selection, or P4 intake.

Historical structure is reconstructed only inside this isolated diagnostic replay. It is explicitly not production backfill and is never written into the live owner/P3/P4 cohorts.

## Owner → native provenance replay result

Replay window:

```text
SAFE_P2_SNAPSHOTS = 548
COUNTERFACTUAL_PROMOTABLE_REGISTRATIONS = 11
MARKET_FETCH_ERRORS = 0
NATIVE_SIGNAL_CREATED = 4
NATIVE_SIGNAL_FROM_CURRENT_P2 = 0
NATIVE_SIGNAL_FROM_FROZEN_OWNER = 4
P3_PASS = 4
P4_INTAKE_ACCEPTED = 4
```

All four recovered native signals appeared only after their route had disappeared from the transient P2 snapshot.

| Symbol | Cell | First owner registration | Last current P2 owner | Native signal decision | Delay after P2 disappearance | Binding at signal |
| --- | --- | --- | --- | --- | ---: | --- |
| QTUMUSDT | MEDIUM_MOMENTUM | 2026-09-12 16:10:56Z | 2026-09-12 19:05:57Z | 2026-09-13 03:00:56Z | ~475 min | FROZEN_REGISTRATION |
| C98USDT | MEDIUM_TREND_FOLLOWING | 2026-09-12 18:30:57Z | 2026-09-12 21:20:56Z | 2026-09-13 02:05:56Z | ~285 min | FROZEN_REGISTRATION |
| CELRUSDT | FAST_MOMENTUM | 2026-09-13 03:40:56Z | 2026-09-13 06:35:56Z | 2026-09-14 02:55:57Z | ~1220 min | FROZEN_REGISTRATION |
| ZILUSDT | FAST_MOMENTUM | 2026-09-13 04:25:57Z | 2026-09-13 07:20:56Z | 2026-09-13 14:00:56Z | ~400 min | FROZEN_REGISTRATION |

The other seven promotable owner routes remained structurally incomplete at replay end:

```text
WAIT_15M_CHOCH = 4
WAIT_15M_BOS = 3
```

This is important: V1.2 does not turn every old owner into a trade. It only prevents owner identity from disappearing before later causal structure has a chance to complete.

## P3 result

All four reconstructed native provenance signals passed the unchanged P3 validator:

```text
P3_STATE = PROVENANCE_GATE_PASS_SHADOW
P3_PASS = 4/4 reconstructed native signals
P3_RELAXATION = NO
```

This materially changes the interpretation of the earlier strict historical replay. The previous `STRICT_P3_PASS=0` was dominated by missing exact owner-native artifacts. With V1.2 counterfactual continuity, four routes produce complete native provenance and pass P3 without relaxing the provenance contract.

## Entry Timing replay

The replay rebuilt the current `SPOT_V4_ENTRY_TIMING_PAIRED_SHADOW_V1` pair from each frozen native provenance signal using the same 15M-primary / 5M-refinement contract.

Result:

```text
TIMING_PAIR_COUNT = 4
ENTRY_WINDOW_OPEN = 4
TIMING_ERRORS = 0
```

Causal timing candidates:

| Symbol | Candidate entry at | Candidate price |
| --- | --- | ---: |
| QTUMUSDT | 2026-09-13 02:59:59.999Z | 0.965 |
| C98USDT | 2026-09-13 02:04:59.999Z | 0.01442 |
| CELRUSDT | 2026-09-14 02:54:59.999Z | 0.002141 |
| ZILUSDT | 2026-09-13 13:59:59.999Z | 0.003021 |

Therefore Entry Timing is not the blocker for these four recovered owner routes.

## Full P4 result

When the reconstructed timing pair is supplied to the unchanged P4 evaluator, all four routes advance past provenance and timing, but none becomes P4-reviewable:

```text
P4_INTAKE_ACCEPTED = 4
P4_REVIEWABLE = 0
P4_STATE = P4_SHADOW_INTAKE_WAIT_PLANNER_EVIDENCE (4/4)
```

The remaining blockers are planner evidence, not P4 threshold strictness.

FAST_MOMENTUM (`CELR`, `ZIL`):

```text
EXECUTION_INVALIDATION_EVIDENCE_MISSING
TARGET_PROVIDER_EVIDENCE_MISSING
```

MEDIUM (`QTUM`, `C98`):

```text
EXECUTION_INVALIDATION_EVIDENCE_MISSING
TARGET_PROVIDER_EVIDENCE_MISSING
V11_LANE_ENTRY_REFERENCE_MISSING
```

All four existing planner artifacts are `entry_plan_state=EVIDENCE_MISSING`. No P4 rule was relaxed to obtain this result.

## Post-selection outcome diagnostic

Only after owner/provenance/P3/timing/P4 selection had been frozen, a separate diagnostic joined subsequent Binance 5m price action. These values were not used anywhere in route selection.

| Symbol | Available horizon | MFE | MAE | +4% | +8% |
| --- | ---: | ---: | ---: | --- | --- |
| QTUMUSDT | 24h | +3.63% | -3.21% | no | no |
| C98USDT | 24h | +2.43% | -3.19% | no | no |
| CELRUSDT | ~3.9h | +2.43% | -0.28% | not yet | not yet |
| ZILUSDT | ~16.8h | +9.63% | -3.87% | yes | yes |

Aggregate at this replay snapshot:

```text
RECONSTRUCTED_SIGNAL_COUNT = 4
PLUS_4_PCT = 1
PLUS_8_PCT = 1
PLUS_12_PCT = 0
PLUS_20_PCT = 0
```

The sample is too small and horizons are not uniform, especially CELR. It is not valid evidence for WR/PF/expectancy claims.

## Interpretation

The historical evidence now isolates the funnel more precisely:

```text
TRANSIENT P2 OWNER
    ↓
OWNER CONTINUITY V1.2
    ↓
4 historical frozen-owner native signals recovered
    ↓
P3 PASS 4/4
    ↓
ENTRY TIMING OPEN 4/4
    ↓
P4 intake accepted 4/4
    ↓
PLANNER EVIDENCE MISSING 4/4
    ↓
P4 reviewable 0/4
```

Conclusions:

1. Owner Continuity V1.2 addresses a real historical false-negative mechanism. Four valid causal native provenance sequences occurred only after the original P2 snapshot stopped carrying the route.
2. The native 15M→5M provenance contract is not shown to be too strict by this cohort; all four recovered sequences pass P3 unchanged.
3. Entry Timing is also not the limiting gate for these four; all four reconstruct to `ENTRY_WINDOW_OPEN`.
4. The next demonstrated bottleneck is Entry Planner evidence continuity/completeness, specifically execution invalidation and target-provider evidence, plus the V1.1 lane entry reference for MEDIUM.
5. `P4_REVIEWABLE=0` still does not justify relaxing P4. P4 is waiting on missing upstream evidence.
6. The actual forward V1.2 cohort remains authoritative. At replay time there were still zero post-activation V1.2 registrations, so this historical counterfactual must not be promoted as forward evidence.

## Next repair boundary

The next implementation should audit the planner evidence path before changing any policy:

```text
FROZEN OWNER / NATIVE PROVENANCE
→ causal 15M / 5M timing candidate
→ execution invalidation evidence
→ target-provider evidence
→ lane entry reference (MEDIUM V1.1)
→ planner complete
→ P4 reviewable
```

The repair must preserve structural SL semantics, TP/room anti-chase constraints, exact detection/cell/lane identity, outcome-blind selection, and all current execution hard blocks. Do not manufacture planner evidence merely to increase signal count.

## Evidence

VPS research artifacts created during this replay:

```text
/mnt/spot/ext/tmp/spot_v4_owner_continuity_v12_historical_replay_probe.latest.json
  file sha256 = 25512c1434af1b294491a8cdf0ee26c8a03409f572c6e09b1f9423c0789e1490
  internal snapshot = dfd1eac7f73d680585e2330645d2f93ca26ce8718038951684ad57d80b07168b

/mnt/spot/ext/tmp/spot_v4_owner_continuity_v12_timing_replay_probe.latest.json
  internal snapshot = 3e9f283573335da6ec572c2a89ac7d1d22f46a9c06d0e83380a989c2d1505c96

/mnt/spot/ext/tmp/spot_v4_owner_continuity_v12_post_selection_outcomes.latest.json
  internal snapshot = 06e3940bdb003498dede7c3b55e53b19b6a9c5c6a02da7973ad3f34862719470
```

No scheduler entry was added and no runtime production file was modified by this replay.
