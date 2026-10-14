# P1 G2.10–T16 one exclusive-lock trial, prior → consume → fsync

Date: 2026-10-15 WIB. Draft PR #1200. **SOURCE TEST ONLY — NOT ROOT RUNTIME, NOT P1 ACCEPTANCE.**

## Exact integration change

Changed the EXISTING `scripts/ops/spot_v4_s8_p1_v2_t16_durable_reservation_trial_20261014.py`, not a new decoder/detector/strategy/UDS. New optional `test_locked_g210_prior_args` on the **existing nonroot trial**. The legacy T16 trial interface stays available so its historical tests are not rewritten. Optionality means this function is **not** a deployable production root entrypoint.

Under the SAME acquired nonblocking `LOCK_EX` on `.root_writer.lock`, before consuming any reservation token:

1. Validate existing root-like private FD store and current V2 ledger chain; validate T15 synthetic exact run and peer context. **All issuer, source-release and operator credentials are injected by the TEST harness**, not root-authenticated.
2. Require exact G2.10 selection arguments: symbol, opportunity ID, episode index, prior receipt id, global ledger count and tail id, exclusive 1H source boundary, evaluated-at.
3. Call existing G2.10 `_select_prior(dirfd, owner_uid=test_owner_uid, ...)` **without acquiring/releasing a separate G2.10 shared lock**. The *same* T16 exclusive lock remains held during prior selection, reservation journal durability, native append/fsync and callback.
4. Fail closed before consuming token on a stale global ledger, missing/wrong latest episode, untrusted prior row or mismatch between G2.10 prior Stage's market context/stage and the new Native Stage receipt's previous-stage/previous-receipt IDs. No fallback seed.
5. Read durable reservation journal, reject replay, write `CONSUMED_PRE_APPEND`, fsync journal + dir FD, append canonical native V2 receipt, fsync, invoke existing optional **TEST-ONLY** post-fsync callback while holding same lock; no output is signed.
6. Re-open and compare `.root_writer.lock` pathname metadata against the *actual locked FD* immediately after flock, before token consumption, and after post-fsync callback. Require regular private mode 0600, expected owner, same filesystem and inode, link count one. Swapped inode/mode or missing lock path yields HOLD; after-fsync failure has ambiguous committed bytes and a BURNED reservation, never a positive runtime receipt or auto-retry.

Test probes use a second OS process to verify shared-lock denial during post-fsync, not a misleading second descriptor on the same process. Injected crash between durable journal and native append burns the token. Replacement of the lock inode after append forces HOLD despite native bytes already being present, and retry cannot append a second row.

Linux `flock` is **advisory**, associates locks with an open file description, and is not a root authority or proof of exclusive write against malicious privileged actors. See https://man7.org/linux/man-pages/man2/flock.2.html. Real production must have root-owned immutable access policy, trustworthy acquired FD, no unauthorized cooperating/noncooperating writers or path replacement, and verified filesystem/mount assumptions.

## Verified tests

**Exact tested source SHA `f948ba66f8650ff9b1743237565143ec1204c521`.**

- **19/19 new G2.10–T16 focused cases PASS** including exact positive locked read, 8 stale/mismatched prior variants, 4 Native stage-link divergences, replay after simulated crash, held exclusive lock through fsync in subprocess, lock inode replacement, denial of forged success after fsync, and missing prior rejection.
- **59/59 combined focused tests PASS** for G2.10 protected prior, existing T16 durability and new G2.10–T16 lock integration.
- **1,481/1,481 selected regressions PASS** across **73 changed test files**, 11 existing NumPy warnings; four historic immutable exact-SHA manifest suites excluded. This is **not full CI**, G1 human review, privileged service/provenance or G3 natural acceptance.

All positive prior data in tests is seeded by a **pytest-only mock** of historical verified V1 owner approval. That is synthetic fixture scope, NOT an authority token or accepted root/native genesis. Real UID0 prior store is absent; G2.10 natural prior cannot currently be selected.

## Why G2_RUNTIME_TRANSACTION ≠ PASS yet

**Still missing (G2 production blockers):** dedicated `spotv4observe` observer account/state and independently approved root issuer/executable/runtime/UID/cgroup, authenticated original Binance HTTP response body over a production UDS with SO_PEERCRED+SCM_CREDENTIALS+SO_PEERPIDFD pinned **through final native commit**, actual G2.7B owner root FD evidence, verified immutable release SHA and dependencies, actual root-only G2.10 source under production exclusive ledger FD lock, actual G2.9 content recompute in that same transaction, root-issued bounded single-use reservation, protected root HMAC key, sole UID0 writer/native bytes readback and signed receipt, replay/crash/rollback under independent review.

Production root store `/var/lib/bottrade-spot-s8/stage_v2_root_writer_v1`, root broker approval, observer account/state, and PAPER approval marker were **ABSENT** in the latest read-only VPS check. Legacy BS timer remains ACTIVE, S8 PAPER and S8 market broker INACTIVE. Nothing installed or started by this session. G1 independent reviews of Draft PR #1200 remain **zero**, no independent reviewer may be simulated. G3 natural WATCH-only Stage, 14 Patterns, FAST/MEDIUM/SWING cannot be accepted while G1 and G2 trusted production are incomplete.

**Decision: `G210_T16_SINGLE_EXCLUSIVE_LOCK_SOURCE_QA_PASS / G2_ROOT_TRANSACTION_RUNTIME_HOLD / G1_INDEPENDENT_HOLD / G3_NATURAL_HOLD / P1_RUNTIME_HOLD / NO_CUTOVER`.**

Official Binance Spot market Klines contract (no endpoint changes this session): https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market
