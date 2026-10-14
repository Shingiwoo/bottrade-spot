# BOTTRADE SPOT V4 — Fundamental Catalyst Intelligence / Pre-Gainer Roadmap

**Date:** 2026-10-10 (WIB)  
**Status:** PLANNED / RESEARCH BACKLOG / DOCS-ONLY  
**Implementation / deployment:** NOT AUTHORIZED, NOT IMPLEMENTED  
**Library master copy:** `BOTTRADE_FUNDAMENTAL_CATALYST_INTELLIGENCE_ROADMAP_2026-10-10.md`  
**Change ID:** `BS_FUNDAMENTAL_CATALYST_INTELLIGENCE_ROADMAP_20261010`

## 1. Goal lock

**Problem:** Public institutional projects and token-relevant catalysts can become known before an explosive price move, yet isolated news lists and hindsight narratives do not provide a point-in-time, actionable trading decision. BOTTRADE needs to use public catalyst evidence to improve **early candidate priority**, then confirm price/volume/RS/flow with its existing components.

**Bounded deliverable now:** Record a future capability proposal in Git + Library only. No operational change.

**Future business outcome to test:** Detect promising, independently evidenced candidates **earlier** without increasing false entries, chase rate, stale catalysts, low-room signals or operating cost.

## 2. Mandatory architecture freeze compliance

This proposal MUST follow:
- [FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009](../canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md)
- [PRIMARY_SYSTEM_OBJECTIVE_V1](../canonical/PRIMARY_SYSTEM_OBJECTIVE_V1.md)
- [CHANGE_CONTROL](../canonical/CHANGE_CONTROL.md)

This is **NOT** a new standalone radar component, screener, scheduler, READY authority, independent research service, fourth lane, new strategy, or competing data silo.

`Fundamental Catalyst Radar` is a descriptive name for a **future enhancement within EXISTING** owners:
1. **#1 Market Data & Intelligence**: first-party/public external project, bank, regulator, GitHub, tokenomics and news evidence.
2. **#2 Unified Discovery & Early Detection**: existing Pure BS / Fresh Rotation / Major Mover / Sonar / FAST Strength consume ranked evidence without BUY authority.
3. **#3 Persistent Unified Opportunity**: keep deduplicated event IDs, first-seen times, episode/generation identity and provenance.
4. **#12 Observation/Research**: point-in-time historical/forward evaluation using existing datasets, no new permanent collector.

Only existing Entry Planner + Final Qualification + Canonical READY can decide a trade. External news/marketing never directly grants READY or order permission. BE/Telegram/LIVE/PAPER semantics unchanged.

## 3. QNT motivating example (historical, NOT real-time signals)

From Binance QNTUSDT historical Spot:
- Sep 16 daily close **$61.10**; Sep 21 daily close **$66.87**.
- **Sep 22 18:00 WIB**: closed 1H QNT around **$69.15**, breaks prior daily high around **$68**, 1H RVOL ~**2.84x** vs previous 24 hourly bars.
- **Sep 22 19:00 WIB**: next closed 1H around **$71.01**, RVOL ~**2.65x**.
- Sep 23 close **$70.62**; Sep 24 close **$90.10**; Sep 26 close **$151.52**; Sep 27 intraday high **$373**.

Public source chronology: The Clearing House announced tokenized/on-chain money initiative in June 2026 **without naming Quant as winner**; Quant was named as technology provider on Sep 24, 2026. Prior institutional experience could inform sector watch, not a claim of foreknowledge.

**Critical limitations:** Reconstructed Spot detection is *not* evidence BOTTRADE actually issued a Sep 22 alert, nor proof an entry/stop would have been valid. Do not use Sept 24 company selection or Sept 27 $373 outcome for Sept 22 evaluation. Historical QNT derivatives OI for that period was unavailable on one Binance query (HTTP 403), so OI-reservoir claim remains UNVERIFIED. Verify time of official announcement before timestamping any event.

## 4. Causal data sources and decision boundaries

Start with sources already possible for free/public research:
- Official project blog, documentation, roadmap, GitHub release and governance.
- **Counterparty official** announcement (the bank/enterprise itself); regulator or filings.
- Token emission/unlock/escrow, fees, on-chain revenue and token economics.
- News/RSS/social posts only for discovery, not primary confirmation.
- Binance Spot/Futures closed OHLCV, RVOL, RS vs BTC, OI, funding and taker flow for independently observed market confirmation.

