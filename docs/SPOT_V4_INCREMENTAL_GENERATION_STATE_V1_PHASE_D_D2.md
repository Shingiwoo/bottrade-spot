# SPOT V4 Incremental Generation State V1 — Phase D D2

## Status

D1 validation completed on VPS against pinned SHA `5b99fa7c728148b39127e188934b965a6d69e021`:

- exact four-file D1 scope PASS;
- Phase-D source contract PASS;
- Python compile PASS;
- targeted Phase A/B/C/D regression: 47 PASS;
- freshness-aging contract: 2 PASS;
- full repository regression: 1013 PASS;
- active runtime baseline hashes PASS;
- Phase C continuity PASS;
- Phase D runtime deployment: NO.

At the same validation point Phase C had five completed ledger cycles and zero mismatch artifacts. This means D2 may proceed, but production ownership is still not approved.

## D2 objective

Wire the Phase-D per-symbol owner candidate into an **isolated natural-cycle harness** that uses the same live market fetch and generation detection helpers while writing only to a separate Phase-D research root.

D2 does not replace the active RC1.1 `run_cycle`.

## D2 files

- `screener_v33/spot_v4/incremental_generation_owner_cycle.py`
- `scripts/spot_v4_incremental_generation_owner_candidate_v1.py`
- `tests/test_spot_v4_incremental_generation_owner_cycle_v1.py`
- this document.

D1 files remain unchanged in D2.

## Research root

D2 state is isolated under:

```text
<runtime>/research/spot_v4_incremental_generation_owner_candidate_v1/
```

It contains only:

```text
checkpoints/*.json
latest.json
cycles.jsonl
```

It must not write canonical paper freeze/settlement state or Telegram delivery state.

## Candidate flow

```text
live discovery universe
        |
        v
existing frame fetch
        |
        v
existing full-horizon generation detection
        |
        v
Phase-D identity + checkpoint load
        |
        v
OWNER.execute_symbol()
        |
        +-- valid checkpoint
        |      -> INCREMENTAL_REPLAY
        |
        +-- missing/invalid checkpoint
        |      -> FULL_REPLAY_FALLBACK
        |
        +-- incremental exception
               -> FULL_REPLAY_FALLBACK
        |
        v
isolated checkpoint refresh/advance
        |
        v
isolated telemetry only
```

## Important D2 limitation

The D2 harness bootstrap/fallback uses a full replay from generation index zero through the shared Phase-D replay core. This is intentionally sufficient for isolated D2 wiring and workload telemetry, but **it is not yet the final production fallback promotion proof**.

Before any active owner promotion a later Phase-D gate must compare the integrated candidate path against the untouched canonical full owner path and prove exact output parity. Production fallback must remain fail-closed and independently trustworthy.

Therefore D2 status is:

```text
EXECUTION_EFFECT=ISOLATED_RESEARCH_OWNER_CANDIDATE
PRODUCTION_INSTALLED=False
LIVE_OWNER=False
```

## D2 telemetry

Per cycle:

- completed symbol count;
- incremental symbol count;
- full candidate fallback symbol count;
- fallback reason counts;
- finalized generations skipped;
- pending generations rechecked;
- new generations;
- evaluated generations;
- persistent acceptance calls;
- generation materializations;
- freshness-seed short circuits;
- freshness-seed expirations;
- cycle elapsed milliseconds;
- frame/symbol errors.

This provides the first direct measurement of how fast the owner candidate can run without paying the canonical full generation replay cost on every symbol.

## Hard boundaries

D2 must not change:

- strategy version `4.0.0-rc1-paper`;
- runtime presentation version `4.0.0-rc1.1-paper`;
- room 4%;
- freshness 12 minutes;
- risk;
- SMC;
- anti-chase;
- FAIR/scheduler;
- max symbols 60;
- paper output ownership;
- Telegram;
- live-order policy.

D2 must not call:

```text
HARNESS.freeze_feed
HARNESS.settle_all
send_stage_events
create_order
place_order
```

## D2 validation gate

Required before any natural D2 canary:

1. exact D2 branch/head SHA;
2. D1 base to D2 head scoped diff contains exactly four D2 files;
3. D1 files unchanged;
4. active RC1/RC1.1/live-engine/hotpath/Phase-C source hashes unchanged;
5. Python compile PASS;
6. Phase-D owner-cycle targeted tests PASS;
7. Phase A/B/C/D regression PASS;
8. full repository regression PASS;
9. `--contract-only` runner probe PASS;
10. Phase C mismatch artifact count remains zero;
11. no runtime mutation from validation.

## Next gate after D2 source validation

D3 should run an isolated candidate canary with a bounded symbol count first, then compare candidate projection against the untouched canonical full owner for the same causal cut.

Only after exact integrated parity and fallback independence are proven may Phase D proceed toward paper-owner canary.
