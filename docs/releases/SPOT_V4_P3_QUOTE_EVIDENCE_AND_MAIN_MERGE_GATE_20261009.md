# Spot V4 P3 — Quote Evidence Gate & Stacked Main Merge Preview (2026-10-09)

**Status:** SOURCE-ONLY RESEARCH / NO QUOTE PRODUCER / NO ORDER / NO DEPLOY.
**Repository:** `Shingiwoo/bottrade-spot`. BS authorizes full immutable plan; BE alone owns quantity, routing, order lifecycle and exchange execution. The Live UI must never manufacture READY or an executable buy decision.
**Scope:** Existing Web presentation/read model; no new logical components, new markets, browser-originated Binance requests, cron, or restart.

## 1. Actual source and authoritative Binance semantics

- Current `spot_v4_web/market_stream.py`: one existing WebSocket combined stream `!ticker_1h@arr/!ticker_4h@arr/!ticker_1d@arr`. These rolling-window statistics provide last trade price `c`, NOT an independent top-of-book ask with available buy quantity. Market Movers are OBSERVATIONAL.
- Official Binance **Spot REST Market** docs: `GET /api/v3/ticker/bookTicker` returns `symbol,bidPrice,bidQty,askPrice,askQty`. Single-symbol `symbol` IP weight **2**; `symbols` batch weight **4**. No per-quote exchange event timestamp is included in its documented REST response.
- `GET /api/v3/depth`: asks/bids by price level, `lastUpdateId`, IP weight **5** for limits 1–100 (higher at deeper limits). This is a point-in-time view, not a guarantee that a live order will fill.
- Official Binance Spot **WebSocket** `<symbol>@bookTicker` provides update ID `u`, symbol `s`, bid `b/B`, ask `a/A`, and can multiplex symbols on one connection. The documented bookTicker payload does NOT contain an `E` event timestamp. A local `received_at_utc` is therefore needed to assess receipt age, but is not exchange event time. Changing subscriptions still increases upstream events/resource use.
- Binance 429/418 and `X-MBX-USED-WEIGHT-*` requirements apply to future REST acquisition. **No Binance market-data calls or subscriptions were added in this session.**

Official documentation (checked 2026-10-09):
- https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market
- https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/ws-streams/~

## 2. Proposed contract, NOT yet authorized or implemented

Future **read-only backend-captured evidence**, originating from a tightly bounded acquisition inside an existing Web service (not the browser):

```json
{
  "model": "SPOT_V4_SPOT_TOP_OF_BOOK_EVIDENCE_V1",
  "source": "BINANCE_SPOT_BOOK_TICKER",
  "symbol": "EXAMPLEUSDT",
  "bid_price": "1.0000",
  "bid_qty_base": "20.0",
  "ask_price": "1.0002",
  "ask_qty_base": "18.0",
  "exchange_update_id": null,
  "received_at_utc": "2026-10-09T00:00:00Z",
  "source_status": "OBSERVATIONAL_ONLY",
  "execution_effect": "NONE"
}
```

This is a **schema illustration with fictional numbers**, not a captured quotation. A REST source must not invent an exchange update ID; if a WebSocket source supplies `u`, preserve it only from that source. Never use a market stream's rolling-window `closeTime` as the quote's exchange event time. Preserve decimal values precisely until consumer-side validation.

**Minimum proposed fail-closed assessment**, with numerical tolerances and request budget **pending explicit approval**:
1. Spot-USDT symbol exact and supported/trading; authoritative plan identity and exact generation/immutable signal+hash have independent active BS and PAPER provenance; no opposing/OPEN duplicate.
2. Source is explicitly trusted Binance Spot **top-of-book** with declared transport; valid capture receipt timestamp; age positive and below an approved TTL; reject unknown, missing, future, stale or out-of-order evidence.
3. Bid and ask finite, strictly positive; ask >= bid; both quantities finite and positive. Record spread and compare to an approved symbol/liquidity policy. Invalid values never become actionable.
4. Buy-side execution needs **ASK**, not last price/mid/bid; quote ask must be inside the immutable BS entry zone and before invalidation/TP1 consumption. An exact `entry_reference` is not an executable zone.
5. Top-of-book `ask_qty_base` alone is **not sufficient proof** of full-size fill. The requested trade size must come from BE-approved capital/quantity data, not be guessed by BS or Web; assess desired base quantity, depth, impact, fees and slip against approved risk limits. If size or depth is missing, state `LIQUIDITY_NOT_VERIFIED`.
6. If any input is absent, mismatched or stale: **WAIT / NOT VERIFIED**. Never synthesize `ENTRY NOW`, place orders, or change BE behavior. Client-side cached last prices are not a substitute.

