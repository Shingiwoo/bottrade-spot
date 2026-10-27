# Sesi 4 — final acceptance gate M37 1W/1m, 27 October 2026 (WIB)

Status: **SOURCE_ACCEPTED_TARGETED / RELEASE_GATE_BLOCKED / NOT MERGED / NOT DEPLOYED / BOTH FLAGS OFF**.
Scope: final verification for integration PR #1703 incorporating draft PR #1701 (S1) and #1702 (S2).
Do not claim business acceptance, 1W SWING production coverage, live signal readiness or profitability.

## Git baseline and isolation

- GitHub main before/after QA: `cf68150209bd5ad13b84b1d4dffde7d8ed79d464`; VPS Git checkout is detached and clean on the same SHA.
- Active S8 Unified BS systemd ExecStart: exact immutable release `71b1c5f4f5f5d4c35106d616a27a9cec5134c208`, mutable state `/var/lib/bottrade-spot-s8/bs/research`.
- `spot-v4-unified-bs-v1.timer` active/enabled.
- The new flags `SPOT_V4_FAST_1M_SHADOW_ENABLED` and `SPOT_V4_SWING_1W_SHADOW_ENABLED` are **absent** from the service environment, hence OFF.
- No changes to current release files, systemd, scheduler, market broker, READY, M19/M21, Primary-4, Telegram, PAPER, BE, or LIVE.
- All tests ran in disposable clones and used an existing release Python; optional Web test dependencies were installed **in a disposable test-only directory**, not into the live environment.

## Changes finished in S4

1. Corrected Web presentation contract: new exact-causal read-only weekly and minute rows arrive with `status=EXACT_CURRENT_OBSERVATIONAL` and `observation_only=true`. `spot_v4_web/static/app.js` and `candidate-workspace.js` now render these rows explicitly as **OBS ONLY** when `decision_authority=NONE`; do not confuse with the canonical `EXACT_CURRENT` display status.
2. The old M37 label `LANE GAP · 1W / 1M` remains when neither observational source exists; when verified sidecars are present it changes to `LANE OBS · 1W / 1M`.
3. Updated `index.html` and `candidate.html` cache-busting query strings for both changed JavaScript assets. Without this fix, cached browsers could still show UNAVAILABLE after rollout.
4. The post-M19 SWING weekly observer now contains per-candidate fail-closed exception handling: a governed broker 429, timeout or RuntimeError yields `WAIT_WEEKLY_BROKER_FAILURE`; it never aborts remaining observations or upgrades READY.
5. Added tests for UI observational markings, disabled-default flags, cache-busting and broker failure, plus Node positive/negative renderer smoke.

## Verification evidence

- Final targeted suite on integration commit `a22df41f3db490c58823a65074b66df59a130d0c`: **114 passed, 0 failed**, includes S1 native 1W, S2 FAST 1m, S3 M37 integration, S11 four-coin TREE/BMT/DODO/ERA negative controls, native HTF, M18/M19, and M37 K2. Node v22.22.1 `--check` passed on both changed JS assets.
- Actual Node renderer smoke: correctly prints `OBS ONLY` when row is exact observational with `decision_authority=NONE`; does not print it for changed authority.
- Wider test investigation using separate test-only `httpx` and `fastapi` dependencies:
  - Full suite first failed at 1 old synthetic P6-P7-P8 test after 30 passes; **same test reproduced failing on unchanged main**.
  - With that exclusion: 327 pass, five unrelated systemd/UID/pinned-hash test failures; **all five reproduced failing on unchanged main**.
  - Functional suite excluding `tests/ops`: 925 passed before 5 frozen documentation/target/UI test failures; **all five reproduced failing on unchanged main**.
  - Functional suite excluding those five: **1,708 passed, 3 skipped, 5 deselected** before a further 10 pre-existing-looking static-asset/host-trust tests stopped collection; those ten were NOT individually baseline-compared, so do **not** claim full suite PASS or definitive provenance for the ten.
- No GitHub Actions/check statuses existed for source head during this session; repository has zero-paid-CI local governance.
- No real Binance kline fetch was issued by new sidecars in production. No 1W SWING natural production observation was obtained.

## Official Binance source and rate budget

Spot REST `GET /api/v3/klines` supports interval `1m` and `1w` with IP request weight **2** per call, limit up to 1000 candles, UTC timeZone default. Spot WebSocket kline event `k.x` distinguishes closed vs running candle.
- https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market
- https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/ws-streams/~

Additional nominal REST weight only if separately enabled: FAST up to 3 requests (weight <=6), SWING up to 2 requests (weight <=4), max combined 5 calls / weight <=10 per Unified BS cycle before retries. Weight is a *documented bound*, NOT measured public broker impact. The active S8 client must use the governed Unix-domain market broker.

## Release acceptance — pending / blockers

**DO NOT MERGE/DEPLOY/ENABLE WITHOUT SEPARATE ACCEPTANCE:**
1. M36 strict heavy-cycle target remains unfulfilled: prior natural service cycle took **302.679 seconds** (>300s); subsequent observed cycles were shorter but do not clear the worst-case target.
2. Post-M19 optional 1m+1w calls currently execute inside the existing M19 child process with **60-second parent timeout**. Governed public-IP broker pressure, 429/418 retry behavior, worst-case wait, fail-close and full Unified BS wall-clock require rate-limited copy-state end-to-end benchmark before either opt-in flag is enabled.
3. Full repository regression is **not green**; baseline-pinned historical tests have documented failures, and remaining ten wider failures require baseline classification, not arbitrary code changes or skipped acceptance.
4. Web/M37 HTTP+render acceptance on exact immutable candidate release and a natural current-cycle sample were not performed (no deploy). Browser freshness, exact M19 packet coherence and S1 1W SWING sampling need natural evidence; never fabricate it.
5. Rollback and approved exact-SHA release/merge path remain pending. Keep draft PR #1703 and the S1/S2 PRs unmerged. The next bounded engineering change should prioritize a non-blocking sidecar budget/admission design or signed operational exclusion, not enable a 5-request critical-path observation blindly.

## Safety and rollback

The two shadow opt-ins remain absent/OFF. M10 native owner continues to mark 1W unavailable unless an independent exact SWING source is proven; 1m FAST remains only near-entry observational. M19/M21/Primary-4/Telegram/PAPER/BE/LIVE contracts are unchanged. Rollback is retaining the deployed release and never setting either new flag; no runtime switch was made during S4.

**Git docs updated in this integration branch. This session is stopped here; unresolved release acceptance must be tracked as pending.**
