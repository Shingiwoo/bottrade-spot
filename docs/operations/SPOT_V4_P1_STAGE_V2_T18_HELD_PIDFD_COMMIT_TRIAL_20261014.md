# Spot V4 Stage V2 P1.1 T18 — kernel sender PIDFD held through trial fsync callback

Date: 2026-10-14 WIB. Source parent consolidated PR #1200, T17 SHA 31abeb2cf0ae938d8f541230aa4451c9200dd9bf. Canonical main baseline aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6.

## T17 remaining gap
T17 validates connect-time SO_PEERCRED/SO_PEERPIDFD, per-message SCM_CREDENTIALS and exact kernel process start ticks/cgroup, but closed the pinning pidfd before any append. A later fsync receipt transaction cannot use that lifecycle observation to prove continuous producer identity.

## T18 source-only change
- The internal actual Linux receiver now provides a strictly test-only callback invoked before closing the ORIGINAL socket-bound pidfd and procfd.
- It checks the pidfd is alive before callback, then rechecks pidfd, stat start ticks, four UID fields and cgroup after callback; exit during callback returns PEER_EXITED_DURING_TRIAL_COMMIT, not success.
- The production-oriented require_stage_wire_sender(socket,run_id) still has no callback parameter and cannot authorize a root write. Test API inspect_trial_sender_with_held_commit requires test_expected_uid, test_expected_cgroup, test_expected_unit and test_commit_callback; its output still returns root_commit_authorized=false, root_signature=None, execution_effect=NONE.
- Real tests include 0600 temporary file opened with O_NOFOLLOW, os.write and os.fsync, independently verified bytes+sha256, and a separately connected AF_UNIX client subprocess exiting during callback. Failed callbacks close pinned descriptors.
- A file can already have been fsynced when the peer exits; this is an ambiguous HOLD requiring reconciliation, NOT permission for automatic retry.
- No root-only writer, root proof/key/signer, root-issued reservation, UID979 actual transient, Stage source-packet independence or deployment exists. A test callback can never be cited as successful native Stage V2 process-to-fsynced-receipt provenance.

## Required for P1 completion
An independently reviewed root-only sole append service must obtain trusted run/executable/release context and independently authorized reservation; inspect actual peer kernel credentials and keep a pinned peer process generation through native source validation, durable consumption, actual fsync append and root-held signature. Then independent review, merged main SHA immutable release and natural Stage/Pattern/FAST-MEDIUM-SWING + UDS validations. T9 exit remains 3, no READY/PAPER/BE/LIVE/Telegram changes.

Source references verified 2026-10-14: Linux unix(7) https://man7.org/linux/man-pages/man7/unix.7.html ; SO_PEERPIDFD selftest https://lists.openwall.net/linux-kernel/2023/03/16/871 ; Binance Spot REST https://developers.binance.com/en/docs/products/spot/rest-api and Market https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market . No Binance market or order endpoint modified.

STATUS: T18_HELD_PIDFD_SOURCE_QA / G1_REVIEW_PENDING / G2_ROOT_ONLY_NATIVE_RECEIPT_ATTESTOR_MISSING / P1_RUNTIME_HOLD / NO_CUTOVER.

## T18 committed source QA receipt — 2026-10-14 WIB

- Exact tested source SHA 5b83f3553b4225b1ab2a8ffbb2af6462604771d0; original main still aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6; cumulative main change: 102 paths. No root staging or exchange changes.
- T17+T18 real Linux kernel/AF_UNIX focused 22/22 PASS; T18 test-only callback held the socket-origin pidfd across fsynced temporary-file write. A client subprocess exiting during callback was rejected and arbitrary callback errors cleaned descriptors.
- Selected 74-file Stage/P1, S8 UDS, SMC/native Stage Pattern/Lane source-behavior regression: 1465/1465 PASS in 22.06 sec, 11 warnings, 6 subtests. Four historic fixed exact-SHA immutable manifest suites deliberately excluded unchanged; full repository CI and final release manifest not claimed.
- DOCUMENTATION_SYNC=PASS, CANONICAL_GOVERNANCE=PASS against main (LIVE hard block and BS/BE ownership). Root store, root-issued token, signer, privileged native event/approved closed 1H Stage remain unavailable; no production acceptance.
