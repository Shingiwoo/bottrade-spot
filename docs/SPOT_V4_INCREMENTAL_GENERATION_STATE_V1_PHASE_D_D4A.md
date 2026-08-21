# SPOT V4 Incremental Generation State V1 — Phase D D4A

## Status entering D4A

Phase C has reached STRONG_PASS and Phase D has completed D3 canonical parity.

Accepted evidence before D4A:

- Phase C: 6+ natural evidence cycles during D3 work, 244/244 parity PASS at the last recorded continuity check, zero mismatch artifacts;
- D1 owner-candidate contract and freshness-aging regression PASS;
- D2 isolated owner wiring PASS;
- D3A bootstrap: 3 symbols, 3 checkpoint-missing full fallbacks, zero errors;
- D3B same-symbol incremental reuse: 3/3 incremental, zero fallback, zero errors;
- D3B cycle duration: 90,540 ms bootstrap -> 23,275 ms incremental (-74.293%);
- D3B generation evaluation reduction: 100%;
- D3B persistent-acceptance reduction: 96.970%;
- D3C same causal cut against untouched canonical full owner: 3/3 exact parity, zero mismatch, identical parity digests;
- D3C candidate wall time 25,339 ms vs canonical 89,036 ms.

D3C closes the common-mode risk between the Phase-D incremental candidate and the D2 candidate fallback, but it does not yet authorize an active runtime owner change.

## D4A objective

Create the **source-only** contract required for a bounded paper-owner canary.

D4A deliberately does not wire or deploy the canary into the active RC1.1 wrapper.

The critical addition is an independent canonical per-symbol fallback that does not call the Phase-D incremental replay core.

## New files

- `screener_v33/spot_v4/canonical_generation_full_replay.py`
- `screener_v33/spot_v4/incremental_generation_paper_owner_canary.py`
- `tests/test_spot_v4_incremental_generation_paper_owner_canary_v1.py`
- this document.

No existing runtime file is modified by D4A.

## Independent fallback contract

`canonical_generation_full_replay.py` mirrors the existing live owner generation loop directly:

```text
detection
  -> persistent acceptance
  -> generation materialization
  -> evaluate_generation
  -> fresh-generation rearm decision
  -> current-cycle freshness
  -> break only on first fresh qualified READY
```

It intentionally does **not** import or call:

```text
incremental_generation_replay
replay_incremental_tail
```

The helper returns only pure per-symbol replay material:

```text
result
records
counters
```

It does not freeze, settle, write Telegram state, or create orders.

## Bounded canary router

`incremental_generation_paper_owner_canary.py` uses an explicit symbol allowlist.

Default hard cap:

```text
MAX_CANARY_SYMBOLS = 3
```

The source-only status remains:

```text
PRODUCTION_INSTALLED=False
LIVE_OWNER=False
CANARY_ENABLED=False
```

Routing:

```text
symbol not in allowlist
    -> CANONICAL_FULL_REPLAY_CONTROL

symbol in allowlist
    -> OWNER.execute_symbol()
       -> valid checkpoint: INCREMENTAL_REPLAY
       -> checkpoint missing/invalid: independent canonical full replay
       -> incremental exception: independent canonical full replay
```

No symbol may enter canary ownership through automatic FAIR selection or broad rollout in D4A. The allowlist must be explicit and bounded.

## Policy invariants

D4A changes none of:

- strategy `4.0.0-rc1-paper`;
- runtime presentation `4.0.0-rc1.1-paper`;
- room minimum 4%;
- freshness 12 minutes;
- risk;
- SMC;
- anti-chase;
- scheduler / FAIR;
- production max symbols 60;
- Telegram semantics;
- live-order policy.

## D4A validation gate

Before any canary wrapper is built or deployed:

1. exact D3 base SHA -> D4A head verification;
2. exact four-file D4A diff;
3. all D1/D2 and protected RC1/RC1.1/live engine/hotpath/Phase-C files unchanged;
4. Python compile PASS;
5. D4A targeted tests PASS;
6. Phase A/B/C/D targeted regression PASS;
7. full repository regression PASS;
8. independent canonical helper source contains no Phase-D replay-core dependency;
9. canary allowlist hard cap test PASS;
10. source has no paper freeze / settlement / Telegram / order side effects;
11. active runtime hashes unchanged;
12. Phase C remains STRONG_PASS with zero mismatch artifacts.

## D4B after D4A source validation

D4B must prove the new independent fallback against the untouched canonical owner on real bounded data:

- same symbols;
- same causal cut;
- canonical helper vs untouched owner projection exact parity;
- force checkpoint missing on at least one canary symbol and prove `FULL_REPLAY_FALLBACK` result equals untouched canonical;
- force an incremental exception and prove the same independent canonical fallback result;
- no active paper/output mutation.

Only after D4B PASS may a separate paper-owner canary wrapper be introduced.

## Promotion boundary

Even after D4B, the active owner remains unchanged until a bounded paper canary wrapper passes source validation and a controlled deployment gate.

First active paper canary, when eventually authorized, must remain bounded to at most three explicit symbols and retain per-symbol independent canonical fallback.
