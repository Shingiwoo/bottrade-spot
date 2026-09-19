# BS → BE Handoff Contract

BS OWNER: `canonical READY feed adapter`
EXECUTION OWNER: `Shingiwoo/Bottrade-execute`

INPUT TO HANDOFF: immutable canonical BS plan.

OUTPUT: transport/registry artifact consumable by BE.

BS ends at the immutable plan. BE may perform account routing, exchange filters, order construction, submission and fill-management mechanics consistent with that plan.

BE MAY NOT: select a different coin, change lane/strategy/profile, redesign entry/invalidation/targets, or manufacture a BS READY decision.
