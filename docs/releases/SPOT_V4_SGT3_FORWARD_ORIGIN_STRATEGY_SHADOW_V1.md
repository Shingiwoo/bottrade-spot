# Spot V4 SGT-3 Forward Origin Strategy Shadow V1

Date: 2026-09-26

Status: ACTIVE_FORWARD_SHADOW_NATURAL_CYCLE_PASS

## Purpose

SGT-3 carries the SGT-2 Strategy decomposition into forward data without
changing canonical Strategy/Profile authority.

The shadow observes three pre-admission / discovery sources:

1. Fresh Rotation flow-admitted candidate pool.
2. Fresh Rotation flow-rejected candidates.
3. Early Spot Expansion candidates.

It freezes full current Strategy-Matrix origin matches before later
Discovery/Admission/Entry-state relabeling.

## Causal boundary

Every cycle is bound to the Fresh Rotation snapshot captured_at_utc.

Market features use only Binance Spot candles satisfying:

close_time <= source_captured_at

A current/open candle is never used.

The shadow reads 5m, 15m, 1h and 4h closed bars plus BTC 1h/4h reference
returns.

If the Fresh Rotation source is more than 20 minutes old, the cron run fails
safe with SKIP_STALE_OR_FUTURE_SOURCE and creates no new origins.

## Strategy semantics

SGT-3 preserves the SGT-2 split:

- technical Strategy pattern;
- RS-vs-BTC selection overlay;
- later entry-state Strategy.

RS-vs-BTC remains a quality-selection overlay. It is not deleted.

Benchmark-neutral Momentum remains UNDER_SPECIFIED_AFTER_RS_SPLIT and is not
promoted as a complete standalone Strategy definition.

Origin Strategy is multi-label and research-only.

## First accepted cycle

Source captured at:

2026-09-26T08:03:29.622248Z

Unique symbols: 55.

Source stages:

- Fresh Rotation flow admitted = 21.
- Fresh Rotation flow rejected = 31.
- Early Spot Expansion = 3.

Feature errors: 0.

All accepted feature cutoffs were at or before the source snapshot boundary.

Current full Strategy-Matrix matches: 50.

New origin events: 50.

Expansion-family symbols by source stage:

- Fresh Rotation flow admitted = 3.
- Fresh Rotation flow rejected = 2.
- Early Spot Expansion = 3.

The flow-rejected expansion-origin symbols were:

- BBUSDT.
- FLOWUSDT.

This is direct forward evidence that a symbol can carry a current
Breakout/Momentum expansion-origin match while Fresh Rotation flow admission
still rejects it.

All three Early Spot Expansion symbols had expansion-origin matches:

- ALICEUSDT.
- IMXUSDT.
- TUSDT.

Selected origins:

- ALICEUSDT: MEDIUM_BREAKOUT, MEDIUM_TREND_FOLLOWING,
  SWING_BREAKOUT, SWING_TREND_FOLLOWING.
- IMXUSDT: FAST_BREAKOUT, MEDIUM_BREAKOUT, MEDIUM_MOMENTUM,
  MEDIUM_TREND_FOLLOWING, SWING_BREAKOUT, SWING_TREND_FOLLOWING.
- TUSDT: FAST_BREAKOUT, FAST_MOMENTUM, MEDIUM_BREAKOUT,
  MEDIUM_MOMENTUM, MEDIUM_TREND_FOLLOWING, SWING_BREAKOUT,
  SWING_MOMENTUM, SWING_TREND_FOLLOWING.

Flow-admitted expansion-origin symbols in the same snapshot included KAITOUSDT,
STGUSDT and TLMUSDT.

These rows are forward observations only; they are not outcome labels and are
not promotion evidence.

## READY lineage

The first cycle produced one exact causal READY lineage link after the origin
snapshot:

- signal: BSP-d8d21eb39362dd5dc1512b15.
- symbol: OPNUSDT.
- READY time: 2026-09-26T08:10:45.181487Z.
- entry-state Strategy: PULLBACK.
- preserved origins: FAST_PULLBACK, MEDIUM_PULLBACK.

