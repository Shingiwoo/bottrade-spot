# Spot V4 P1 G2.11 — root broker durable journal safety checkpoint

**Date:** 2026-10-14 WIB. **Branch:** Draft PR #1200. **Scope:** source-only hardening of the existing T16 broker reservation journal; **not** a privileged root broker implementation.

## Evidence (actual checked source and VPS)

- Existing production socket path `/run/bottrade-spot-public-market/bs/market.sock` was **absent** at the VPS read-only `stat` check; unit file `/etc/systemd/system/spot-s8-public-market-bs.service` exists as UID0 mode 0644. No conclusion that this socket has ever carried independently authenticated original candle evidence is warranted.
- The existing `spot_v4_s8_public_market_unix_broker_v1.py` is a **nonroot SOCK_STREAM** market-only HTTP relay and `s8_public_market_uds_client_v1.py` authenticates peer UID against an environment setting. **Neither implementation provides root-issued single-use reservation, root-only Stage journal/signature or process-to-fsynced-receipt provenance.**
- UID979 BS state remains mode 0700; `/var/lib/bottrade-spot-s8/stage_v2_root_writer_v1` and `/etc/bottrade-spot-s8/APPROVED_STAGE_V2_ROOT_BROKER_V1.json` absent on this VPS.
- Root approval is **not** equivalent to market issuer trust. A seller-provided `source_packet_sha256` or root-owned file whose contents originate from a caller cannot authenticate Binance candle origin.

## Source change actually implemented

Files:
- `scripts/ops/spot_v4_s8_p1_v2_t16_durable_reservation_trial_20261014.py` — T16 journal read now uses `O_NONBLOCK | O_NOFOLLOW`, ensuring FIFOs never block a privileged preflight before `fstat` regular-file verification; reads exactly the bounded `st_size` from the same opened file descriptor; compares size, inode, device, mtime and ctime after reading to reject a concurrent rogue write/truncation.
- `tests/test_spot_v4_stage_v2_t16_durable_reservation_trial_20261014.py` — three negative fixtures: FIFO journal rejects before native append, concurrent append during file read fails closed, and T20 reconciliation refuses FIFO journal.

The existing T16 transaction entrypoint remains named `_simulate_consume_before_append` and remains **synthetic, unprivileged and non-production**. It neither signs nor listens nor activates any root authority. Existing T20 reconciliation remains read-only and HOLD.

## Exact-SHA QA evidence

- Tested source SHA: **`e86650658bb8359ab052b3c936186fa927a2a95c`** in an isolated read-only-source VPS research worktree.
- Focused T16 + T20 + G2.10: **51/51 PASS**.
- 63 changed test files (excluding four intentionally frozen exact-SHA immutable manifest suites): **1,275/1,275 PASS**; 11 pre-existing NumPy deprecation warnings; mixed installed test/Spot dependency venvs; not the production release environment.
- GitHub-hosted CI not run, G1 independent review not obtained, original 1H closed Binance UDS candle not independently authenticated.
- Official references checked 2026-10-14: [Binance Spot market /api/v3/klines](https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market) and [Linux unix(7)](https://man7.org/linux/man-pages/man7/unix.7.html).

## Remaining G2.11 STOP gates (do not improvise)

1. G1 independent review for complete PR and source provenance. Actual reviewed merged-main immutable exact SHA; never import privileged modules from the UID994 writable research checkout.
2. Separate verified market issuer reading original **closed** 1H/4H/1D with the protected source timestamp and exact existing HTF/Stage recomputation; independently authenticate service/executable/peer, response transport and candle close parity. Current nonroot market-only SOCK_STREAM transport does not itself prove issuer authority.
3. Distinct root-issued approval (not the historic Stage-owner marker) for exact release SHA, run, UID979/GID973, nonce and transaction, with bounded wall-clock TTL.
4. UID0-owned **sole writer** private durable journal and Stage V2 ledger under pinned O_NOFOLLOW directory FDs; AF_UNIX **SOCK_SEQPACKET** verified SO_PEERCRED + SCM_CREDENTIALS + held peer PIDFD and trusted systemd process-generation/cgroup.
5. **Consume-before-append** fsync/fstat/readback and exact HMAC with private root key bound to actual consumed journal digest, original authenticated candle, ledger bytes/inode/offsets, peer and executable. Crash, replay, stale/future candles, symlink/FIFO/ACL, lock/mount swaps, torn journal and malicious peer must all HOLD.
6. Natural run across protected original 1H Stage transition, Pattern and FAST/MEDIUM/SWING read-only observations only after the above, with approved marker and G3 release/rollback receipts. No READY, PAPER, BE, LIVE or Telegram mutation.

**Current status:** `G211_RESERVATION_JOURNAL_SOURCE_HARDENED_PASS / TRUSTED_MARKET_ISSUER_MISSING / ROOT_BROKER_NOT_BUILT / G1_REVIEW_PENDING / P1_RUNTIME_HOLD / NO_CUTOVER`.

This is explicitly **partial G2.11 foundational progress**, NOT completion, root authorization or positive native receipt attestation.


## Addendum — G2.11 pre-append journal CAS (2026-10-14, source-only)

- Subsequent source-only commit extends T16 `_append_consumed`: under the existing exclusive trial broker flock, reopen and validate the **current** durable consumption journal, match `prev_journal_digest` to the latest tail, deny a reused reservation SHA, validate the proposed row model/status/hash and verify the original append FD still matches a separately reopened journal device/inode/size/mtime/ctime. Deny with `RESERVATION_JOURNAL_STALE_CAS`, `RESERVATION_JOURNAL_NEW_ROW_INVALID` or `RESERVATION_JOURNAL_INODE_OR_SIZE_CAS`; never auto-repair or retry consumed tokens.
- Two added negative tests reproduce a stale previous digest and a same-UID replacement of journal inode between pre-read and append. The tests use private temporary files and intentionally injected racing fixture only. No production root broker was invoked.
- **New exact tested code SHA: `84cfa19837c524e2e2e70bfe9f2d9a152f468e1f`. Focused T16+T20+G2.10: 53/53 PASS. Selected cumulative regression: 1,277/1,277 PASS across the same 63 changed test files, 11 unchanged NumPy deprecation warnings.** Earlier `e8665065...` / 51 and 1,275 PASS remain preserved as the pre-CAS checkpoint, not the latest code.
- VPS systemd unit for the absent `market.sock` is a *candidate* market-only service `spot-s8-public-market-bs.service`, User `spotv4market` (local UID977), Group `spotv4bs`; it references the older immutable release `3b433d6758c152d1a01166e0ae2fd08971e51303`, not current Draft PR source. It was inspected read-only and never started.
- One cooperative `flock` + inode CAS is a defense-in-depth prerequisite, not a proof that hostile root, bind-mount replacement or pre-open FD writes are excluded. Such threat models must remain in G1 independent security review and G2.11 root-only real process tests.
- **Still pending:** authenticated production market issuer, actual UID0 locked service, actual kernel peer cgroup/PIDFD to fsynced receipt, root-owned single-use approval/secret, end-to-end natural acceptance, G1 independent review; **P1_RUNTIME_HOLD / NO_CUTOVER**.
