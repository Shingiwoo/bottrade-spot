# P1.1 T6 — Protected BS State FD Verification (Research Only)

**Date:** 2026-10-14 WIB. **Upstream:** PR #1189 T5 (`523ca2f8d2ddc491cb0a5c8e5b0ef5d69e048912`), layered on #1188, #1187, #1186, #1185, #1184, #1153. Standalone V2 PR #1183 separately open. **No GitHub APPROVED review, merge, root stage, live acceptance or cutover.**

## Confirmed source issue

T4 natural one-shot operator verified an owner-owned protected file by `Path.lstat()` and then performed a second independent `Path.read_bytes()`. Even though the author checked mode and symlink before reading, a UID979 writer could replace the path between operations (TOCTOU). The four source `latest.json` readers likewise trusted an earlier path-based check rather than an attestable open descriptor. A symlink in intermediate `research` or per-sector directories also needed protection. In the **read-only SentinelX account**, attempts to inspect the protected BS research state returned `PermissionError`; this is **NOT** evidence that files are absent.

## T6 fix, source-only

- `scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py` now uses a single `_read_bs_owned_blob(path,allow_missing=False,owner_uid=979)` for the four canonical source packets and V2 owner ledger. Starting from the exact canonical BS root, it opens `research` and the named owner directory with `O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC` relative to a verified directory descriptor, and opens `latest.json` or `stage_episode_continuity_v2.jsonl` with `O_NOFOLLOW` relative to the verified owner directory. Each directory's UID/mode is checked by `fstat` on the **opened descriptor**.
- The final **same file descriptor** must be regular, owner UID979, mode exactly **0600**, a single link, and not larger than 8,000,000 bytes. Reads are limited to 8,000,001 bytes. Inode/device, size and mtime are rechecked after read; changes fail closed. Arbitrary path traversal, unexpected filenames, Stage ledger under wrong owner, symlinked parent/file, oversized/hardlinked files all fail closed.
- **Only final V2 history file not found** can be `UNOBSERVED`. Missing or untrusted parent, symlink and invalid `latest.json` always cause a blocked outcome. The existing T4 durable consumed-token receipt guard, `UNOBSERVED` exit 3, 55s child timeout, Stage V1/V2 release SHA approval and BS-only isolation remain unchanged.
- Tests on synthesized UID=current fixture state simulate the descriptor-owner contract; **not** a claim that protected production UID979 state has been inspected. Original owner-ledger real seed tests are retained and adapted to pass explicit QA owner UID while **production defaults strictly to 979**.
- No canonical V2 ledger model/schema, market-source retrieval, Binance REST parameters, BE/PAPER/Telegram/LIVE, cron, unit or root approval file changed.

## QA and release boundary

- New `tests/test_spot_v4_stage_v2_t6_fd_guard_20261014.py` verifies real FD read, final-history absence vs absent ancestor, symlinks on file/owner/research, wrong file mode/UID, writable directory, hardlink, oversized file, cross-root path, incorrect owner/filename and forbidden `Path.read_bytes` fallback.
- **43/43** focused T6+T4/one-shot tests PASS. **566/566** selected P1/V2/S8 Stage/Pattern/Lane/UDS/credential/rollback regressions PASS on nonroot isolated source checkout (before documentation-only commit). Full repository suite, actual UDS 55s latency and natural Stage movement NOT claimed.
- **T5 immutable source fingerprint becomes stale as designed.** T5's pin to the T4 version of the one-shot operator must **not** be overwritten in place. Do not create an endless new stager for each fix. Consolidate upstream PR reviews, determine final approved commit, then build one independently reviewed **final** merged-SHA release manifest and run permitted root inert staging. Historical consumed Phase78 and P1 45/57/64-path operators remain immutable.
- VPS protected BS state read returned `PermissionError` to SentinelX: do not claim file absence or valid closed-bar data based on this. A separate least-privileged owner-approved read-only attestation is required at G2, after reviewer authorization.
- Expect base main `aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6` unchanged; source delta after T6 two new doc/test paths plus modifications -> **71 changed paths / 2956 Git regular blobs**, verify committed SHA before reporting. Git docs updated in `CHANGELOG.md`, this runbook and Master Plan.
- Binance Spot market endpoint and developer documentation previously validated for P1/T5; T6 changes no REST endpoint, exchangeInfo, kline contract, external network or credential routing. No production Binance request executed.

**STOP:** `T6_FD_GUARD_SOURCE_QA_PASS / G1_REVIEW_PENDING / G2_FINAL_MANIFEST_REQUIRED / P1_RUNTIME_HOLD / P2-P5_PENDING / NO_CUTOVER`.

## Exact T6 source QA receipt

- **Verified source commit:** `d289703ef479d814a2665fff5319901285e78105` (before docs-only receipt commit).
- **566/566 selected integrated regressions PASS** in 6.02s on the exact source, including protected-owner V2 receipt, Stage/Pattern/Lane and S8 UDS isolated unit tests. **43/43** T6/T4/natural one-shot focused PASS. No root/live service execution.
- Main baseline `aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6`, cumulative **71 changed paths / 2956 Git regular blobs**. `DOCUMENTATION_SYNC=PASS` and `CANONICAL_GOVERNANCE=PASS`.
- Current Binance Spot REST developer [Market reference](https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market) and [General reference](https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/general) were opened for source compatibility verification. T6 changes no Binance REST calls and makes no request to the exchange.
- **Reviewer action rather than stager proliferation:** assess and independently approve PR stack; decide a canonical integration branch and final exact SHA; build a single new merged-main manifest only after consolidation. No root approval or stage has been issued.