This first link validates the lineage mechanism. It is not yet an
expansion-to-Pullback relabel example.

Future links preserve all origin events whose symbol and causal time window
match the READY decision. Future outcome is never used to select lineage.

## Persistent state

Artifacts:

- state.json
- events.jsonl
- current.jsonl
- latest.json
- ready_lineage.jsonl
- cron.log
- SGT3_DEPLOYMENT_RECEIPT.txt

Expired origin state can re-arm into a new independent origin event.

Event writes are deterministic and protected by a cron-level flock.

## Scheduler

Owner: sentinelx.

Schedule: every 5 minutes.

The workload is a standalone research cron and does not modify the Unified BS
systemd unit.

The source universe is limited to the Fresh Rotation / flow / Early Expansion
snapshot rather than all approximately 404 Spot symbols to limit load.

## Deployment provenance

Deploy source Git SHA:

0f30887a100e0ea94d3a1150441df6a0250005f2

Script SHA256:

10794fe19e92d41ffb8a2f8046511d4b485d9512d181b191f657b52fcdaa1be1

Git/runtime script hash parity: PASS.

First-cycle artifact hashes:

- latest: d652e40635cf5105070e22572622cf570d2564e7f5f33895d341f15250409bac
- events: f3d12041fe97c9bd164ac396b892bc94996ab65254c6acca1b0e71e9e13d34fa
- current: 7f0abf456ae43367ab65767f514715c8751b561775394d485d58fa519a22086f
- READY lineage: e7376a222844552fffbc6fb94ee8677843faa156396b1aad47c4e5ed99f71696
- deployment receipt: 6cc68f81fe207e477b67827136c78145d8fb66b507818c1075a14854a6f46bb4

## Safety

DECISION_AUTHORITY=NONE

EXECUTION_EFFECT=NONE

PRODUCTION_MUTATION=false

STRATEGY_MUTATION=false

PROFILE_MUTATION=false

READY_MUTATION=false

PAPER_MUTATION=false

TELEGRAM_MUTATION=false

BE_MUTATION=false

LIVE_ORDER_CHANGE=false

No production service restart was performed.

## Upstream operational note

At first deployment the Fresh Rotation source was still the 08:03 UTC snapshot
while the 08:15 Unified BS cycle was active. The Fresh Rotation source then
advanced naturally to 08:18:34 UTC, confirming the upstream was processing
rather than stuck.

SGT-3 source freshness gating prevents stale snapshots from creating new
origins.

## Next validation

Before Phase-B 40 historical expansion:

1. confirm natural cron consumes a later Fresh Rotation snapshot;
2. accumulate forward origin events and READY lineage;
3. count expansion origins that exist while flow is rejected and later become
   admitted or READY;
4. compare origin Strategy against later entry-state Strategy;
5. keep all results research-only.

Phase-B 40 remains the next historical expansion after this forward shadow is
operationally stable.


## Natural cron validation

A later Fresh Rotation snapshot advanced naturally to:

2026-09-26T08:18:34.339066Z

The sentinelx cron consumed it at:

2026-09-26T08:20:02.023311Z

Second-cycle evidence:

- source age = 1.461404 minutes;
- unique source symbols = 55;
- flow admitted = 21;
- flow rejected = 30;
- Early Spot Expansion = 4;
- feature errors = 0;
- current full Matrix matches = 31;
- new origin events = 7;
- process overlap = NO.

Expansion-family symbols remained visible before flow admission:

- BBUSDT: SWING_MOMENTUM while FLOW_REJECTED.
- FLOWUSDT: MEDIUM_MOMENTUM while FLOW_REJECTED.

Flow-admitted expansion symbols included STGUSDT and TLMUSDT.

Early Spot Expansion included expansion origins for ENJUSDT, IMXUSDT and
TUSDT.

Natural-cycle receipt SHA256:

f36fe5dc47fc6d2ee3219b91e1f4551edcac2eac9574c4530f6ecae3ac9eb312

This validates scheduler progression, upstream freshness, closed-bar evaluation,
and state re-use without manual invocation.
