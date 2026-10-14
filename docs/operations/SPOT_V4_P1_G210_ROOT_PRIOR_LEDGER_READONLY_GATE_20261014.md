# BOTTRADE Spot P1 Stage V2 — G2.10 protected prior ledger read-only gate

**Date:** 14 October 2026 (WIB). **Source-only candidate for Draft PR #1200.**
**Authority:** `WATCH_ONLY / NONE`. No cutover or trading authority change.

## Motivation

G2.7 joins the four existing protected UID979 owner snapshot identities. G2.8 reuses the original Native HTF 1H/4H/1D builder on fixture candles. G2.9 calls the existing Stage Fact derivation on a separately supplied `verified_prior_stage` fixture. None proves the real previous Stage originated in a protected root-owned native V2 journal. Combining valid but independently generated test fixtures does not authenticate a single producer/candle/Stage/receipt lineage.

## Source change

`spot_v4_s8_p1_g210_protected_prior_reader_20261014.py` introduces an **isolated, read-only** native prior Stage verifier; it neither seeds nor writes an event. Its future root-only entrypoint has a **fixed** `/var/lib/bottrade-spot-s8/stage_v2_root_writer_v1` and UID0, and rejects a nonroot process. It uses `O_NOFOLLOW` dirfd traversal, private 0700 root store, owner-only 0600 ledger and lock, stable bounded FD read, duplicate-key/nonfinite rejection, original `_check_v2_chain` contract, exact current opportunity/symbol/episode, latest-in-episode receipt id, and closed 1H/source/evaluation ordering. Reads run under a nonblocking shared lock on the same future broker lock; a busy writer yields HOLD.

A separate, explicitly named **nonroot fixture entrypoint** accepts a test directory owned by the current test UID. It does not grant root approval, validate candle origin, authorize append or issue a receipt signature. Neither entrypoint changes READY, PAPER, Telegram, BE, LIVE, services, approval markers or accounts. This component is NOT yet wired into privileged execution.

## Tests

`test_spot_v4_stage_v2_g210_protected_prior_reader_20261014.py` covers positive synthetic private V2 ledger; forbidden production call by nonroot; wrong opportunity/symbol/episode/tail; rejecting boolean index, same-bar, stale/future prior; no rewind to old receipt; tampered hash, valid-hash invalid chain, stage identity drift; torn line, duplicate keys, mode relaxation, symlink replacement and lock contention.

**Do not mark PASS without an actual test receipt against the exact committed SHA.** Earlier 1,646 selected PASS came from a different source SHA. Historical immutable fixed-SHA manifest tests remain unchanged and must never be adapted to accept this research branch.

## Still blocking P1 runtime acceptance

1. G1 independent code/security review of consolidated PR #1200; exact approved merged-main immutable release; root staging approval through a separate operator-controlled authority.
2. Independent market **UDS** broker and authenticated raw Binance closed 1H candle provenance; G2.8 on fabricated `HTFClient` does not meet this requirement. Exchange API kline values alone do not establish that a process or receipt consumed them.
3. End-to-end root process owns sole writing FD, single-use durable reservation, and immutable source/connected SO_PEERCRED+SCM_CREDENTIALS+SO_PEERPIDFD identity through native append/fsync and root-private HMAC readback. The G2.10 reader does not implement or attest these operations.
4. Actual UID979 → UID0 authorized socket, root-only private ledger provisioned, trustworthy prior/native/market linkage in the *same run*, negative crash/mount/FD/ACL/replay tests, then natural Stage/Pattern/FAST-MEDIUM-SWING BS-only receipt within the 55s UDS gate.

No synthetic-positive result, local root read, or future public REST klines may be interpreted as runtime acceptance. If protected root V2 ledger does not exist, the operator must preserve `P1_RUNTIME_HOLD / NO_CUTOVER`; never auto-create it just to pass tests.

References: Binance official Spot REST Market (GET `/api/v3/klines`): https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market ; Linux `unix(7)` socket credential contracts: https://man7.org/linux/man-pages/man7/unix.7.html .

