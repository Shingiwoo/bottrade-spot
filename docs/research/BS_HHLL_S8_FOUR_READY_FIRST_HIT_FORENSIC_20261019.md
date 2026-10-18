# BS S8 — Four Immutable FAST READY: SL/TP1 First-Hit & Invalidation-Scope Forensic

**Date:** 2026-10-19 WIB.
**Change ID:** `BS_HHLL_S8_FOUR_IMMUTABLE_READY_FIRSTHIT_FORENSIC_20261019`
**Owner:** `ENTRY_RESEARCH` (existing BS Research sector only).
**Authority:** `HISTORICAL_DESCRIPTIVE_ONLY`, NO READY/PAPER/SL/TP/LIVE/BE alteration.
**Checkpoint:** `S8_FOUR_ID_MATCHED_PUBLIC_SPOT_1M_5M_PRICE_FIRSTHIT_VERIFIED / ORIGINAL_OWNER_EVENT_TIMELINE_PENDING / NOT_TRADE_PNL / NOT_PRODUCTION`.
**Stacked Git baseline:** S7 PR #1254 head `b0f2d8ee46fc34f621c571c5055c3cb72c414c9d`. Upstream S2–S7 PRs are unmerged drafts; later `main` includes unrelated Web work. Do not merge or cherry-pick this branch into live qualification.

## 1. Pre-specified four-case design and source records

Based on operator Library `BS_STRUCTURE_REGIME_HHLL_EARLY_SNR_TRENDLINE_SL_FIRST_SPEC_20261017.md` §9/S8, this audit **does not choose examples by running the proposed challenger**. The four plan IDs were locked in the spec and archived 2026-10-17 research PR #1239 `docs/research/BS_FAST_FOUR_READY_HHLL5X5_SNR20_TL20_REPLAY_20261017.md`. GMX is a positive control; GTC, AMP and EDU are negative SL-first controls. Such a deliberately selected historical set is **not independent holdout**.

Direct immutable registry source on VPS (read-only): `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_canonical_bs_plan_ready_v1/latest.json`; file SHA-256 `8c11235b02f6049d0f8a9bbeac6cf691c61428bb17762012c12317ef3573e2ad`. Exact four IDs and separate Opportunity/Generation/Plan hashes were matched. All four records: `CANONICAL_READY`, `immutable=true`, lane FAST, LONG, `execution_mode=NORMAL_RETEST`, selected invalidation scope `EXECUTION`, `stop_widening=FORBIDDEN`. These are original READY **plan prices**, not proof of trade admission.

| Symbol | Immutable signal ID | READY UTC (WIB +7) | Entry | Frozen SL | Frozen TP1 | Risk % | Plan TP1 R:R |
|---|---|---|---:|---:|---:|---:|---:|
| GMXUSDT | `BSP-47384c0a662558797f5c88c8` | 2026-10-15 12:42:59 | 8.22 | 8.15004 | 8.55 | 0.851095 | 4.716981 |
| GTCUSDT | `BSP-d300b5f8c744c2858d2b5b99` | 2026-10-15 19:33:34 | 0.19712 | 0.19483469 | 0.20501 | 1.159350 | 3.452486 |
| AMPUSDT | `BSP-a5d12c5d728e2790c3c5620d` | 2026-10-15 22:21:42 | 0.000673 | 0.000655 | 0.000709 | 2.674591 | 2.000000 |
| EDUUSDT | `BSP-a8463610be2db89b46e48f7b` | 2026-10-15 22:47:48 | 0.0754 | 0.0743 | 0.0785 | 1.458886 | 2.818182 |

Risk % = `(entry - frozen_SL)/entry × 100`; TP1 R:R = `(TP1 - entry)/(entry - frozen_SL)`. These are **mathematical plan geometry**, not realized PnL, fees or feasible fills. Historical 5m owner `generation_risk_pct` may differ from final selected-plan risk and is not substituted for these values.

## 2. Market evidence and observation method

Official Binance Spot public market REST `GET /api/v3/klines` via `https://data-api.binance.vision`. Reference `https://developers.binance.com/en/docs/products/spot/rest-api`. Unauthenticated public read-only endpoint; no account, API keys, order history or Web/BE request.

