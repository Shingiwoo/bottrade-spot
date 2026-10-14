# BOTTRADE Spot P1 G2.10 — protected prior/market trust chain audit (2026-10-14 WIB)

**Scope:** evidence audit + source design checkpoint; **NO CUTOVER**. Draft PR #1200; source owner remains BS; BE execution unmodified.

## Confirmed through connected VPS SentinelX read-only

- Host control-plane `vmi3305168`, SentinelX 0.11.18, caller UID994/GID982; dedicated BS state `/var/lib/bottrade-spot-s8/bs` UID979/GID973 mode 0700.
- Root Stage V2 private store `/var/lib/bottrade-spot-s8/stage_v2_root_writer_v1`: **ABSENT**.
- Root broker marker `/etc/bottrade-spot-s8/APPROVED_STAGE_V2_ROOT_BROKER_V1.json`: **ABSENT**.
- Existing `/home/bottrade-spot-sync` is an old clean research checkout (SHA `19428752c9bc`, Sept 2026), **NOT** the active source/release and must not be treated as a staging authority.
- No service restart, root provisioning, Git release, READY, PAPER, Telegram, BE or LIVE mutation performed by this audit.

## Exact documented gap in current PR #1200

- G2.7 verifies four UID979 canonical source snapshots, hashes, symbol and matching `opportunity_id`. It does not independently authenticate the candle issuer or native HTF.
- G2.8 rebuilds the existing 1H/4H/1D native HTF using a separate synthetic market client. That client is NOT an authenticated active Binance market UDS producer.
- G2.9 recomputes the existing Stage Fact with a *supplied fixture* `verified_prior_stage`; it rejects missing prior, but has NOT read that prior from a root-only protected native V2 chain.
- Positive G2.8 and G2.9 test fixtures are different, so their separate PASS counts do not prove one end-to-end original-candle→prior→Stage→fsynced receipt chain.
- G2.10 source design must use an independently verified, root-owned native prior ledger under a trusted root lock and fixed O_NOFOLLOW dirfd path, exact opportunity/episode/tail receipt and causal closed 1H; no sender-provided previous Stage is authority. A synthetic nonroot file fixture is useful for negative QA **only**, not root acceptance.
- G2.11 must still implement reviewed UID0 sole writer, actual UID979 kernel-authenticated AF_UNIX peer, durable root-issued single-use reservation, fsync native bytes/readback and root-private HMAC binding to the real commit. Neither G2.10 design nor earlier synthetic G2.1–G2.9 proofs authorizes append or signer.

## Gate ordering — mandatory

1. Finish G2.10 source integration and focused + selected regression with actual tested SHA; remain `SOURCE_ONLY`.
2. Complete root-controlled market UDS/closed-1H issuer, prior ledger, and privileged broker as one explicit reviewed trust boundary; perform real cross-UID, crash, mount, ACL, FD, replay and no-double-commit negatives. Do not create root marker merely to clear preflight.
3. Secure **independent G1 security review** of consolidated PR #1200; reconcile stacked PRs, exact reviewed merged-main immutable release/manifest, explicit operator root approval.
4. Only then issue one natural Stage/Pattern/FAST-MEDIUM-SWING BS-only UDS ≤55 s acceptance receipt with protected run provenance. No source-only PASS can be promoted to runtime PASS.

## QA/evidence separation

- Historic `1646 PASS` belongs to prior source-only SHA, not a rerun in this audit.
- This audit **did not rerun pytest or root-only natural acceptance**.
- Draft G2.10 read-only prior inspection/test sources may be prepared off-repository for further review; they are **NOT merged, tested against this PR or deployed** in this checkpoint.
- GitHub #1200 remains Draft, unmerged, and has no independent APPROVED review or workflow run recorded on the examined HEAD.

Official references: Binance Spot Market GET `/api/v3/klines` https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market ; Linux AF_UNIX credentials https://man7.org/linux/man-pages/man7/unix.7.html .

**STATUS: G210_DESIGN_AND_RUNTIME_GAP_VERIFIED / PRIOR_ROOT_LEDGER_ABSENT / INDEPENDENT_MARKET_ISSUER_MISSING / G1_REVIEW_PENDING / P1_RUNTIME_HOLD / NO_CUTOVER**
