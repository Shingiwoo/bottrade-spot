# M9F Canary Archive / Immutable Snapshot Gate — 8 October 2026

**Scope:** Git-only, research testing. No production cutover/flag changes.

## Why a separate archive?

`macro_reaction_snapshot_v1.publish_reaction_snapshot()` already publishes
immutable event snapshots **and updates canonical latest pointers**. That
operation must not be called from M9F until official-source availability,
historical time alignment, source entitlement, retries and natural event
canaries pass.

This phase introduces `macro_m9f_canary_archive_v1.py`:

- Accept only an already complete M9F checkpoint dry-run status
  `DRYRUN_M3_BUILT_NOT_PUBLISHED`, with *verified M2 actual* and a valid
  checkpoint window (T0, T+5M, T+15M, T+1H, T+4H).
- Reverify M2/M3 event and state identity, baseline identity, deterministic
  M3 snapshot ID, `NONE` authorities and M3 source timestamps.
- Demand exactly eight source manifestations: BTC Spot, OI, funding, taker
  and US2Y, US10Y, DXY, oil. Cross-market rows must be available, sourced,
  and consistent with the M3 manifest.
- Cross and BTC legs are constrained by the checkpoint source-age policy;
  future data, post-cutoff retrieval, stale data and conflicting evidence
  are rejected.
- Generate a pure intent `prepare_m9f_canary_archive(dryrun,event_state=...)`;
  no filesystem writes.
- Optional `write_m9f_canary_archive(...,allow_canary_write=True)` accepts
  **only** a directory literally named `m9f_canary_v1`, excludes canonical
  `spot_v4_weekly_macro_context_v1` and `reaction_snapshots` ancestry, and
  creates immutable snapshot files with `O_EXCL` and fsync.
- Reusing an identical canary is idempotent; a different payload at the same
  identity raises `IMMUTABLE_CANARY_COLLISION`. It **never** updates
  `latest.json`, `latest_reaction_snapshot.json`, baseline, or M7 revision.
- `audit_m9f_canary_archive()` reports `ARCHIVE_MISSING`,
  `ARCHIVE_VALID` or `ARCHIVE_TAMPERED` without repairs or writes.

## Tested behaviors

- five controlled T0/+5M/+15M/+1H/+4H fixture checkpoints;
- idempotent archive replay and mutation collision;
- no canonical latest-pointer change;
- missing/stale/future cross-market and BTC source checks;
- mismatched event identity and deterministic snapshot ID;
- corrupt file and missing archive checks;
- invalid namespace, explicit-opt-in, symlink and tampered payload checks.

**All five checkpoint fixtures are simulated. This is not proof that real
US2Y/US10Y/DXY/WTI event feeds are available.** The canary archive cannot
constitute production M9F publication authorization by itself.

## Source / cost findings

- Public Treasury and Fed/FRED yields are useful macro references, but
  typically not dependable five-minute intraday ticks across release hours.
- Trading Economics API documentation includes intraday market endpoints,
  but pricing is subscription-based. No subscription or key was purchased
  or enabled.
- Earlier public chart endpoint probes did not produce an approved quartet
  of US2Y/US10Y/DXY/WTI quotes within the M9F freshness windows.
- Do not infer US2Y from a US 2-year bond future, a 5-year yield, or a
  daily-close series. Do not relabel the time of retrieval as the source
  observation time.

## Remaining milestones

1. Verify licensed and timestamped intraday providers, especially direct
   US2Y and US10Y yield series; no paid provider without user approval.
2. Bind real provider observations to M9F source contracts at each
   scheduled event checkpoint; retain the original source record IDs.
3. Add actual M9F persistent job execution with atomic leases,
   bounded retries, immutable official snapshots and recovery tests.
4. Run event-based five-checkpoint canary, source hash/runtime parity and
   exact SHA root cutover before enabling `SPOT_V4_MACRO_REACTION_AUTO`.

**Current recommendation: REACTION_AUTO=0**. No production install,
service/timer restart, trading effect or extra spend in this PR.