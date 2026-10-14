# P1 G2.11 — Natural Binance HTTP body to native HTF provenance checkpoint

Date: 2026-10-14 (WIB), Draft PR #1200. Exact tested source SHA: 170b46a5fe4f4b726848e153e4b7ec9c473ecac2.

**Status: LIVE PUBLIC MARKET SOURCE OBSERVED, NOT AN AUTHENTICATED ISSUER OR ROOT RECEIPT. P1_RUNTIME_HOLD / NO_CUTOVER.**

## What was actually implemented

- A one-shot NONROOT research observer at scripts/ops/spot_v4_s8_p1_g211_market_http_body_observer_20261014.py. Requires explicit --live-public-research-only, refuses root. Does not install a daemon, socket, root key, signer, schedule, Stage writer, READY, BE or LIVE authority.
- The observer uses the existing credentialless Binance public egress contract with fixed HTTPS origin https://data-api.binance.vision, GET /api/v3/klines, TLS verification, no redirects, no proxy/cookie or account credentials. It requests three UTC timeframes (1H, 4H, 1D), with canonical limit+2 and endTime pinned to the same minute.
- Captures and hashes bytes yielded from Requests.iter_content before JSON parsing completes. This is a hash of the **decoded HTTP response body**, NOT the literal encrypted TLS records or transfer framing. It also records exact GET parameter digest, body byte count, raw JSON page digest, G2.11 validated closed-page digest and the existing canonical Native HTF digest.
- Calls existing select_closed_from_canonical_binance_response, klines_to_frame, build_native_htf_structure and G2.8/G2.10 exact 1ms closed 1H boundary bridge. No new detector, native producer, Stage Fact, normalizer or lane routing logic.
- A single SHA256 commitment binds all displayed research content evidence. It is **UNSIGNED** and grants no provenance or authority until a separately reviewed, kernel-authenticated issuer and UID0 root broker actually sign the fsynced native receipt.
- Added one small safety test module tests/test_spot_v4_stage_v2_g211_market_http_body_observer_20261014.py checking stream body SHA, canonical GET/TLS, commitment, opt-in and UID0 refusal.

## Real nonproduction observation on control-plane

At 2026-10-14T10:34:00Z, UID994 isolated VPS worktree, BTCUSDT public Binance REST:

| Timeframe | Requested | Decoded body bytes | Observed body SHA256 | Selected closed |
|---|---:|---:|---|---:|
| 1H | 162 | 28,870 | 16d5ae499c38512a6d508e959f397c5ac485346e6fec5c3861a213df41cf959a | 160 |
| 4H | 182 | 33,079 | bf4cc6fcf10d234c4c46a1779ffdc19c6fb7439248c191a8739c92e7c0d21fb6 | 180 |
| 1D | 182 | 33,770 | 764477c28d5241720b26a9af7aa02a46a4d4e39f0cf10390a6f24510d102aad3 | 180 |

Actual GET endTime: 1791974040000. All status HTTP 200, JSON. One validated extra old bar and one excluded trailing forming bar per timeframe. The decoded HTTP body hashes EQUAL the parsed raw response JSON hashes in this observed snapshot only; other valid JSON whitespace or transfer-decoding may differ.

G2.11 closed content PASS. Existing Native HTF PASS and complete=true. Inclusive closed cutoffs: 1H 2026-10-14T09:59:59.999Z; 4H 07:59:59.999Z; 1D 2026-10-13T23:59:59.999Z. Stage exclusive 1H boundary: 10:00:00Z (+1ms).

Native SHA256: 0f190efa528c9269efc27ce774b4d5e07378509d3519e264e0825c3d5769a205.

**UNSIGNED research observation commitment:** 9de416b853f1fec47b85d89f14fdd0e109268a32942d09dbf0f0cb1abcd2f4f0.

Explicit flags: MARKET_ISSUER_AUTHENTICATED=FALSE; PROTECTED_OWNER_PROVENANCE_AUTHENTICATED=FALSE; PROTECTED_PRIOR_LEDGER_AUTHENTICATED=FALSE; ROOT_COMMIT_SIGNED=FALSE; RUNTIME_ACCEPTANCE_AUTHORIZED=FALSE.

### Reproducibility

Within an isolated nonproduction Git worktree with project test dependencies, execute a ONE-TIME unprivileged public GET using the module with flags --live-public-research-only --symbol BTCUSDT. Do not enable BS direct network access or any existing S8 market service.

## QA

- Code tested SHA: 170b46a5fe4f4b726848e153e4b7ec9c473ecac2.
- Focused G2.11 observer/raw/+2 tests: **39/39 PASS**.
- Selected changed-file regression: **1,316/1,316 PASS**, 66 changed test files, 11 known NumPy deprecation warnings; four historic exact-SHA immutable manifest suites excluded. Not hosted/full CI.
- Real Binance natural public HTTP-to-native run on the SAME SHA: **PASS**, with output above.
- Binance reference checked: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market .

## Mandatory unresolved release gates

1. Existing spot-s8-public-market-bs.service remains INACTIVE/DISABLED and /run/bottrade-spot-public-market/bs/market.sock absent. Its unit references old immutable release 3b433d6758c152d1a01166e0ae2fd08971e51303, not the reviewed future release. The nonroot SOCK_STREAM relay is not a root-authenticated issuer by itself.
2. Actual G2.7 four UID979 canonical owner snapshots are private under /var/lib/bottrade-spot-s8/bs. An authorized root reader and exact four-owner run source pin are needed. G2.10 required UID0 root Stage V2 store /var/lib/bottrade-spot-s8/stage_v2_root_writer_v1 is ABSENT and /etc/bottrade-spot-s8/APPROVED_STAGE_V2_ROOT_BROKER_V1.json is ABSENT. No protected prior Stage was authenticated and no root receipt exists.
3. Actual root-authenticated market issuer must be a reviewed immutable executable tied to source release, kernel UDS UID/GID/PID/process-generation/cgroup and a verified exact HTTPS request/response, not a caller-provided digest. Its contents must be bound to G2.7-G2.10 canonical owner/Stage/FULL native chain, separately approved one-shot root reservation, actual UID0 exclusive fsynced Stage V2 ledger writer, journal consumption and read-back, and root-private HMAC proof of exact committed bytes/offsets.
4. G1 independent review, exact approved merged immutable source SHA and G3 natural original Stage/Pattern/FAST-MEDIUM-SWING acceptance are STILL MISSING. Neither existing synthetic T15/T16/T21/T22 nor this natural HTTPS observation alone substitutes for production root attestation.

### Optional operator-only root METADATA inspection (read-only)

After separate operator consent, inspect UID/GID/modes without reading sensitive JSON. Do not create or change files:

sudo stat -c '%F owner=%u:%g mode=%a links=%h path=%n' /var/lib/bottrade-spot-s8/bs /var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_opportunity_v1/latest.json /var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_market_context_v1/latest.json /var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_invalidation_research_v1/latest.json /var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_generation_requalification_v1/latest.json

Absent root store and approval marker should remain absent until formal review and approval. This command alone does not authorize issuer or root service.

**FINAL: G211_LIVE_HTTP_TO_NATIVE_CONTENT_PASS / MARKET_ISSUER_UNAUTHENTICATED / ROOT_PRIOR_UNAVAILABLE / ROOT_COMMIT_NOT_DONE / G1_REVIEW_PENDING / P1_RUNTIME_HOLD / NO_CUTOVER.**
