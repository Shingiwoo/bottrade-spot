# Market Movers → Opportunity Journal R1 (19 Oct 2026)

Status: **RESEARCH SHADOW CANDIDATE** until scoped acceptance and root-owned unit verification.

## Customer finding / original case
The user selected ALT, OSMO, SENT, ENA, ERA, AMP around 05:00–05:40 WIB by combining Market Movers 4H/24H with a prior BTC macro forecast. The original BTC analysis describes **NEUTRAL–BEARISH / RECOVERY_UNCONFIRMED**, supporting conditional rebound only if BTC holds 81,760 then accepts 82,295/82,940; below 80,684 risks downside. This forecast was documented around 05:04 and evidenced to the assistant at approx 05:20. The later VPS weekly baseline `MW-2026-W43-PRE_RELEASE-OPERATOR-v2` was generated **08:21 WIB** and activated **08:24 WIB**, despite its `valid_from` Monday midnight. It MUST NOT be attributed to a 05:40 event.

## Objective
1. Retain the **actual 1H/4H/24H Top 10 rank and BTC market regime at observed time**, not rolling 24H stats copied after the move.
2. Persist first-seen per symbol, per window, per side, per **WIB day**, and mark startup left-censoring.
3. Freeze the as-of BTC macro baseline only when generated/activated timestamps precede captured time.
4. Independently collect public Binance Spot quotes for ranked + tracked symbols even when symbols exit Top 10. Evaluate sampled forward returns and MFE/MAE at 15,30,60,120 minutes with explicit censorship for missed ticks.
5. Report evidence-backed *best WIB scanning hour* segmented by BTC regime and causal macro (minimum 30 completed observations across 5 distinct days) and rank current **WATCH-only** coin opportunities. Historical outcome = research, not entry permission.

## Scope and governance
- New isolated `research/market_mover_opportunity_v1` package, tests, systemd *templates*, README and this change note, plus CHANGLELOG. No modification of existing Web, Sonar, Pure BS, READY/PAPER, BE, Telegram, exchange orders or account credentials.
- Existing P8 Live Monitor public GET endpoints are **upstream observations only**: `/api/v2/market-movers/live` and `/api/v2/quick-radar?symbols=`.
- Weekly SOP `SOP-Weekly-Macro-BTC.md V1.3` governs forecasts as conditional inputs rather than actual. Canonical Crypto SOP V2.1 stage-before-magnitude, price location, forward RS, flow, and BTC context remain independent decision gates.
- Timer `spot-market-mover-journal-r1.timer` is a new **bounded research producer** (once/minute, 1 process, read-only market/public input, DB write-only under dedicated research path). It does not grant or modify any trading rights. Root-owned source pinned to exact Git SHA; separate unprivileged service account; lock-down systemd permissions; operator-controlled activation; rollback = disable timer, preserve journal. Do not install on production until test/receipt.
- No genuine **optimal hour** can be claimed from 19 Oct alone. If `sample_status` is insufficient, `recommended_hour=null`. Avoid hindsight, survivor bias and replacing forecasts after later actuals.
- Coin sample ranks can re-enter, but first-event de-dup prevents one coin showing up in multiple windows inflating the best-hour study.
- This is *research-only*; `decision_authority=NONE`, `can_buy=false` everywhere. No polling account API.

## Data / evidence
- SQLite WAL `captures`, `rankings`, `discoveries`, `ticks`, `outcomes`, all timestamped.
- Quote samples can miss intraminute wick high, and the observer's first 30 minutes are `bootstrap_censored` to avoid claiming first-seen too early.
- Parent market BTC macro baseline `valid_from` must not override actual generated/published/activated time. An older forecast may be stored as operator-provided evidence with real registered time, not silently backdated.

## QA and staged rollout
- Verify exact merge SHA, unit tests/causal macro, local HTTP fresh market, full quote-data integrity, candidate report, *censored* future outcomes, no loop in Web service.
- Start minute timer with service permissions allowing only research DB path. Verify 2+ consecutive captures, no gaps, weekly macro source and BTC are nonfuture, root receipts and stop/rollback path.
- Monitor at least 24h for gaps, quota/network failures, WAL size and performance. No automatic promotion/BUY.
