# BS → BE Handoff Contract

BS OWNER: `canonical READY feed adapter`
EXECUTION OWNER: `Shingiwoo/Bottrade-execute`

INPUT TO HANDOFF: immutable canonical BS plan.

OUTPUT: transport/registry artifact consumable by BE.

BS ends at the immutable plan. BE may perform account routing, exchange filters, order construction, submission and fill-management mechanics consistent with that plan.

BE MAY NOT: select a different coin, change lane/strategy/profile, redesign entry/invalidation/targets, or manufacture a BS READY decision.

## Phase 8D isolation boundary — 2026-09-22

Phase 8D creates an isolated Unified BS canonical READY feed, but does not
connect that feed to BE.

At initial READY-authority activation:

```text
Unified READY owner = active
Unified BE consumer = NOT CONNECTED
BE_MUTATION = NO
LIVE_ORDER_CHANGE = NO
```

The existing BE/transport path remains unchanged until a separate reviewed
consumer cutover. The disconnected feed cannot submit an exchange order.