**Status:** `G210_ROOT_PRIOR_CHAIN_READONLY_SOURCE_PREPARED / TRUSTED_MARKET_UDS_PENDING / ROOT_SOLE_WRITER_PENDING / G1_REVIEW_PENDING / P1_RUNTIME_HOLD / NO_CUTOVER`.

## G2.10 committed-source exact-SHA verification (2026-10-14)

- **Code SHA tested:** `18a1292a0bb6a0489570d85ef284690a38fe6f17` in isolated non-production Git worktree `/mnt/spot/ext/worktrees/p1-g210-pr1200-final-20261014`. Runtime `/home/coin_screener_v4_0_0_rc1_1` and active services were not changed.
- Python 3.14.4; tests invoked with pytest from the installed separate Futures testing venv, pandas/numpy imported from existing Spot runtime's read-only venv site-packages. This mixed test environment is not production release attestation.
- Focused combined G2.10 + T14 + G2.9: **68/68 PASS**.
- Selected repository regression: **1,272/1,272 PASS** across **63 changed test files**, 11 NumPy deprecation warnings. Four historic immutable fixed-SHA manifest tests are intentionally excluded unchanged. This is not all repository tests, GitHub CI, independent review or natural run.
- One initial source QA run at `a9164726...` had **21 PASS / 1 FAIL** due a test's stale-as-of fixture taking the freshness branch before the intended same-bar guard. Fixture timestamp corrected, no runtime policy relaxed; subsequent 22/22 passed and combined G2.10/G2.9 36/36 passed before the hardening changes.
- Extra hardening tested: exact global ledger row count/tail (not just last episode row), current source-close on 1H boundary within 2h of evaluated time, `O_NONBLOCK` open for the private ledger and T14 storage metadata inspection (FIFO cannot hang preflight), and a **2,048-row** bounded safety cap. Exceeding the cap returns explicit HOLD and requires reviewed storage strategy; never prune or reset native history to bypass it.
- Added one **synthetic G2.10→G2.9 fixture integration test** that reads the previous Stage from a private on-disk V2 ledger and uses the existing Stage Fact recomputation with a consistent native test packet. The result remains `market_issuer_authenticated=false`, `root_commit_signed=false`, `runtime_acceptance_authorized=false`. This is not G2.8→G2.9 authenticated production candle linkage.
- Git main and the legacy root-free BS paper runtime are untouched; this is still **Draft PR #1200 / source QA only**. G1 independent security review, true trusted market UDS issuer, root-issued durable reservation, process-to-fsynced-receipt binding, root-only signer and natural BS-only acceptance are not complete.

**G2.10 source conclusion:** `G210_PROTECTED_PRIOR_READER_SOURCE_QA_PASS / ROOT_LEDGER_ABSENT_RUNTIME / G1_REVIEW_PENDING / G211_ROOT_BROKER_PENDING / P1_RUNTIME_HOLD / NO_CUTOVER`.


## Documentation governance follow-up — final docs-only HEAD

- Exact docs-only HEAD after focused source SHA: `e88aa4fcb54dd3428515af9e76f1f69c9792a2c3`. `git diff 18a1292a..e88aa4fc` confirmed only this G2.10 runbook and the consolidated review runbook changed; no source/tests/runtime files changed after the 1,272 PASS.
- `python scripts/check_documentation_sync_v1.py --base aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6 --head HEAD`: **DOCUMENTATION_SYNC=PASS**, 145 changed paths, `CHANGELOG.md` already included in cumulative PR diff.
- A separate optional docs test suite returned **13 PASS / 1 FAIL**. The failing legacy `test_pull_request_workflow_runs_fail_closed_checker` expects `pull_request:` workflow trigger, while existing `.github/workflows/documentation-sync.yml` is deliberately parked with `workflow_dispatch:` under the repository zero-paid-CI policy. Exact workflow blob `52a33a438a45129188c656ab76d76ae0a50dc59a` is identical at the unchanged `main` baseline and PR HEAD. This is **baseline policy/test drift, not a new G2.10 behavior regression**. Do not enable hosted CI or weaken policy just to clear the test.
- GitHub CI status was not used as source acceptance. All G1/G2.11/G3 runtime release gates remain pending.
