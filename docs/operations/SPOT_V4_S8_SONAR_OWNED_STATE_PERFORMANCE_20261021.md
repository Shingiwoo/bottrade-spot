# S8 P0 — Unified Attention Sonar CLI-owned state copy-elision

**Date:** 2026-10-21 WIB
**Change ID:** `SPOT_V4_S8_SONAR_OWNED_STATE_PERFORMANCE_20261021`
**Owner:** existing Unified Attention Sonar observer; no new process, timer, network, source, or order authority.
**Status:** SOURCE-ONLY PERFORMANCE EXPERIMENT; NOT DEPLOYED; fixed 15-second child timeout unchanged.

## Audit / problem

The Unified BS launcher `_run_unified_attention_sonar_sidecar()` has a strict `subprocess.run(..., timeout=15)` deadline. A read-only production journal review found **42 of 42** observed Sonar sidecars `FAIL_OPEN/TimeoutExpired` from 2026-10-21 12:01–15:23 UTC. State v1 `forward_state.json` has 73,976 registrations and occupies 212.31 MiB. State v2 `forward_v2_state.json` has 40,539 registrations and occupies 132.14 MiB (older checkpoint). Both trackers currently `deepcopy(dict(prior_state or {}))` on every cycle, making an entire second historical registration graph despite the CLI owning a freshly parsed JSON object that it does not use after the update.

Isolated read-only profile at nice +15: v1 parse 2.172 s, serialize 2.794 s; v2 parse 1.189 s, serialize 1.521 s. These numbers are *phase-only*, not an end-to-end guarantee.

## Minimal research change

- Add optional keyword `owned_prior_state: bool = False` to the existing `update_forward_tracker()` and `update_forward_tracker_v2()` only. By default both use the exact prior defensive deepcopy behavior. If and only if the caller explicitly opts in and `type(prior_state) is dict`, trackers reuse and mutate the **caller-owned in-memory dictionary**, avoiding a second deep copy. Other Mapping types fall back to deepcopy.
- The existing CLI explicitly opts in for **only** `prior_forward_state = load_json(forward_state_path)` and `prior_forward_v2_state = load_json(forward_v2_state_path)`. These two freshly parsed JSON dictionaries have no other consumers in the cycle, and are not shared with another process/thread.
- No previous disk file is ever mutated by object identity: the input is an in-memory JSON decode. Atomic JSON snapshot publishing, ordering, exact schema, registration IDs/history, milestone semantics, defaults, provenance and output filenames remain unchanged.
- **No** optimization of optional shadow root, no pruning/sampling, no skip of v2, no feature flag that could authorize BUY/READY, no timeout extension, no scheduler/restart/writer cutover.

## Frozen fixture regression

Four new tests in `tests/test_spot_v4_unified_attention_sonar_owned_state_performance_v1.py` cover:
1. V1 default-copy safety, opt-in identity and byte-equivalent structured output with 40 registrations; two successive cycles including missing prices.
2. V2 default-copy safety, opt-in identity, causal source validity and full output parity with 35 registrations.
3. Exact ordinary `dict` ownership required; arbitrary Mapping subclass falls back to a defensive copy.
4. CLI opt-in limited to two exclusively owned `load_json` values.

Existing full Unified Attention Sonar, atomic cleanup P0.1, and fixed 15-second sidecar P0.4 regression suites also required. Initial comparator test was corrected to use the **same JSON-loaded key ordering** for both modes; stable sorting by `pulse_at` retains source registration insertion order on ties.

**Focused suite: 37 PASS.**

## Production-sized **in-memory read-only** measurement

Both alternatives loaded the same existing state file under root, with `nice +15`, memory/CPU resource limits, no live state/ledger writes, no exchange access, and file inode/size/mtime unchanged:

| Tracker | Existing deepcopy | CLI-owned dict | Speedup | Input registrations | Identical summary digest |
|---|---:|---:|---:|---:|---|
| V1 | 2.891 s | 0.763 s | **3.79x** | 73,976 | SHA256 `b13867415696de7a8750c4cd37d5837b95e79a6ca2435e82e1020873c99c80d6` |
| V2 | 1.757 s | 0.525 s | **3.35x** | 40,539 | SHA256 `700066fe1ff7d7d874aa714dc19d091708d1235052465348eb5ede77206f9452` |

Measured savings for two tracker compute passes: **3.360 s**, not including parse, downstream serialization, disk I/O and other Sonar computations. SHA values here fingerprint a normalized summary in the isolated benchmark; no promise of end-to-end runtime below 15 seconds or cycle recovery is made.

## Gates before any runtime deployment

- Canonical governance, Git-first PR, exact immutable reviewed SHA, test parity, protected rollback and original runtime-owner review.
- Frozen end-to-end Sonar replay using production-sized **isolated copies**, with both V1 and V2 included, within the **original 15 s budget**, under realistic contention; phase timing, source-freshness and peak memory inspection.
- If 15-second replay still fails, **do not deploy** this alone as a timeout fix. Continue identifying large serialization/publishing bottlenecks; any deadline change requires separate evidence and governance.
- No live Web 8877/PAPER/READY/BE/Telegram/Trading mutations, no orphan cleanup or D1 data backfill in this change.
- Keep issue [#1438](https://github.com/Shingiwoo/bottrade-spot/issues/1438) open until full end-to-end verification and a separate production change approval.

**Rollback:** source Git revert; production unaffected because this source-only research change was not deployed. The live atomic JSON exception cleanup from prior work remains independent.
