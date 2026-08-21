# SPOT V4 Incremental Generation State V1 — Phase D D4A.1

## Trigger

D4B real-data fallback proof exposed a checkpoint-record defect in the D4A independent canonical helper.

Observed failure:

```text
ValueError: NON_FINALIZABLE_GENERATION_MUST_BE_TAIL
```

This occurred after the independent helper had already passed 3/3 exact result parity against the untouched canonical owner.

## Root cause

The D4A helper marked every acceptance-none record as:

```text
finalizable=False
```

That is stricter than the proven Phase-C owner-record contract.

A historical acceptance-none generation is finalized when a newer detected generation exists, because the newer trigger closes/bounds the prior acceptance interval. Only the newest unresolved generation may remain pending.

Proven Phase-C semantics:

```text
acceptance is None:
    finalizable = next_at is not None
```

The checkpoint validator correctly rejects any non-finalizable record before the tail. The validator is not changed.

## D4A.1 fix

New source-only compatibility modules:

- `screener_v33/spot_v4/canonical_generation_full_replay_v1_1.py`
- `screener_v33/spot_v4/incremental_generation_paper_owner_canary_v1_1.py`
- `tests/test_spot_v4_incremental_generation_paper_owner_canary_v1_1.py`

The v1.1 canonical helper preserves the D4A canonical replay result and only normalizes record finalization metadata:

- non-tail unresolved records require `prior_after` and `result_after`, then become `finalizable=True`;
- newest unresolved record remains `finalizable=False`;
- malformed historical unresolved records fail closed;
- result projection is unchanged.

The v1.1 canary routes canonical control/fallback through the v1.1 helper.

## Safety

D4A.1 remains source-only:

```text
PRODUCTION_INSTALLED=False
LIVE_OWNER=False
CANARY_ENABLED=False
MAX_CANARY_SYMBOLS=3
```

No active RC1/RC1.1/live-engine/hotpath/Phase-C source is modified. No paper state, settlement, Telegram, scheduler, FAIR, policy, or live-order behavior changes.

## Validation

Before rerunning D4B:

1. exact D4A base -> D4A.1 head diff;
2. compile new modules;
3. targeted v1.1 tests;
4. prior D4A tests;
5. Phase A/B/C/D targeted regression;
6. full repository regression;
7. active runtime hashes unchanged;
8. Phase C remains STRONG_PASS with zero mismatches.

After validation, rerun D4B using the v1.1 canary/helper. D4B must still prove:

- independent helper exact parity against untouched canonical owner;
- checkpoint-missing fallback exact parity;
- forced incremental-exception fallback exact parity.
