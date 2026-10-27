# Sesi 3 — M37 integrated 1W SWING / closed-1m FAST evidence (2026-10-27 WIB)

Status: **PASS_SOURCE_REGRESSION_102 / COPY_STATE_BENCH_PASS / NOT RELEASED / SHADOW_OFF**.
Do not call this a live READY or business acceptance. Neither change is merged into main or running on S8.
This is a bounded engineering session, not a trade.

## Baseline / repository control

- Base main: \`cf68150209bd5ad13b84b1d4dffde7d8ed79d464\`.
- Session 1 draft PR #1701: \`dbf9ac1d766998cfdbb15ca7ac2a48a74bd30d49\`.
- Session 2 draft PR #1702: \`d3320e256e2d6e93670013a52978e489bb8713d1\`.
- Integration branch: \`integration/m37-1w-1m-20261027\`, merged S1 + S2 in *isolated* worktree then implemented fixes.
- Active runtime S8 systemd ExecStart verified: immutable release \`71b1c5f4f5f5d4c35106d616a27a9cec5134c208\`; existing \`spot-v4-unified-bs-v1.timer\` active/enabled.
- Active S8 mutable source: \`/var/lib/bottrade-spot-s8/bs/research\`, **not** legacy \`/home/coin_screener_v4_0_0_rc1_1/research\`.
- The M36 known heavy-cycle debt persists. Natural-cycle observation 2026-10-27 local 01:40 (CET) recorded service wall \`302.679s\`, strictly above the 300s business target. Do not add public API fetches to active schedules before a verified total/worst-case budget proof.

## Critical defect corrected from S1

**Verified on active M08/M09/M10 packets:** upstream Opportunity, Market Context, and M10 Invalidation contain **zero canonical FAST/MEDIUM/SWING lanes**. S1 code checking \`context.lane\` in M10 could never enable 1W in production. S3 removes the unreachable fetch and preserves explicitly unavailable M10 1W when no signed lane exists.

The existing native closed-1w structural builder is retained, but now consumed by a **post-M19 exact SWING-only observational sidecar**, never an inferred market-mover lane. This owner reads the same closed Binance Spot 1w data with native HH/HL/LH/LL, BOS/CHoCH and zone geometry, selects at most **2 unique SWING symbols** with complete exact M18/M19 identity, and never writes M10/M19 or READY.

## Integrated source changes

1. \`screener_v33/spot_v4/native_htf_structure_v1.py\` — existing S1 closed-1w structure builder reused with no broad HTF fetch.
2. \`screener_v33/spot_v4/unified_invalidation_research_v1.py\` — removed impossible upstream lane-based weekly call; M10 original owner remains unchanged until explicitly qualified evidence is available downstream.
3. \`screener_v33/spot_v4/swing_conditional_1w_structure_v1.py\` (new) — bounded post-M19 1W SWING observation with exact Opportunity+Generation+Market-Context+Entry-Policy identity.
4. \`screener_v33/spot_v4/fast_conditional_1m_structure_v1.py\` (S2) — opt-in closed-1m FAST observer, max 3 symbols, fresh closed bar <=120s, no universal scan; S3 adds Generation Sequence and explicit M19 evaluated-at provenance.
5. \`scripts/spot_v4_final_qualification_v1.py\` — existing M19 child optionally writes independent 1m/1w JSON observational snapshots **after** canonical M19 output, without requalification.
6. \`scripts/spot_v4_strategy_matrix_shadow_v1.py\` — existing Unified BS parent can pass explicit opt-in CLI flags: \`SPOT_V4_FAST_1M_SHADOW_ENABLED=1\`, \`SPOT_V4_SWING_1W_SHADOW_ENABLED=1\`. Both default OFF. No new service/timer.
7. \`spot_v4_web/conditional_structure_projection.py\` (new) — fail-closed exact M10+M14/M19 cross-source projection. Requires matching OID, GID, MCID, symbol, lane, Generation seq, Entry Policy ID, Qualification ID/status/pass and matching M19-cycle timestamp. New 1m/1w evidence may replace the corresponding M10 UNAVAILABLE read-model slot **only as observational source**, and is otherwise invisible.
8. \`spot_v4_web/candidate_reconciliation.py\` and \`spot_v4_web/adapter.py\` — load only fresh optional source packets and expose read-only 1W/1m in M37 timeframe data. Original Primary-4 eligibility, Telegram and entry policy remain untouched.
9. Regression tests and this operations receipt.

## Positive / negative verification

Test runner: SentinelX, VPS \`vmi3305168\`, isolated Git clone, release Python + pytest; no change to systemd or live research state.

- Source **102 passed / 0 failed** in 3.93 sec on a single combined suite: S1, S2, new S3 weekly, new M37 projection, S11 four coin negative controls, native HTF, M18 and M19.
- Positive: fully built closed weekly structural pivots/BOS using real native code, exact FAST current Generation 1m, exact SWING weekly M37, no READY authority.
- Negative: future/current candle, stale cutoff, reordered candles, missing/duplicate Opportunity, replaced Generation, wrong Market Context, Entry Policy mismatch, Qualification mismatch, wrong lane, no S/R zone, wrong GID, excessive drift, invalid/chase, unqualified statuses, capped requests, and exclusion of invalid Primary-4.
- Four-coin S11 fixtures \`TREE/BMT/DODO/ERA\` and negative controls were included in the 102-pass combined regression.
- M37 test verifies optional micro sidecar changes read model only; Primary-4 selection remains identical when micro evidence is included.
- Additional focused tests before integration: 88/88 combined initial S1+S2; 95/95 after M37 code, 21/21 S11+M37 subset.
- Production **read-only copy-state** eligibility: latest scanned M18/M19 source qualified at that moment yielded 1 FAST candidate, **0 SWING**; 3 no-network mock-data benchmark invocations 0.0474s / 0.0335s / 0.0347s. These timings exclude REST/UDS broker/429/retry and are NOT proof of live cadence. Do not infer presence of any LIVE BUY/READY from a shadow candidate.

## Binance docs reviewed

Official Binance Spot REST \`GET /api/v3/klines\` interval list includes \`1m\` and \`1w\` (weight 2 per call), with closed-time semantics; the WebSocket kline event has a separate \`k.x\` close flag. The implementation reuses the existing governed \`BinancePublicClient.get_klines(..., as_of=...)\`, no direct network client and no new streaming subscription.

- https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market
- https://github.com/binance/binance-spot-api-docs/blob/master/web-socket-streams.md
- https://github.com/binance/binance-spot-api-docs/blob/master/faqs/market_data_only.md

Worst-case extra nominal REST weight if **both flags eventually enabled**: 3 * 2 + 2 * 2 = **10** weight per Unified BS cycle (excluding broker/retries). No quota claim until observed under official governed UDS broker.

## Release blockers / next bounded task

**NOT READY TO DEPLOY:**
1. A natural heavy-cycle runtime already exceeded strict <300s (302.679s); do not add 1m/1w request pressure to it without production-like rate-limited copy-state end-to-end benchmark and <=60s M19 child budget acceptance.
2. Full repo broad regression and S8 trusted-subprocess admission/clock tests are not yet complete. The 102-pass tests are targeted, not full acceptance.
3. M37 source read model regression is positive but the live Web UI/HTTP page and cycle-coherence timing have not been verified because this release is not deployed.
4. Genuine SWING production coverage is not yet proven; current exact M19 cohort had zero SWING matches in one read-only snapshot. Lack of observational samples is not a valid trading setup or a license to infer lane.
5. Need approved reviewed merge path, immutable exact-SHA release, rollout dry run with flags OFF, postdeploy natural verification, rollback receipt, and Git deployment documentation; must retain M19/M21/Primary-4/Telegram/PAPER/BE/LIVE authority boundaries.

No main merge, scheduler activation, systemd configuration change, root ACL change, PAPER/BE/live order or Telegram message performed. Stop this session after the bounded source integration and documentation. Do not auto-merge draft PRs.

## Rollback

Both flags unset means no new public 1m or 1w fetch. The read model fails closed when new sidecar files do not exist. Use prior exact immutable S8 release and record any controlled cutover/rollback when separately approved.

**Decision authority:** NONE for all new evidence. **Execution effect:** NONE. **ready_mutation/paper_mutation/telegram_mutation/be_mutation/live_order_change:** FALSE.
