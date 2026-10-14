# P1 G2.7B — Dedicated observation owner source-FD verifier (SOURCE ONLY)

Date: 2026-10-14. Draft PR #1200, unmerged. **NOT deployed, NOT G1 independently approved, NOT root runtime accepted.**

## Rationale: do not overload legacy/PAPER G2.7

Historical G2.7 pins /var/lib/bottrade-spot-s8/bs and UID979 (spotv4bs), which is the **disabled** S8 PAPER candidate source path. The separate proposed BS-only observational service is not allowed to adopt UID979, the PAPER marker or the S8 BS state. Four uid979 original snapshots were ~33.5h stale when operator audited them; Legacy BS independently writes 71 fresh records to a different /home state root. Neither cohort may be copied into the other.

Implement a **new**, versioned, immutable-release candidate reader: scripts/ops/spot_v4_p1_g27b_observation_owner_source_fd_v1_20261014.py. **Do not modify the old G2.7 module.**

## Fixed production contract, no overrides

- Entry: require_root_observer_owner_sources(witness=...) requires effective UID0, looks up exact NSS user/group **spotv4observe**, denies UID0/979 and GID0/973 or invalid/low UID/GID; rejects missing account. No caller-selected state root, owner UID/GID or trust timestamp.
- Fixed source: /var/lib/bottrade-spot-s8/bs-observation-v1/research/{spot_v4_unified_opportunity_v1,spot_v4_unified_market_context_v1,spot_v4_unified_invalidation_research_v1,spot_v4_unified_generation_requalification_v1}/latest.json.
- Opens each production ancestor from root / by directory FD (O_DIRECTORY, O_NOFOLLOW, O_CLOEXEC) and checks ownership/mode; last state and all owner directories require dedicated user/group with **0700**, root-controlled ancestors may not be group/other writable. Checks the state/research/four owner directories are on the same device, each latest.json is a regular one-link **0600** file owned by the new UID/GID, at most 8 MB; reads same FD and checks file metadata after read. Rejects symlink, hardlink, wrong mode/UID/GID, oversized or raced snapshot, duplicate JSON keys and NaN/Infinity.
- Verifies exact four existing canonical models, <=20,000 rows each, top-level timestamp age <=900s, <=180s cross-producer skew, exactly one canonical row per (symbol, opportunity_id), digest match for four rows, consistent explicit market_context_id across all four and market_data_as_of <=900s (never caller-supplied). Requires 6 digest keys (four owners plus native_htf and stage_fact); the last two digests are **NOT** treated as authenticated. If any gate fails, raise/reject; no fallback to old S8/Legacy.
- Returns only FOUR_OBSERVATIONAL_OWNER_CONTENT_MATCH_ONLY, one content fingerprint and canonical owner as-of; root_fd_origin_checked may only become true after actual root path FD reads, but issuer_authenticated/native_htf/stage_fact/prior_ledger/root_receipt/P1 authorization remain **false**. A root reader sees file provenance, not that the originating candle is genuine Binance, nor that a root-native prior Stage has been committed.
- Pure helpers have isolated nonroot tests, not a substitute for the production euid0/actual observer UID boundary. Do not run as root from the mutable research worktree; immutable release + G1 independent review required.

## Explicit blockers before real root preflight or observational cycle

1. Observer NSS account and 0700 owner state are **NOT provisioned** on the VPS as of audit. Do not create them before operator and G1 authorization.
2. No dedicated approved-once observation operator executable/service, market-only issuer UDS or source body-signature path exists. The source-only observation design gate is not an operator.
3. The future root broker must independently bind G2.7B owner packets to real Binance public kline HTTP body/closed-only Native HTF, Stage Fact, held AF_UNIX peer, prior native Stage ledger, consumed-before-append reservation, fsync/commit bytes and root-secret HMAC. This new reader does none of these.
4. S8 PAPER condition marker must stay absent; legacy BS active, old S8 service inactive, no copy/symlink/touch/cutover. Independent G1 reviewer must approve exact SHA and all unresolved trust contracts, then the operator may separately authorize one BS-only WATCH natural acceptance.
5. If future exact producer model changes or omits explicit market_context_id, this reader **must reject**, not silently synthesize a context or weaken the original canonical model; schema change requires reviewer approval and real-case evidence.

## Verification checklist

- Focused nonroot FD/security tests for four models, owner permissions, symlinks, hardlinks, duplicate keys, nonfinite JSON, stale/future timestamps, mismatched context/episode, duplicates, malformed hashes and root-only entrypoint.
- Selected changed-source regression plus documentation sync; counts recorded from actual QA in CHANGELOG.md and PR #1200.
- Real root FD test is blocked because observer user/state not installed; do not claim P1 acceptance based on a fixture.
- References: https://man7.org/linux/man-pages/man2/openat2.2.html (kernel no-symlink semantics and containment), https://developers.binance.com/en/docs/products/spot/rest-api (public market base endpoint). No new trading API calls.

Status: **G27B_SOURCE_ONLY / NEW_OBSERVER_UID_MISSING / G1_REVIEW_PENDING / TRUSTED_ISSUER_MISSING / ROOT_PRIOR_COMMIT_MISSING / P1_RUNTIME_HOLD / NO_CUTOVER.**
