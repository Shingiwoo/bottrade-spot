# BOTTRADE Social Intelligence Radar V1 — 13 October 2026

Status: RESEARCH_SHADOW / PUBLIC INDEX DISCOVERY ONLY.
Basis: SOP-Weekly-Macro-BTC-v1.4.md Addendum V1.4 A–N and
HOTELIER_SOURCE_RADAR_SUDUT_PANDANG_2026-10-13.md.

## Watchlist

- @hoteliercrypto: external multi-topic thesis, macro, BTC, institutions, stocks, AI, credit, geopolitics.
- @DeItaone: fast news aggregator; NOT an analyst consensus or official Bloomberg source.
- @FirstSquawk: global news and geopolitical headline discovery.
- @gurgavin: compiled bank estimates, CPI/Fed/sentiment; NOT approved official consensus.
- @kodokzxs: ETF issuer and BTC fund flows; verify aggregate flow separately.
- @Rajatsoni: monetary liquidity, debt, long-run BTC thesis.

Following, quote, reply, and recommendation relationships with Hotelier
are UNVERIFIED without a dated original link. This roster comes from
the Library watchlist, not verified following graph.

## Indexed RSS is not the original X post

Public Google News RSS search queries use site:x.com/HANDLE/status/ when:7d.
RSS pubDate describes an index item, NOT necessarily X original publication.
All indexed snippets are flagged TIMESTAMP_UNVERIFIED and cannot be used to
claim a verified forecast or to evaluate prediction hit rates.
Discovery URL is Google News; original X post URL remains null.
Query matches themselves do not prove author identity.
If source fetch fails, mark UNAVAILABLE. Empty feed means no index result,
NOT no posts.

## Pipeline

RSS discovery (6 concurrent queries, maximum 3 workers, timeout 7s,
max 340KiB response/source, max 15 items/source, max 96-hour recent index)
→ normalized claim and topic
→ approximate duplicate story grouping
→ new claim and source topic angle checks
→ VERIFY_FIRST or CONTEXT_ONLY evidence triage
→ write latest.json, latest_summary.json, latest_brief.md.

Topics: geopolitics/energy, inflation/rates, institutional BTC ETF flow,
credit/global liquidity, equities/AI, real economy, crypto price structure.
Never infer a directional forecast from a truncated or indexed snippet.

View change VERIFICATION: opposing BULLISH/BEARISH thesis by SAME author,
same topic, with two independently validated original PRIMARY_X post URLs,
original UTC publication times and operator evidence. Index-only changes
are discovery-angle changes, not proven change of mind.
Multiple reposts are not corroboration.

## Execution and budget

Standalone, sentinelx user-owned; no root:
  PYTHONPATH=/path/to/git-worktree /home/coin_screener_v4_0_0_rc1_1/.venv/bin/python scripts/spot_v4_public_social_source_radar_v1.py --state-root /mnt/spot/ext/tmp/spot-social-source-radar-v1

Periodic cadence: */30 minutes, with timeout 60s, pinned commit guard.
State in /mnt/spot/ext/tmp/spot-social-source-radar-v1.
Stop by removing dedicated line from sentinelx crontab. Never alter root
cron or trading cron. User account is sentinelx, not a trading account.

No paid API subscription, no credential theft, no X login bypass,
no changes to unified BS, ready, signal, Telegram, paper/live futures,
baseline macro, M1–M9, web, or user entry decisions.
All outputs explicitly record decision_authority=NONE,
ready_effect=NONE, execution_effect=NONE.

## Acceptance

13+ unittest cases for primary/index distinction, cutoff, future leak,
source failure, dedup, no confirmation by duplicate, strict verified
opinion change, repeat idempotency, classification, trading isolation.
Test live RSS fetch before scheduling, then check a second run has zero
duplicate new claims. Record Git SHA and cron proof.
No source is elevated to official status or approved consensus.

## Limitations & next phase

Only partial public index coverage; no automatic original X permalink
verification and no guarantee that all posts are indexed.
Original account timeline, quotes, and direct opinion reversals remain
UNVERIFIED until primary evidence is independently obtained.
V2 could add official actual source checks and a separate read-only
operator UI after review. Never move social conclusions into trading
authority or auto-reforecast without new tests and approval.
