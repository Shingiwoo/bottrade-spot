# Opportunity Contract

OWNER: `V4 tracker/admission/generation/rearm`

INPUT: eligible discovery observations.

OUTPUT: `opportunity_id`, lineage/generation identity, lifecycle state, freshness/requalification state.

MAY NOT CHANGE: strategy family, profile, entry geometry, targets, exchange execution.

A signal generation may terminal while the opportunity remains eligible for later requalification under a fresh immutable generation identity.
