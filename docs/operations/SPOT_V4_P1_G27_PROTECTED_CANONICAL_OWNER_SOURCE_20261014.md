# P1 Stage V2 G2.7 — real protected existing BS owner snapshot cross-check

Date 2026-10-14 WIB. Source-only PR #1200, baseline main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6. NO_CUTOVER.

## What G2.7 actually reads
New scripts/ops/spot_v4_s8_p1_g27_canonical_owner_source_read_20261014.py independently opens existing canonical UID979 BS state (fixed default /var/lib/bottrade-spot-s8/bs) via file descriptors and O_NOFOLLOW, not the sender's socket JSON. Protected directories research/ and four original owners are checked for exact UID979 and lack of group/other write. latest.json is regular, single link, UID979, modes 0600 or 0644, <=8 MB; same descriptor re-stat after bounded read ensures size/inode/device/mtime stable. Root-owned ancestor components through /var/lib are followed ONLY via separately opened O_NOFOLLOW dirfd.

Four existing source owners are verified by their actual canonical models, freshness relative to approved checked_at (within 900s), exactly one matching SHA256 row from latest.json and matching opportunity symbol:
- Opportunity latest.json: opportunities[] and evaluated_at
- Market Context latest.json: contexts[] and observed_at
- Phase3 Invalidation latest.json: contexts[] and evaluated_at
- Generation Requalification latest.json: contexts[] and evaluated_at

The G2.6 fixed-path root gate now calls this protected source verifier AFTER a separate root-owned approval and root-owned witness file pass strict ownership checks; it first requires UTC now to be within the approved reservation expiry and checked_at within 300 seconds. It NEVER accepts UID/path override on the root production method. Nonroot synthetic fixture tests use separately labeled test_state_root/test_owner_uid.

## Exact limitation
There is NO independently authenticated native HTF 1H candle source or recomputed Stage Fact in this verifier. That specific native_htf/stage_fact digest pair can still originate with the BS client, and matching the four existing snapshots DOES NOT establish its correctness. Therefore, every return sets actual_1h_native_htf_authenticated=false, stage_fact_independently_recomputed=false, root_issuer_authorized=false, native_append_authorized=false, root_signature_authorized=false, runtime_acceptance_authorized=false. G2.6 root wrapper returns HOLD_INDEPENDENT_HTF_AND_STAGE_FACT_ORIGIN_MISSING, not root signed success.

## Independent root release gate still pending
An approved exact merged Git SHA root-owned immutable code install, reviewed privileged AF_UNIX SOCK_SEQPACKET sole writer and 0600 root ledger + HMAC key, root-issued durable admission, independent market-broker/candle HTF source proof, native Stage Fact recomputation or independent signature, crash/rollback tests and G1 independent security reviewer. Existing Stage-owner approval APPROVED_STAGE_V2_WRITER.json MUST NOT be overwritten with root-broker schema: the G2.6 broker approval has a distinct fixed filename APPROVED_STAGE_V2_ROOT_BROKER_V1.json. No new root marker or service was installed here.

References checked 2026-10-14: Linux unix(7) https://man7.org/linux/man-pages/man7/unix.7.html and Binance Spot market https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market . No Binance calls, READY/PAPER/BE/LIVE/Telegram change.

STATUS: G27_FOUR_CANONICAL_SOURCE_SNAPSHOTS_SOURCE_QA / HTF_PROVENANCE_PENDING / ROOT_PRIVILEGED_WRITER_PENDING / G1_REVIEW_PENDING / NO_CUTOVER.
