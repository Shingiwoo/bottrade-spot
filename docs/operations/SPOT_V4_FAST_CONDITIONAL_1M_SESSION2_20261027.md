# Sesi 2 — FAST conditional closed-1m micro-trigger (27 October 2026 WIB)

## Status

**PASS_SOURCE_REGRESSION_81 — SOURCE_ONLY / DRAFT / NOT DEPLOYED / SHADOW OFF**.

- Git main at baseline: cf68150209bd5ad13b84b1d4dffde7d8ed79d464.
- Active S8 Unified BS release: 71b1c5f4f5f5d4c35106d616a27a9cec5134c208; active mutable state root: /var/lib/bottrade-spot-s8/bs/research.
- Existing M10 1W PR #1701 is still DRAFT / not deployed; this session uses an independent branch.
- SOP V2.1 is canonical. Addendum V2.2 entry-timing is EXPERIMENTAL / SHADOW / NOT CANONICAL.

## Change contract

1. New screener_v33/spot_v4/fast_conditional_1m_structure_v1.py evaluates **only exact-current near-entry FAST Spot LONG**, after M18/M19, with no new global 1m scanner/timer/service.
2. Match Opportunity, Generation, Market Context, symbol, entry_policy_id and generation_seq exactly, plus M19 authoritative FAST lane. Sonar movement mode and percent return never imply FAST.
3. Only M18 ENTRYABLE with M19 QUALIFIED or WAIT_EXECUTION_READINESS and within 1.25% of frozen entry reference is eligible. The percentage is a **sampling prefilter**, not a BUY gate.
4. Up to 3 unique symbols per run; 80 Binance 1m bars each; minimum 40 closed bars; strict ordered UTC close times; future/open and stale (>120 seconds) candles fail closed.
5. Native alternating confirmed swings / last event and support-resistance are observed; a last closed-bar breakout above previous five 1m highs is observational only, **not READY or entry authorization**.
6. Stable observational event ID includes Opportunity + Generation + Market Context + exact closed-1m cutoff. Do not rebind historic Generation.
7. Existing M19 runner has optional --fast-1m-shadow flag and writes independent research/spot_v4_fast_conditional_1m_v1/latest.json. Default OFF.
8. Unified BS parent forwards the option only when SPOT_V4_FAST_1M_SHADOW_ENABLED=1. Default unset/OFF. There is no change to canonical M19/M21/Primary-4 data or schedule.
9. Exception handling produces WAIT evidence and cannot promote READY/BUY/PAPER/BE/LIVE.

## Verification

SentinelX host vmi3305168, isolated clone of this PR, untouched runtime service and production checkout:
- Targeted pytest: new tests + final qualification + final entry policy + M37 projection = **81 passed, 0 failed** (2.05s).
- Separate direct-function test pass 8/8.
- Negative controls cover wrong lane, mismatched/stale/duplicate identities, stale/unclosed/reversed/short candles, anti-chase, far-entry, 3-symbol cap, no M19/M21 mutation.
- Active production read-only input preflight (no Binance request): M18 evaluated_at 2026-10-27T00:11:50.441969Z; M19 2026-10-27T00:12:55.073948Z; **2 exact-current FAST cases eligible**. This proves selection, not micro-trigger success.
- Unified BS timer active/enabled, active release unchanged.

## Binance docs / request weight

Binance Spot GET /api/v3/klines supports 1m and documents weight **2** per request; max 3 symbol reads imply at most weight 6 per explicit invocation (excluding retries), and use the project's existing governed BinancePublicClient.
Official: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market
Official WebSocket Kline closed flag: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/ws-streams/~

## Pending / blockers for merge and release

1. S8 trusted subprocess admission parity for new optional flags.
2. Broker/public-IP rate budget and copied-state benchmark. Existing M19 subprocess timeout 60 seconds; M36 heavy-cycle strict <300s remains a known residual. Do not enable 1m while this is unproven.
3. Read-only M37 sidecar projection and exact-current fingerprint gating. M37 native 1m remains explicitly unavailable until integrated.
4. Full S1+S2 four-coin TREE/BMT/DODO/ERA and negative-control regression.
5. Exact-SHA deploy/rollback receipt + natural-cycle acceptance + Git runtime documentation after approval.

**Safety invariants:** decision_authority=NONE; execution_effect=NONE; ready_mutation=false; paper_mutation=false; telegram_mutation=false; be_mutation=false; live_order_change=false. No changes to M19/M21/Primary-4 gating; no backdated entries or fabricated outcomes.

## Rollback

Keep SPOT_V4_FAST_1M_SHADOW_ENABLED unset. Revert PR or use the approved prior immutable release SHA if a source-level regression appears. Never edit active immutable release files in place.
