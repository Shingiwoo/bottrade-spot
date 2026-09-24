# Spot V4 PAPER PRE_TP1_FAILURE_V1

Date: 2026-09-24

Status: **PROMOTED TO PAPER EXECUTION**

## Scope

This release promotes a PAPER-only position-management rule after Canonical BS
READY has already been filled.

It does not modify the immutable BS plan, Canonical READY, target prices,
structural invalidation, Lane, Strategy, Profile, or live orders.

Hard invariant:

```text
1 symbol = 1 active position
add position = forbidden
same-symbol new READY while owner active = TRIGGER_ONLY_NO_NEW_POSITION
additional capital = 0
```

## Policy

Only new PAPER signals admitted after deployment carry the policy:

```text
PRE_TP1_FAILURE_V1

30m after fill:
  TP1 not hit
  structural invalidation not hit
  cumulative MFE < 0.30%
  => close PAPER exposure

60m or later:
  TP1 not hit
  structural invalidation not hit
  cumulative MFE < 1.00%
  => close PAPER exposure
```

There is no hard rule of "60 minutes without TP1 = close". A position that has
made meaningful progress remains open.

The economic close is recorded as:

```text
position_state = CLOSED_PRE_TP1_FAILURE
```

Observation continues after the economic close. This preserves counterfactual
evidence if the symbol later reaches TP1 or structural invalidation.

## Same-symbol trigger integration

The existing x2/x3/x4 Signal Dev trigger remains supporting evidence only. At a
PRE_TP1 failure close the system freezes:

- trigger count;
- trigger signal IDs;
- whether a same-symbol fresh trigger existed;
- MFE / MAE / current move;
- elapsed minutes;
- checkpoint and threshold;
- PAPER exit time and price.

A trigger does not by itself close the owner, reopen a position, or add capital.

## Evidence used for promotion

A causal Binance Spot 1m replay was run from each paper fill on the resolved
Signal Dev cohort available immediately before implementation:

```text
resolved       = 171
INVALID-first  = 133
TP1-first      = 38
```

At 30m, among positions still unresolved:

```text
INVALID-first median MFE = 0.722%
TP1-first median MFE     = 1.429%
```

At 60m:

```text
INVALID-first median MFE = 1.121%
TP1-first median MFE     = 2.092%
```

Sequential replay of the promoted 30m/60m thresholds produced:

```text
exit candidates       = 47
eventual INVALID      = 45
eventual TP1          = 2
INVALID precision     = 95.74%
INVALID recall        = 33.83%
TP1 cohort harmed     = 5.26%
mean checkpoint return ~= -0.33%
checkpoint distribution = 27 at 30m, 20 at 60m
```

These are in-sample PAPER replay statistics. They justify PAPER promotion but
are not evidence of live profitability.

The forward same-symbol trigger evaluator had only three post-activation x2
samples at review time, so trigger presence is deliberately not a standalone
exit gate.

## Compatibility

- Existing signals are not backfilled with the new policy.
- Existing immutable plan hashes and target hashes remain protected.
- FULL_TP1_V1 remains the Canonical BS exit profile.
- Post-TP1 observation of TP2+ is unchanged.
- Structural invalidation remains unchanged.
- Telegram continues to edit the same Signal Dev message.
- BE/live order connectivity remains unchanged.
- `live_order_change=false`.

## Acceptance requirements

- targeted Signal Dev contract tests PASS;
- Python compile PASS;
- runtime source must match the exact merged Git SHA blobs;
- Signal Dev timer remains active;
- service result remains success;
- first natural post-deploy cycle must expose the policy in new PAPER signals;
- deployment receipt records exact SHA and runtime blob parity.
