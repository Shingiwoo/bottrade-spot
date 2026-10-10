# SPOT V4 Weekly Macro M9F — checkpoint planner and source readiness

**Date:** 2026-10-08 (WIB)
**Stage:** RESEARCH_ONLY / NO_PRODUCTION_ACTIVATION
**Authority:** `decision_authority=NONE`, `ready_effect=NONE`, `execution_effect=NONE`

## Implemented in Git

- `screener_v33/spot_v4/macro_reaction_scheduler_v1.py` implements a **pure planner** for T0, T+5M, T+15M, T+1H, and T+4H; no cron, service, network call, production file mutation, or reaction publication.
- Requires an immutable verified M2 `OFFICIAL_ACTUAL` event state.
- Each checkpoint has a bounded time window. Checkpoints missed without timestamped causal evidence return `MISSED_NO_CAUSAL_SNAPSHOT` rather than backfilling live prices.
- The causal source gate checks BTCUSDT SOP V2 packet, BTC spot flow (volume and taker ratio), futures flow (OI, funding and taker ratio), US2Y, US10Y, DXY, and oil, each with source and timestamp.
- Unknown/missing/stale/lookahead values produce `WAIT_SOURCE`, not M3 snapshots.
- `READY_FOR_M3_BUILDER` indicates *input-gate satisfaction only*, **not** that a publisher/executor has been built or activated.

## Blockers found in production (read-only SentinelX)

- No `macro_reaction_dispatcher_v1.py` is installed.
- No M9F automatic reaction-run state exists.
- Existing FOMC T+4H BTC and cross-market input files are manual historical inputs, not independently verified continuous feeds.
- No current, point-in-time packet plus complete cross-market feed was found for all reaction checkpoints.
- `SPOT_V4_MACRO_REACTION_AUTO=0` must remain unchanged.

## Next development requirements

1. Build source adapters with UTC observed timestamps, provenance, age limits, and checkpoint-as-of query guarantees.
2. Validate BTC spot/futures packet freshness and US2Y/US10Y/DXY/oil data around T0, +5m, +15m, +1h, +4h in an isolated canary. If timestamps or revisions are unavailable, fail closed.
3. Wire M9F scheduler to `macro_automation_v1.py` only after source controls pass. Include immutable M3 snapshot publication, idempotency, bounded retries and backfill prevention.
4. Full tests; Git-first PR; exact SHA staging; natural Unified BS cycle; no trading changes; only then consider `REACTION_AUTO=1`.

**Do not claim M9F production-ready or automated M3 reaction completed based on planning-only tests.**