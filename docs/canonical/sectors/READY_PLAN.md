# READY + Immutable BS Plan Contract

OWNER: `V4 canonical READY owner`

INPUT: all required upstream canonical sector outputs.

OUTPUT: one immutable BS trade plan carrying identity, decision provenance, entry/invalidation, targets, exit profile and contract-version tuple.

READY is a trade signal, not a screening/watch state.

Once emitted, the immutable BS decision fields may not be rewritten by presentation or BE. Corrections require a new versioned generation/plan according to the owning contract.
