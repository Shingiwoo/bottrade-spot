# Spot V4 — Candidate Workspace Chart Layout Correction V1

Status: **PRODUCTION ACTIVE / EXACT-SHA CUTOVER PASS**
Date: **2026-10-03**
Scope: **P7 presentation-only chart geometry**

## Operator-approved geometry

~~~text
┌───────────────┬───────────────────────────────┐
│ 5M chart      │                               │
│               │                               │
├───────────────┤           1H chart            │
│ 15M chart     │           full height         │
│               │                               │
└───────────────┴───────────────────────────────┘
~~~

Desktop implementation:

~~~text
left column  = 1fr
right column = 2fr
row 1 = Chart A / default 5M
row 2 = Chart B / default 15M
right = Chart C / default 1H spanning both rows

grid areas:
chart-a chart-c
chart-b chart-c

workspace height = clamp(620px,72vh,860px)
~~~

Chart renderer, backend endpoints, candle count, SnR, HH/HL/LH/LL, stale-request protection and timeframe controls are unchanged.

## Rendered geometry evidence

Chromium 1600x1000:

~~~text
Chart A = x 50.0 / y 343.2 / width 497.3 / height 351.5
Chart B = x 50.0 / y 702.7 / width 497.3 / height 351.5
Chart C = x 555.3 / y 343.2 / width 994.7 / height 711.0
C:A width ratio = 2.00003
A/B x alignment = PASS
A/B width parity = PASS
C top aligns with A = PASS
C bottom aligns with B = PASS
~~~

Defaults remain A=5M, B=15M, C=1H. Every chart still supports 5M / 15M / 30M / 1H / 4H / 1D.

## Responsive behavior

At width <= 1000px charts return to one vertical column in order A / B / C.
Chromium mobile 390x844 = PASS.

## Validation

~~~text
candidate-workspace.js node --check = PASS
py_compile = PASS
git diff --check = PASS
scoped regression = 77/77 PASS
desktop operator geometry = PASS
mobile vertical geometry = PASS
default 5M/15M/1H = PASS
independent timeframe menu = PASS
~~~

## Authority boundary

~~~text
decision_authority = NONE
execution_effect = NONE
BS_CHANGE = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
ALERT_SEMANTICS_CHANGE = NO
browser Binance connections = 0
~~~

ALERT-3 remains HOLD by operator request.

## Deployment

Production remains on UI Refinement V1 SHA 4ec279660cfb5f07843e7e757dcd8cb72c6736e3 until exact-SHA presentation cutover passes.

### First cutover attempt — rolled back safely

The first exact-SHA cutover of `95c89ca34e4b2a62c7d834d2bc58ffa7f250bd59` reached:

~~~text
STAGE_PARITY = 32/32 PASS
CHART_LAYOUT_STATIC_PREFLIGHT = PASS
READ_ONLY_CHART_LAYOUT_PREFLIGHT = PASS
RELEASE_PARITY = 32/32 PASS
~~~

The first post-restart request to:

~~~text
/api/v2/candidate-workspace/币安人生USDT
~~~

timed out at the 45-second acceptance timeout. Automatic rollback restored:

~~~text
/home/coin_screener_v4_0_0_rc1_1/presentation/releases/4ec279660cfb5f07843e7e757dcd8cb72c6736e3
~~~

No runtime/source corruption occurred.

Exact-SHA isolated cold-start probing then measured:

~~~text
cold candidate workspace call = 28.133s
second call = 0.010s
third call = 0.007s
~~~

A separate cold probe using BTCUSDT first measured:

~~~text
BTCUSDT warm-up = 32.922s
币安人生USDT after warm-up = 0.005s
5M chart = 0.278s
15M chart = 0.265s
1H chart = 0.259s
~~~

Conclusion: the rollback was caused by transient post-restart cold-start/cache latency, not by the chart-layout source.

Cutover V2 keeps the same deploy SHA and adds a post-health backend warm-up:

~~~text
symbol = BTCUSDT
timeout = 120s
attempts = 2
retry delay = 5s
~~~

After warm-up, the original Unicode workspace/alert/chart acceptance remains unchanged.

V2 script:

~~~text
/mnt/spot/ext/tmp/spot_v4_candidate_workspace_chart_layout_cutover_v2_95c89ca3.sh
~~~

ALERT-3 remains HOLD.


## Production closeout

Exact-SHA V2 cutover completed successfully:

~~~text
FINAL_STATUS = PASS_CHART_LAYOUT_V1_EXACT_SHA_CUTOVER
DEPLOY_SHA = 95c89ca34e4b2a62c7d834d2bc58ffa7f250bd59
CURRENT_PRESENTATION = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/95c89ca34e4b2a62c7d834d2bc58ffa7f250bd59
ROLLBACK_TARGET = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/4ec279660cfb5f07843e7e757dcd8cb72c6736e3
RECEIPT = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_CANDIDATE_WORKSPACE_CHART_LAYOUT_V1-95c89ca3-20261002T214436Z/deploy.receipt.txt
~~~

V2 acceptance:

~~~text
STAGE_PARITY = 32/32 PASS
CHART_LAYOUT_STATIC_PREFLIGHT = PASS
READ_ONLY_CHART_LAYOUT_PREFLIGHT = PASS
RELEASE_PARITY = 32/32 PASS

COLD_WARMUP_SYMBOL = BTCUSDT
COLD_WARMUP_TIMEOUT_SECONDS = 120
COLD_WARMUP_ATTEMPTS = 2
COLD_WARMUP_ATTEMPT_1 = PASS elapsed=23.984s
COLD_WARMUP = PASS

CHART_LAYOUT_HTTP_ACCEPTANCE = PASS
DEFAULT_CHARTS_5M_15M_1H = PASS
UNICODE_SYMBOL_PRESERVED = PASS
ALERT1_ALERT2_PRESERVED = PASS
CW6_ROOT_PRESERVED = PASS
CW5_OVERLAYS_PRESERVED = PASS
BROWSER_BINANCE_CONNECTIONS = 0
SEB_WATERMARK_PRESERVED = PASS
~~~

Independent post-deploy Chromium verification against production port 8877:

~~~text
Chart A = x 50.0 / y 343.203125 / width 497.328125 / height 351.5
Chart B = x 50.0 / y 702.703125 / width 497.328125 / height 351.5
Chart C = x 555.328125 / y 343.203125 / width 994.671875 / height 711.0
C:A width ratio = 2.000031417889346
PRODUCTION_RENDERED_GEOMETRY = PASS
~~~

Independent post-deploy HTTP verification also reconfirmed:

~~~text
health = FRESH
Unicode workspace = PASS
5M / 15M / 1H chart endpoints = PASS
decision_authority = NONE
execution_effect = NONE
browser Binance connections = 0
SEB activation watermark = 2026-10-01T23:09:25.097436Z
automatic_promotion = false
READY/PAPER/Telegram/BE/LIVE mutation = false
~~~

ALERT-3 remains HOLD by operator request.
