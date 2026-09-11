# Spot V4 Initial Detection Latency + Causal 15M Structure V1 — Deployment Evidence

Date: 2026-09-12

## Source and deployment provenance

- Source PR: #35
- Source merge SHA: `27428058d18bc24c2c62d8444dcae494612c2829`
- Runtime root: `/home/coin_screener_v4_0_0_rc1_1`
- Notifier runtime blob: `276ea56c9a335991b278e20a71be04341380fbdd` — parity PASS
- Causal 15m snapshot helper runtime blob: `1b4e64301f9450ce3c9ab93f4bbe6664e2b315e0` — parity PASS
- Active canary wrapper blob after diagnostic restore: `cc8179a8e8f708058a2047045350e5305483641c` — parity PASS
- Notifier state schema after cron activation: `1.2.0`
- Deployment receipt: `/mnt/spot/ext/tmp/spot_v4_initial_detection_latency_structure_27428058.deploy.receipt.txt`
- Full causal cohort report: `/mnt/spot/ext/tmp/spot_v4_initial_detection_cohort_compare_27428058.json`

## Runtime activation

The active root cron executed the upgraded notifier successfully. Existing Telegram episodes remained deduplicated and were not replayed. On the first upgraded cycle, internal causal snapshots were populated for 8 episodes with 8/8 successful captures and zero snapshot failures.

The first newly observed post-deployment alert was `DCRUSDT`:

- detection: `2026-09-11T23:02:29.794696+00:00`
- Telegram send: `2026-09-11T23:05:10.027311+00:00`
- latency: `160.233s` (~2.67 minutes)
- detected price: `15.47`

This single post-deployment observation confirms the fresh path is operational; it is not by itself statistical proof that latency is solved for every future burst.

## Full 78-episode causal reconstruction

All 78 Telegram initial-detection episodes available at validation time were reconstructed read-only from their exact immutable `detected_at` values. Binance Spot 15m klines were filtered with the causal rule:

`KLINE_CLOSE_TIME_LT_FIRST_DISCOVERED_AT`

Result:

- episodes: 78
- snapshot OK: 78
- snapshot failed: 0
- latency <= 5m: 48
- latency <= 15m: 59
- historical latency > 15m: 19
- historical median latency: 153.094s
- historical max latency: 33445.188s (~9.29h)
- canonical SMC bias BULLISH at detection: 67
- canonical SMC bias BEARISH at detection: 11
- fresh bullish CHoCH -> BOS already confirmed at detection: 42
- recent confirmed swing sequence containing LL -> later HH -> later HL: 53
- recent confirmed swing sequence containing HH -> later HL: 60

These are structural prevalence metrics, not win rate, profitability, or READY qualification metrics.

## BIGTIME forensic check

For `BIGTIMEUSDT` detection at `2026-09-11T22:17:39.089239Z`, the latest admitted candle closed at `2026-09-11T22:14:59.999Z`, before the detection timestamp.

Canonical recent confirmed pivot labels were:

`LL -> LH -> LH -> LL -> LH -> HH -> HL -> HH`

At that causal cutoff:

- SMC bias: BULLISH
- bullish CHoCH: confirmed
- bullish BOS after CHoCH: confirmed
- fresh bullish CHoCH -> BOS: true

This supports the manually observed bullish structural transition while keeping the system definition owned by the existing `screener_v33.smc` implementation.

## Delivery policy now active

- default maximum sends/cycle: 15
- selection: freshest pending episodes first
- default maximum delivery age: 900 seconds
- never-sent episodes older than the maximum age: `SUPPRESSED_STALE_BEFORE_PROVIDER`
- provider attempt for stale-suppressed episodes: false
- anti-spam identity remains `symbol + episode_id`
- historical Telegram backfill: NO

The 19 historically delayed episodes are evidence from the old queue policy. They were not retroactively changed or resent.

## Safety invariants

```text
PEMANTAUAN_AWAL_CHANGE = NO
SIAP_ENTRY_CHANGE      = NO
DISCOVERY_CHANGE       = NO
ENTRY_PLANNER_CHANGE   = NO
READY_POLICY_CHANGE    = NO
RISK_CHANGE            = NO
ROOM_CHANGE            = NO
SMC_DEFINITION_CHANGE  = NO
STRATEGY_CHANGE        = NO
LIVE_ORDER_CHANGE      = NO
```

The causal snapshot remains internal observability/research evidence and has no trading authority.