## 3. Change-control checklist before building a producer

- [ ] Approve producer ownership within **existing Web** service; no extra logical component.
- [ ] Approve transport (bounded READY-only REST batch vs limited managed WS subscriptions), maximum tracked symbols, worst-case IP weights/updates, TTL, retry/backoff/429/418 handling and resource budget. **Default new request budget is ZERO until approved.**
- [ ] Define required quantity/size evidence from BE, depth/fee/slippage/lot size checks and documented buy-zone tolerance. BS planning must not be modified to satisfy UI.
- [ ] Add fixture tests for timestamp skew/stale, missing/untrusted source, mismatched generation, no depth, low ask quantity, wide spread, duplicate owner, and no natural READY. Fixtures cannot count as forward evidence.
- [ ] Add read-only shadow receipt and forward natural READY before any `ENTRY NOW` UI promotion; use Git exact SHA and rollback evidence. No LIVE orders.

## 4. P3 stricter READY provenance: completed this session

Existing `spot_v4_web/static/app.js` now fails closed if `open_positions` or `ready_pending_positions` is malformed/missing, if more than one READY owner exists for the symbol, or if its immutable identity differs from the selected plan. A qualifying reconciliation owner must explicitly have `plan_status=CANONICAL_READY`, `current_ready_identity_source=EXACT_ACTIVE_BS_AND_PAPER_READY`, `canonical_lane_source=CURRENT_BS_EXACT_GENERATION`, one FAST/MEDIUM/SWING Lane, `identity_quality=EXACT_OPPORTUNITY`, and `CURRENT_CANONICAL_PLAN` membership. **Even with every check satisfied it returns WAIT** until genuine executable evidence exists.

Source tested SHA: `14733e1dc25bfb66c527e343ab1298b5e7d622cd`; **111/111 focused tests PASS**, Node syntax, Python compile and Git diff check PASS on isolated VPS worktree. Additional regression cases cover malformed OPEN, missing READY, duplicate READY and false provenance.

## 5. Exact `main` reconciliation — tested dry run, no merge committed

- Main: `1b589bf4b06f613958e9875bc47627138b9cc4e6` (merged Custom Plan Alert V2).
- P3 branch tested SHA: `14733e1dc25bfb66c527e343ab1298b5e7d622cd`, stacked on unmerged P2/P1; common ancestor `89c1f33ddfb54557c859159d33e94d76ef935e85`; main has 17 commits not in P3.
- `git merge-tree --write-tree --messages P3 main` identified **exactly 2 content conflicts**:
  1. `spot_v4_web/static/candidate.html`
  2. `tests/test_spot_v4_candidate_workspace_alert2_custom_plan_v1.py`
- In an **isolated detached QA worktree only**, `git merge --no-commit --no-ff origin/main` produced those same 2 conflicts. Resolving both with P3's already-V2-compatible version (`git checkout --ours -- <path>` in this direction), staging and checking whitespace/JS/Python led to **111/111 focused tests PASS** and merged tree SHA `4a9c700d65a3fcfd205650c72745f93f723d131d`.
- Current `main` vs **simulated merged tree** across 102 legacy FUI/UI tests: both **78 PASS / 24 FAIL**, identical failing test names and **0 new failures**. Broad legacy suite is NOT green; these 24 need separate triage/re-baselining rather than masking.
- **No merge commit or push occurred**. Git worktrees, browser packages, Python QA dependencies removed. Candidate resolution must be re-reviewed at actual PR integration, especially if `main` advances again. No force-push, no Web deploy, no restart.

## 6. Status and next actions

**P3 = SOURCE_ONLY / PARTIAL_PASS / DRAFT**. Main and production deployment are separate. Proceed with explicit quote-source budget/size/depth policy, real READY evidence and legacy test triage; then reviewed P1→P2→P3 integration, exact SHA cutover and reversible receipt. Until then, `ENTRY NOW` remains unavailable for safety.

**Operational isolation:** BS canonical decisions, PAPER, Telegram, BE, Spot orders, LIVE mode, scheduler and existing Binance market streams were not mutated by this session.