Independent current retrieval used exact `startTime` **strictly after original READY**, interval 1m and 5m; as-of 1h/15m/5m inputs were separately fetched with `endTime=READY`, keeping only **close_time <= READY**. The forward horizon ends `2026-10-17T11:00:00Z` (18:00 WIB). Forward observations only include **fully closed** candles by that horizon; source pages were checked for unique consecutive bar opens, and complete source arrays are SHA-256 hashed in `research/fixtures/bs_four_ready_s8_public_market_receipt_20261019.json` (15.8 kB). The receipt contains ranges/digests, **not raw complete OHLC arrays**. To reproduce raw calculations, request the public Spot API using the exact symbol/interval/time window stored in the fixture and verify the SHA; a future public data revision might change a digest.

A first hit is defined by OHLC `low <= frozen_SL` or `high >= frozen_TP1` **after READY**; within the same candle, both hit → `AMBIGUOUS_BOTH_SAME_CANDLE`. First-hit timestamps show the **start of the 1m or 5m candle containing the level**, not precise intrabar trade time. Because an entry order/fill is not established, this is a **conditional signal-level first-hit** from published levels, not an executed stop or trade profit. A price crossing SL while no order is open is still only a research outcome.

| Symbol | 1m first hit | First 1m hit candle starts (UTC) | Equivalent WIB | 5m status | First 5m hit candle starts UTC |
|---|---|---|---|---|---|
| GMX | **TP1_FIRST** | 2026-10-15 23:26 | 16 Oct 06:26 | TP1_FIRST | 2026-10-15 23:25 |
| GTC | **SL_FIRST** | 2026-10-16 02:52 | 16 Oct 09:52 | SL_FIRST | 2026-10-16 02:50 |
| AMP | **SL_FIRST** | 2026-10-16 00:44 | 16 Oct 07:44 | SL_FIRST | 2026-10-16 00:40 |
| EDU | **SL_FIRST** | 2026-10-16 00:12 | 16 Oct 07:12 | SL_FIRST | 2026-10-16 00:10 |

**Price-extreme checks:** GMX pre-first-hit low 8.17 stays above SL 8.15004. GTC pre-first-hit high 0.20468 is below TP1 0.20501, and low reaches 0.19477 below SL 0.19483469. AMP before-first high 0.000679 below TP1 0.000709, and low reaches exactly 0.000655 = SL. EDU before-first high 0.0754 below TP1 0.0785 and low reaches 0.0743 = SL. The subsequent full-horizon highs (GMX 9.15, GTC 0.27732, AMP 0.000849, EDU 0.0804) are **hindsight market extremes after first hit** in some cases, never achieved trade returns or inputs to candidate decisions.

As-of last closed 5m price before READY: GMX 8.29 (12:39:59.999Z); GTC 0.20092 (19:29:59.999Z); AMP 0.000673 (22:19:59.999Z); EDU 0.0754 (22:44:59.999Z). Note that original entry *reference* differs from contemporaneous last-close for GMX/GTC; **fill price is not verified**.

## 3. Four signal-specific invalidation and location findings

### GMX — positive control; do not manufacture a false veto

Original selected SL 8.15004 is `PHASE4_FROZEN_SNR_STRUCTURAL_BUFFER`, label `SUPPORT_BUFFERED_INVALIDATION`, 5m EXECUTION; distinct from the original generation-candidate pivot 8.17. 1m price level TP1 first after READY. Archived, **not independently TV-certified**, PR #1239 15m HHLL5x5 last `LL 8.13`, 5m last `HL 8.17`, 15m reference next resistance 8.36 before TP1 8.55. This is a direct counterexample to a hypothetical hard condition `15m 5/5 HH+HL or reject`. It does **not** prove early-support/reclaim was independently certified at T0.

### GTC — buffered SL still SL-first

Original selected SL 0.19483469 under 5m generation candidate/pivot 0.19553, from `PHASE4_FROZEN_SNR_STRUCTURAL_BUFFER`. The exact plan TP1 0.20501 stayed unhit before the SL-first candle; pre-hit 1m high only 0.20468. Archived source comparison: 15m last `HL 0.19553`, 5m `HL 0.19632` after an earlier `LH 0.1998`, and SNR reference R0.2086 **above** TP1. Therefore **not** an automatically evidenced “target beyond nearest resistance” case; the causal question is breakout/retest acceptance and execution timing, not stop buffer alone. Whether a 5m reversal event was valid at READY is **NOT VERIFIED from exact original source/event receipts**.

### AMP — support-pivot touch unbuffered and target behind resistance

