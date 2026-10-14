# BOTTRADE Spot P1.1 G2.5 — atomic AF_UNIX SOCK_SEQPACKET sender framing

Date 2026-10-14 WIB. Parent PR #1200 SHA c80afba70b1269c2fb5146da6409e6051929ed52, baseline main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6.

## Risk and implementation
T17 historically used AF_UNIX SOCK_STREAM and one recvmsg. Unlike SOCK_SEQPACKET, a stream has no application message boundaries, so root provenance must not rely on a newline-delimited JSON frame as proof of a single sender. SO_PEERCRED pins connect-time peer, SO_PASSCRED delivers per-message SCM_CREDENTIALS; using atomic packet boundaries closes an additional message assembly ambiguity.

- Existing G2.1 test-only AF_UNIX listener now binds SOCK_SEQPACKET, not SOCK_STREAM. G2.2 native fsync, G2.3 test HMAC and G2.4 real-process hard-crash flows use exactly that listener, not another independent mock. Each accepted transaction is one bounded atomic packet.
- T17 _read_verified_frame now validates the socket base type with (socket.type & 0xF) rather than the erroneous old bit-test (SOCK_SEQPACKET type 5 shares bit 1 with SOCK_STREAM type 1). Added inspect_trial_seqpacket_frame, and fixed Stage preflight require_stage_wire_sender refuses SOCK_STREAM. Old stream-only unit helpers remain explicitly for historical tests, not for production.
- G2.1–G2.4 real client subprocess test fixtures send SOCK_SEQPACKET. A mismatched UID/GID/cgroup may return ECONNRESET if rejected before payload read; authoritative result is server rejection and no ledger effect.
- Real Linux kernel negative tests: mixed-parent/child FD writes are separate packets and cannot be combined into one valid JSON receipt; SOCK_STREAM is rejected; two packets cannot concatenate into one message. T17 retains per-message creds, pidfd and process generation checks.

## Unresolved protected root gate
The broker remains unprivileged sandbox-only, and no production root-owned ledger, approved signer or single-use root reservation issuer has been installed. UID979/GID973 natural client and authentic independent closed-1H source are not proven. G1 review absent; no merge/cutover, READY/PAPER/BE/LIVE/Telegram/order changes.

Docs checked 2026-10-14: https://man7.org/linux/man-pages/man7/unix.7.html and https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market .

STATUS: G2_5_ATOMIC_SEQPACKET_SANDBOX_QA / G2_ROOT_WRITER_SIGNER_PENDING / G1_REVIEW_PENDING / P1_RUNTIME_HOLD / NO_CUTOVER.
