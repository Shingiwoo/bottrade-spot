# Spot V4 Strategy Owner Continuity V1.2

```text
MODEL = SPOT_V4_STRATEGY_OWNER_NATIVE_PROVENANCE_CONTINUITY_V1_2
POLICY = FROZEN_REGISTRATION_POST_ACTIVATION_V1
AUTHORITY = RESEARCH / PAPER-QUALIFICATION INPUT ONLY
P3_RELAXATION = NO
P4_RELAXATION = NO
READY_MUTATION = NO
PAPER_EXECUTION_MUTATION = NO
LIVE_ORDER_CHANGE = NO
SELECTION_USES_OUTCOME = NO
HISTORICAL_BACKFILL = NO
HISTORICAL_STRUCTURE_RECONSTRUCTION = NO
```

## Problem

Historical causal replay showed that the main bottleneck before P4 was owner-to-native-evidence continuity. Strategy Matrix / Arbitrator V2 produced promotable owners and the native owner producer froze immutable registrations, but the observation loop required that the same `detection_id` remain present in every later `latest.json` P2 snapshot. When the snapshot naturally stopped carrying the route, the registration remained on disk yet the producer moved permanently to `WAIT_P2_OWNER_RECONFIRMATION` and stopped observing 15M/5M structure.

VPS evidence before this repair contained 11 immutable owner registrations and zero owner-native signals. Each sampled owner had remained promotable for roughly 35–37 five-minute Arbitrator cycles without owner conflict before disappearing from the latest snapshot. No P3/P4 threshold defect was proven.

## Repair

V1.2 keeps the original native provenance producer unchanged and adds a narrow owner-lifecycle layer. Current P2 always has precedence. If an exact current route exists, `detection_id`, symbol, cell, lane, strategy, promotable state and safety contract must match the frozen registration; any drift fails closed.

If the exact current route is absent, the immutable registration may continue as the owner only when all of the following are true:

1. the registration was created at or after a new explicit owner-persistence activation watermark;
2. the registration contains the exact immutable `FROZEN_REGISTRATION_POST_ACTIVATION_V1` policy marker;
3. `owner_persistence_eligible=true` was frozen at registration time;
4. the frozen activation watermark inside the registration exactly matches the runtime watermark;
5. required owner identity and safety fields are complete.

Registrations created before activation are never revived. This prevents the repair from converting stored historical registrations into new forward evidence.

## Causal structure contract

The underlying V1 producer is unchanged:

- 15M is the primary structural owner;
- a bullish 15M CHoCH must occur strictly after registration;
- a later bullish 15M BOS must follow that CHoCH;
- the 5M trigger/refinement must occur at or after the accepted 15M BOS;
- only closed Binance klines are admitted;
- 1H remains secondary/context and is not invented as a structural event;
- bearish structure resets the prior bullish CHoCH/BOS sequence;
- pre-registration structure is not promotable into native provenance.

The continuity layer does not inspect TP, MFE, MAE, terminal outcome, or later performance. Early Entry outcome/terminal data is deliberately not used for selection.

## Identity and auditability

A signal created while the latest P2 route is still present records `owner_binding_source=CURRENT_P2_ROUTE`. A signal created after a qualifying frozen owner continues records `owner_binding_source=FROZEN_REGISTRATION`. Both record the exact owner-persistence policy and preserve the native provenance `detection_id`, generated `signal_id`, and provenance hash used by downstream P3/timing/P4 joins.

The existing compatibility entrypoint `research/spot_v4_strategy_owner_native_provenance_v1_1.py` remains the scheduler target so no second owner, cron, timer, or shadow is introduced. It now loads the V1.2 continuity policy and requires `FROZEN_OWNER_PERSISTENCE_WATERMARK` unless an explicit CLI watermark is supplied.

## Regression contract

Targeted staging tests cover:

1. exact current P2 owner takes precedence;
2. current-owner identity drift fails closed;
3. pre-policy registrations cannot be revived;
4. a post-policy timestamp without the immutable policy marker cannot be revived;
5. a valid post-policy registration can continue after latest-P2 disappearance;
6. frozen-owner native 15M→5M provenance passes the existing P3 validator;
7. pre-policy registrations cause zero market fetch after P2 disappearance;
8. post-policy frozen owners continue to the native structure observation path.

Staging result before PR: `8/8 PASS` plus Python compile PASS.

## Deployment requirement

Deployment must create a new immutable `FROZEN_OWNER_PERSISTENCE_WATERMARK` before activating the new compatibility runner. Existing registrations remain pre-policy and must continue to report `WAIT_P2_OWNER_RECONFIRMATION`. Only detections registered after that watermark may use frozen-owner continuation. Exact Git/runtime blob parity and a deployment receipt are required.