Original selected SL 0.000655 is exactly original `5m LL` generation anchor 0.000655; no below-anchor price buffer for that pivot. First forward 1m low reaches exactly the frozen SL prior to TP1. Archived, non-TV-certified structural review: last 15m `LH 0.000668`, 5m `HL 0.000660`. Reference 15m resistance 0.000685 and 1h 0.000684 are both **below TP1 0.000709**. At original entry 0.000673, reference room to 0.000684/0.000685 is approximately **1.63%/1.78%**, while TP1 is **5.35%** above. Supports investigating whether resistance reversal/acceptance and target room were valid at T0, **not** a retrospective permission to rewrite SL or auto-gate every breakout.

### EDU — micro stop below attempt pivot but above thesis-level 15m HL

Original SL 0.0743 equals selected `5m HL` anchor 0.0743. Archived structural comparison reported last `15m HL 0.0736` and latest `5m LH 0.0748`, with 1h resistance 0.0779 below TP1 0.0785. SL 0.0743 is **above** the 15m HL 0.0736; a possible distinction between stopped **micro execution attempt** and still-surviving **parent thesis**. A fresh 5m reclaim may have occurred just before READY and **must not be rejected without source event chronology**. Market-level SL-first is not proof that thesis failed. If a broader parent stop were more structurally legitimate but worsened R:R, the correct future design question is improved entry or WAIT *before issuance*, not widening frozen historic SL.

## 4. Measured vs unknown and conclusion

**Verified in this S8 run:** exact four canonical signal/generation/opportunity identities, immutable flags, original stop/target/entry values and plan hashes, source metadata, four as-of closed market snapshots, 1m/5m public forward first-hit status with bar timestamps, risk % and R:R plan math, comparison of selected SL to original generation anchor. Fixture includes per-interval/public query hashes.

**Only archive-derived, not independently certified today:** HHLL Pine 5/5 labels, Swing HiLo20/TL20 resistance values, `TRENDLINE_CROSSED`, earlier conditional comparison. PR #1239 source remains research/unmerged, and known S2 XFAIL plus S3/S5 semantic plateau/Pine parity limitations persist.

**NOT verified:** original S6/S7 regime/location computation against fully bound **live archived 15m/5m producer event envelopes** at each READY; exact original active BS ATR-zone nearest relevant resistance and role-reversal receipts at each T0; parent thesis stop provenance beyond selected execution anchor; actual PAPER admission/position/fill (earlier research states `SONAR_DECISION_MISSING`); intrabar tick order, fees/slippage, realized PnL, opportunity cost, or whether proposed WAIT would have saved a historical loss. Do not infer causality from selection after known outcomes.

**Forensic classification:** GMX `POSITIVE_CONTROL_RETAIN`; GTC `BUFFERED_STOP_TIMING_HYPOTHESIS`; AMP `AT_RAW_PIVOT_AND_REFERENCE_BARRIER_HYPOTHESIS`; EDU `MICRO_EXECUTION_VS_PARENT_THESIS_SCOPE_HYPOTHESIS`. These are **research questions**, not canonical score rules or decisions, and not all stop-first cases are alike.

## 5. Code/tests, no-deploy boundary and next phase

- `research/bs_four_ready_forensics_s8.py`: pure exact-ID frozen READY validator, conditional post-READY 1m/5m first-hit computation with ambiguous-case guard, and persisted public receipt consistency checks. No network access inside module.
- `tests/test_bs_four_ready_forensics_s8_20261019.py`: **19 tests PASS** on synthetic immutable plans, missing/malformed candle, future/unclosed, same-candle ambiguity, source identity, 1m/5m consistency, and pinned real public receipt including four outcomes.
- `research/fixtures/bs_four_ready_s8_public_market_receipt_20261019.json`: compact real-public-Spot derived receipt; no order history, private exchange keys or downstream live state. The fixture validates internal coherence; it **cannot independently reconstruct full raw bars without re-fetching them**.
- S2–S8 combined isolated QA: **133 PASS, 1 known S2 XFAIL**, with 17,039 existing pandas/NumPy deprecation warnings in older S5 suite. Governance/doc sync to run on exact Git commit after PR branch creation.

**Next S9:** preregister independent multi-symbol/multi-regime holdout with live owner/source packets, positive control retention, missed winners, recall/latency, first-hit, feasible fills, costs and stop scope; do not train or select thresholds from these four historical cases. Before any S10 promotion, full parity and real producer-envelope proof must be satisfied.

**Rollback:** close/revert S8 standalone draft files, retain immutable READY registry and runtime untouched. No deployment, stop adjustment, timer/service restart, BE permission change, or root operation.
