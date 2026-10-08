# Weekly Macro M4: Separate Context Health from M3 Reaction Evidence

**Date:** 8 October 2026
**Change type:** additive read-only metadata; no trading authority.
**Activation:** Git only, not yet deployed to production.

## Observed production limitation

The FOMC minutes `T+4H` M3 reaction snapshot `MRS-da11d2f7049daac86f041fa8`
was published using an existing BTC SOP packet. However the M3
`cross_market` values for US2Y, US10Y, DXY and oil were each
`UNAVAILABLE`, with no observed timestamps and no source references.
The existing `CURRENT_MACRO_CONTEXT.source_complete=true` reflected
the validity of M1/M7 baseline/revision/current macro context, not full
M3 reaction source coverage.

## Added M4 fields

- `reaction_source_status`: `NO_SNAPSHOT`, `PARTIAL`, `COMPLETE`
- `reaction_source_complete`: separate boolean for M3 evidence coverage
- `reaction_missing_sources`: explicit missing cross-market and BTC flow fields

M3 COMPLETE requires numeric, sourced, causal, sufficiently close-in-time
(10-minute maximum age) cross-market observations for US2Y, US10Y, DXY
and oil, plus usable BTC spot and futures flow values.

The existing M4 `source_complete` and `degraded_sources` are left
unchanged to avoid conflating macro context availability with the presence
of a reaction snapshot. New fields propagate in `macro_context_ref`.

**Important:** `reaction_source_complete=true` only means M4 can
see sufficient values and their basic time coverage. It is NOT automatic
M9F authorization. The separate M9F point-in-time gate additionally
requires original provider timestamps, BTC capture sidecar bound to
canonical packet hash, verified M2, exact checkpoint window, and source
freshness. As of Oct 8 M9F is not production-ready.

## Non-mutation

No change to BTC price, direction/path revision, scoring, READY, Paper,
Telegram, BE, or live order logic. `REACTION_AUTO=0` remains.

New metadata is available in code after exact SHA runtime installation.
The front-end/UI should expose the reaction coverage fields separately
from macro status in a later audited UI phase.