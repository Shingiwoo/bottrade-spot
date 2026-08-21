# SPOT V4 Incremental Generation State V1 — Phase D D4C

## Evidence entering D4C

D4C begins only after the independent fallback boundary is proven.

Accepted evidence:

- Phase C natural full-owner shadow reached STRONG_PASS and continued to 389/389 parity passes with zero mismatch/error at the D4B v1.1 gate;
- D3B same-symbol incremental reuse achieved 3/3 incremental replay, zero fallback/error, 74.293% cycle-time reduction, 100% generation-evaluation reduction, and 96.970% persistent-acceptance reduction against the D3A bootstrap workload;
- D3C compared Phase-D incremental candidate against untouched canonical full owner at the same causal cut: 3/3 exact parity and identical parity digests;
- D4A independent canonical helper matched untouched canonical owner 3/3;
- D4A.1 corrected checkpoint record-finalization semantics without weakening `NON_FINALIZABLE_GENERATION_MUST_BE_TAIL`;
- D4B v1.1 proved 3/3 canonical helper parity, 3/3 valid checkpoints, CHECKPOINT_MISSING fallback parity, and forced incremental-exception fallback parity.

## D4C objective

Create the **source-only runtime wrapper** required for a bounded active paper-owner canary.

D4C does not deploy or enable the canary.

New files:

- `screener_v33/spot_v4/incremental_generation_paper_owner_runtime_v1.py`
- `scripts/spot_v4_paper_rearm_rc1_1_canary_v1.py`
- `tests/test_spot_v4_incremental_generation_paper_owner_runtime_v1.py`
- this document.

No existing RC1, RC1.1, live-engine, hot-path, Phase-C, checkpoint-state, or owner-candidate source is modified.

## Default-off contract

The wrapper is disabled by default.

```text
SPOT_V4_INCREMENTAL_OWNER_CANARY_ENABLED != true
    -> exact RC1.1 patch path
    -> Phase-C observer remains active
    -> no owner-canary runtime adapter
```

Explicit enablement requires both:

```text
SPOT_V4_INCREMENTAL_OWNER_CANARY_ENABLED=1
SPOT_V4_INCREMENTAL_OWNER_CANARY_SYMBOLS=<explicit comma-separated allowlist>
```

The allowlist hard cap is three symbols.

Empty allowlist while enabled fails closed.

More than three configured symbols fails closed.

## Bounded ownership architecture

The active live engine remains the existing RC1.1 engine.

When the canary is enabled:

1. RC1 owner semantics are installed;
2. the validated outcome-replay hot-path bypass remains installed;
3. existing Telegram presentation and lossless delivery remain installed;
4. the Phase-C full-owner observer is intentionally not installed because its contract assumes full replay is the sole owner;
5. the D4C runtime adapter is installed last.

The runtime adapter wraps the existing `live.run_cycle` rather than replacing downstream freeze, settlement, stage-event, Telegram, or paper-ledger ownership.

## Non-canary symbols

A symbol outside the explicit allowlist is not intercepted.

Its detector output and all subsequent functions are delegated to the original live-engine functions.

```text
NON_CANARY_OWNER=UNTOUCHED_INLINE_CANONICAL_OWNER
```

This is the critical bounded-canary property: enabling two or three canary symbols does not route the other production symbols through the new canonical helper or the incremental owner.

## Canary symbol flow

For an allowlisted symbol, D4C observes the existing frame fetch and full trigger detection, then calls:

```text
incremental_generation_paper_owner_canary_v1_1.execute_symbol()
```

The v1.1 canary router provides:

```text
valid checkpoint
    -> incremental owner

checkpoint missing/invalid
    -> independent canonical full replay v1.1

incremental exception
    -> independent canonical full replay v1.1
```

The resulting checkpoint must validate before it is persisted.

The checkpoint is stored under:

```text
<runtime>/research/spot_v4_incremental_generation_paper_owner_canary_v1/checkpoints/<SYMBOL>.json
```

The final result projection is then injected into the existing owner control flow using a one-event synthetic projection. The existing engine remains responsible for:

- `feed_rows`;
- `stage_rows`;
- freshness/stale accounting;
- `ready_feed.json`;
- paper freeze;
- settlement;
- latest stage merge;
- stage-event append;
- Telegram delivery;
- compact summary;
- stream status.

## Second-level inline canonical fallback

D4C adds one additional fail-closed boundary.

If any of the following fails before projection injection:

- owner-canary execution;
- result contract;
- checkpoint contract;
- checkpoint validation;
- checkpoint persistence;
- projection preparation;

then the interceptor returns the original full detection list for that symbol.

The existing inline canonical generation loop then executes normally in the same cycle.

```text
INTERCEPTOR_EXCEPTION_FALLBACK=UNTOUCHED_INLINE_CANONICAL_OWNER
CHECKPOINT_WRITE_FAILURE_FALLBACK=UNTOUCHED_INLINE_CANONICAL_OWNER
```

No incremental projection is allowed to own output after an interceptor failure.

## Phase-C observer boundary

Phase C has already reached strong natural parity evidence.

When the D4C canary is disabled, Phase C continues unchanged.

When the D4C canary is explicitly enabled, the Phase-C observer is bypassed because it expects the canonical full owner to execute every generation and would otherwise observe the synthetic canary projection as though it were full replay.

D4C telemetry therefore records:

```text
phase_c_observer_active=false
```

for canary cycles.

This is not a strategy-policy change.

## Policy invariants

D4C changes none of:

- strategy version `4.0.0-rc1-paper`;
- runtime presentation version `4.0.0-rc1.1-paper`;
- room minimum 4%;
- candidate freshness 12 minutes;
- risk policy;
- SMC policy;
- anti-chase policy;
- scheduler cadence;
- FAIR selection policy;
- production max-symbol setting 60;
- Telegram presentation/delivery semantics;
- live-order prohibition.

## D4C source-validation gate

Before any runtime deployment:

1. exact D4B-v1.1 source SHA -> D4C head;
2. exact four-file D4C diff;
3. all existing protected sources unchanged;
4. Python compile PASS;
5. D4C targeted tests PASS;
6. Phase A/B/C/D targeted regression PASS;
7. full repository regression PASS;
8. default-off wrapper contract PASS;
9. explicit allowlist hard-cap contract PASS;
10. non-canary untouched-inline-owner marker PASS;
11. inline canonical fallback markers PASS;
12. no live-order/policy relaxation markers;
13. active runtime hashes unchanged;
14. Phase C continuity remains STRONG_PASS with zero mismatch artifacts.

## D4D after D4C source validation

D4D is a copied-state, no-output-effect integration proof of the actual D4C runtime adapter.

It must test at the same causal cut:

- at least one canary symbol with a valid checkpoint and incremental ownership;
- at least one non-canary control symbol through untouched inline canonical owner;
- exact final feed/stage parity against untouched canonical owner;
- checkpoint persistence and reuse;
- a forced interceptor failure proving same-cycle untouched-inline-canonical fallback;
- freeze/settle/Telegram no-op during the diagnostic;
- active runtime unchanged.

Only after D4D PASS may a controlled active paper canary deployment be considered.

## Active canary boundary

D4C itself does **not** authorize deployment.

The first active paper-owner canary, if later authorized, remains limited to at most three explicitly named symbols and must preserve independent canonical fallback plus the second-level inline canonical fallback.