Separate token benefit:
`DIRECT_TOKEN_DEMAND` / `INDIRECT_ECOSYSTEM_GROWTH` / `COMPANY_ONLY` / `NARRATIVE_ONLY` / `UNKNOWN`.

A large technology contract **does not prove clients must buy the coin**. Require documented linkage for token-demand claims.

Evidence metadata must include `source_url`, source type, `published_at_utc`, `first_seen_at_utc`, `public_as_of_utc`, `event_id`, `symbol`, freshness, corroboration, token impact and existing opportunity episode ID. Unknown timestamps remain UNKNOWN. Display times in WIB.

Suggested **metadata**, not a new parallel lifecycle:
- `SECTOR_EARLY_WATCH`: opportunity public, provider/coin unknown.
- `PROJECT_CATALYST_WATCH`: possible beneficiary, not confirmed.
- `MARKET_IGNITION_OBSERVED`: existing Sonar detects point-in-time activity.
- `CATALYST_CONFIRMED`: authoritative timed public announcement.
- `CATALYST_DISPROVEN_OR_STALE`: invalidate/downrank old/unsupported claim.

Merge those hints into existing Sonar/Major-Mover/Opportunity semantics. Do not invent new trading decisions or bypass CHoCH/BOS, EMA, RR, liquidity, BTC/USDT.D, RS, anti-chase or existing authority.

## 5. Research design and guardrails

Use **historical as-of T0**: at 22 Sep 18:00 WIB, a candidate can only use news already public by then and *closed* candles then observable. News retrieved today cannot be retroactively labeled as seen in September.

Fixtures: QNT, LSK, ONE, **plus independent negative controls** (press releases that did not move, social rumors, fake breakouts, BTC risk-off, no token capture, ticker collision, stale headline, high volume followed by dump). No winner-only backtest.

Evaluate existing baseline vs catalyst-aware priority using:
- first public catalyst / first-seen timestamps and freshness,
- first detection, time before +3/+5/+10/+20%, rank uplift,
- universe-denominator recall, false alerts/day, precision,
- actual READY conversion, missed opportunities and chase,
- TP1-first vs STOP-first, MFE/MAE, PF, expectancy after fees/slippage,
- RAM/CPU/network cost and any new data fees.

Avoid paid subscriptions until free/public-source incremental value is demonstrated; respect source terms. Do not ingest material confidential/inside information.

## 6. Future bounded milestones (requires separate explicit approval)

1. **Inventory only:** identify existing external intelligence owner, source ingest, Sonar input, dedup, scheduler and historical replay facilities; document actual gap; confirm architecture compatibility.
2. **Source validation:** map high-quality official + counterparty public feeds to existing intelligence evidence, not a new collector.
3. **Causal replay:** QNT Sep 22 historical evidence + LSK/ONE + negative controls; report leakage and exact missing data.
4. **Optional existing-owner integration:** only after evidence, add time-stamped catalyst metadata/priority to **existing** opportunity and existing Sonar consumers (no READY change).
5. **Independent holdout & forward check:** compare latency/precision, false positives, economic outcomes/capture and infra budget; decision KEEP / REPAIR / RETIRE / gated promotion within existing owner.

**STOP** if scope requires a 13th component, permanent timer, duplicate screeners, READY owner or user-expense commitment. Architecture amendment would need a distinct explicit user decision.

## 7. Scope, safety and definition of done (this documentation request)

- Allowed: this Markdown roadmap and linked Library copy.
- Unchanged: runtime, VPS, database, code, Binance API order routes, BE, strategy matrix, Market Regime authority, canonical READY, Telegram BUY, PAPER/LIVE, systemd/cron and paid services.
- Review boundary: documentation-only draft PR; **do not auto-merge** or deploy.
- DoD: versioned file in Library, Git branch/PR linked, clear PLANNED status, no live changes.
- Future changes: bounded objective; Git-first, tests/replay/holdout, review, authorized exact-SHA deploy, runtime parity and rollback.

No early detection guarantees a +10%, +20% or +400% return. Fundamental tells *why* a project might attract capital; technical + flow + regime and canonical BS qualification decide if and when an entry is valid.
