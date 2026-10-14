# P1 Stage V2 G2.6 — root admission and independent candle witness prerequisites

Date 2026-10-14 WIB. PR #1200 parent HEAD 34fdf3fb5f1878d254b9a41c505c088c0974fb7f, main baseline aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6.

## Trust gap
G2.1–G2.5 proved real Linux AF_UNIX SOCK_SEQPACKET, kernel credentials, durable reservation + native fsync, test HMAC and process-death replay safety. Their test server still injects run, release SHA, reservation and signing key. A client recomputing its receipt digest cannot authenticate candle source.

## Root read-only prerequisite
Added scripts/ops/spot_v4_s8_p1_g26_root_trusted_admission_20261014.py:
- Fixed approval path /etc/bottrade-spot-s8/APPROVED_STAGE_V2_ROOT_BROKER_V1.json and store /var/lib/bottrade-spot-s8/stage_v2_root_writer_v1 with .independent_stage_source_v1.json root-owned witness.
- Pinned directory file descriptors, O_NOFOLLOW, UID0 and modes, bounded strict JSON duplicate/nonfinite rejection, exact run/source SHA/reservation/native transaction ID/prior count/tail/UID979/GID973/transient unit/1H symbol/close time and witness hash matching.
- Root preflight refuses nonroot and does not accept caller-selected paths, UID, source or key. Even a consistent fixture retains trusted_source_authenticated=false, root_signature_issued=false and runtime_acceptance_authorized=false.
- Independent upstream source verifier is not implemented. INDEPENDENT_SOURCE_GATE_REQUIRED is a literal missing requirement, not successful provenance. No private root store, approval marker, key, service or signer is created.

## Gates still required
Real root-only sole native writer, root-issued expiring single-use approval, independently verified canonical existing BS/candle source (not asserted by BS JSON), protected root key signature of fsynced receipt, independent G1 review, immutable merged source SHA, protected natural Stage/Pattern/Lane tests. User-reported G25 ephemeral root vs UID979 socket PASS is a separate disposable test, not production evidence.

Docs checked: Linux https://man7.org/linux/man-pages/man7/unix.7.html ; Binance https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market . No Binance endpoint, BE, READY/PAPER/LIVE/Telegram or order change.

STATUS: G26_SOURCE_ONLY_FAIL_CLOSED / INDEPENDENT_SOURCE_PENDING / G2_ROOT_WRITER_PENDING / G1_REVIEW_PENDING / P1_RUNTIME_HOLD / NO_CUTOVER.

## Compatibility safeguard

Existing Stage owner T1/T2 approval APPPROVED_STAGE_V2_WRITER.json (actual spelling APPROVED_STAGE_V2_WRITER.json) has model SPOT_V4_STAGE_V2_OPERATOR_APPROVAL_V1. G26 requires a DIFFERENT strict root broker admission schema. Both must not use the same file: the new root broker approval name is APPROVED_STAGE_V2_ROOT_BROKER_V1.json. Neither is present/created by this change. Do not overwrite the existing Stage owner approval schema.


## G2.6 → G2.7 actual protected owner linkage — 2026-10-14

- Root broker admission marker is DISTINCT from legacy Stage owner approval: APPROVED_STAGE_V2_ROOT_BROKER_V1.json instead of APPROVED_STAGE_V2_WRITER.json. Existing protected Stage V2 operator marker is unchanged. Root gate additionally requires UTC now<=expires_at, UTC checked_at within 300s and a descriptor-verified read of four UID979 canonical owner latest.json files. Does not attest native HTF 1H candle or Stage Fact, and cannot authorize append/sign/cutover.
