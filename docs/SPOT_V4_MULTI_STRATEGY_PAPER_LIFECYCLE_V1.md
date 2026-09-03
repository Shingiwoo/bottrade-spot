# Spot V4 Multi-Strategy Paper Lifecycle V1

Status: implementation candidate; deployment and forward runtime proof remain
separate gates.

## Scope

- `CONTINUATION_V4` is adapted without changing qualification, risk, room, SMC,
  anti-chase, READY, or canonical TP1 behavior.
- `MACRO_SCALP_V1` admits only exact `detection_id` joins in
  `BTC_NEUTRAL_USDTD_FALLING`.
- Macro geometry reuses the existing causal continuation geometry builder.  The
  Dynamic Target Ladder remains the shared TP Leader; +4/+8 research thresholds
  are never hard-coded as production targets.
- Every frozen signal is keyed by strategy + symbol + generation/detection ID.
  The same symbol may therefore coexist across strategies.
- The common lifecycle records forward fill, TP1..TP10 `first_hit_at`,
  `highest_tp_hit`, `invalid_at`, MFE, MAE, and conservative same-bar ambiguity.
- Telegram stores one `message_id` per `signal_id`; subsequent lifecycle changes
  use `editMessageText` in the same existing Spot topic.

## Forward-only guarantees

The first activation writes an immutable cutover.  Events before it are not
backfilled.  Macro detection executable fill remains opportunity-cost evidence;
the paper fill is the first forward 1-minute open at or after strategy decision.
The fill bar cannot contribute target, invalid, MFE, or MAE evidence.

## Resource policy

The runtime consumes existing Early Entry registrations/current observations
and existing Macro Context records.  It does not create BTC, USDT.D, CoinGecko,
CoinPaprika, or strategy-specific kline collectors.  One common bounded 1-minute
lifecycle fetch is shared by all admitted strategies.

## Macro Scalp producer compatibility

The runtime accepts the actual Early Entry V1.1 current-observer schema:
`current_price` is paired with `last_settled_at`, with
`observer_registered_at` and `last_kline_open_ms` as causal fallbacks.  The
five-minute freshness gate remains mandatory.  `latest_summary.json` exposes a
Macro Scalp funnel from post-cutover registrations through exact join, regime,
fresh price, geometry, creation, and strategy-aware dedup.

## Safety

`EXECUTION_EFFECT=PAPER_ONLY`.  Binance live order eligibility remains false.
Frozen identity, entry reference, invalidation, and targets cannot be mutated by
lifecycle updates.

## Deployment gate

Before deployment: compile, targeted tests, full regression, exact-SHA isolated
worktree validation, backup, runtime hash comparison, and Frix-readable evidence
are mandatory.  No service restart is permitted unless the controlled deploy
plan proves it is required.

## Counterfactual observability semantics

`COUNTERFACTUAL_NOT_READY` is an expected Macro Scalp strategy rejection,
not an operational runtime failure.

The forward producer records the funnel separately as:

- `geometry_build_complete`
- `counterfactual_ready`
- `counterfactual_blocked`
- `tp_leader_ready`
- `created`
- `dedup_existing`

Blocked counterfactual plans are aggregated in `macro_plan_failures` and a
bounded diagnostic sample is exposed in `macro_plan_samples`.

This observability change does not relax or modify room, risk, SMC,
anti-chase, market-freshness, or Continuation V4 qualification gates.
Observer-price freshness remains capped at 300 seconds. Live Binance order
eligibility remains disabled.
