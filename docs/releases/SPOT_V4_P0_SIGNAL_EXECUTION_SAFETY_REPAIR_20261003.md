# Spot V4 P0 Signal Execution Safety Repair — 2026-10-03

Status: **EMERGENCY P0 / DEPLOY CANDIDATE**

## Incident

Signal Dev PAPER admitted immutable Canonical READY plans whose target geometry
had become stale at the current actionable price. The same stale plan was then
rendered to Telegram and later scored by Signal Performance using absolute
target touches.

Confirmed forward examples on 2026-10-03 WIB included:

- APEUSDT `BS#900000768`: entry ref 0.1642, paper fill 0.1701, TP1 0.1708.
  Remaining edge from fill was about +0.41% and effective RR about 0.08R.
- ACHUSDT `BS#900000770`: Telegram was sent on 2026-10-03 10:54 WIB while
  the rendered `Waktu` came from the old plan decision
  2026-10-02 03:55 WIB. Paper fill 0.00646 equalled old TP1 0.00646.
- BIGTIMEUSDT `BS#900000769`: plan decision predated admission by about
  113.6 hours and only about +1.15% remained to TP1 from paper fill.

The existing consumed-plan requalification observer had already identified the
class of stale/consumed plan, but remained research-only and did not mutate
admission.

## Root cause

The production boundary validated freshness of the current FAST/Sonar episode
but did not revalidate the immutable plan's economic geometry against the
current execution price. The paper fill lifecycle then accepted the first
forward 1m open and target settlement credited an absolute target touch.

Telegram rendered `decision_at` as `Waktu`, even when the public Signal Dev
message was sent much later. Signal Performance mixed immutable plan
`return_pct/rr` with fill-based MFE/MAE.

## P0 repair contract

The immutable BS plan is not rewritten.

Before a new Signal Dev position is admitted and published:

```text
fresh Binance Spot ticker lastPrice
+ immutable entry reference
+ immutable structural invalidation
+ immutable TP1
        |
        v
PAPER EXECUTION GEOMETRY GATE

require:
  remaining TP1 edge >= 4%
  effective RR to TP1 >= 2R
  current price > invalidation
  current price < TP1

otherwise:
  NO PAPER ADMISSION
  NO NEW SIGNAL DEV TELEGRAM
  reason persisted in execution_geometry_gate.jsonl
```

The first forward 1m fill is revalidated a second time. If the price moved far
enough after admission to break the same contract, the lifecycle becomes
`EXECUTION_REJECTED / CLOSED_EXECUTION_REJECTED` with no paper fill.

This implements the existing canonical target integrity rule that a successor
or current executable entry cannot reuse a stale target and that TP1 must remain
at least max(4%, 2R) from the qualified execution geometry.

## Telegram semantics

Signal Dev presentation now distinguishes:

- `Waktu sinyal` = PAPER admission/actionable time;
- `Plan dibuat` = immutable canonical decision time;
- `Entry plan` = immutable plan entry reference;
- `Harga saat sinyal` or `Paper fill` = current execution price;
- effective edge and effective RR are shown from current/fill geometry.

A fill-time execution rejection edits the existing Signal Dev message to a
cancelled/no-fill state.

## Signal Performance semantics

The web read model keeps immutable plan values for provenance, and additionally
derives fill-based target metrics:

- `execution_return_pct`;
- `execution_rr`;
- `execution_tp1_qualified`;
- `execution_tp1_hit`.

TP1 performance rates and TP filters use `execution_tp1_hit`, not an absolute
plan target touch alone. Target detail displays fill-based return/RR after a
paper fill. Raw `highest_tp_hit` remains visible as plan/market observation.

## External source check

Binance Spot Developer documentation was rechecked on 2026-10-03. Current order
state exposes executed quantity and cumulative quote execution separately from
the original order request, reinforcing the project boundary that execution
economics must be measured from actual execution rather than a stale reference:
https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/ws-api/account

## Safety boundary

```text
CANONICAL BS PLAN MUTATION = NO
READY MUTATION             = NO
BE MUTATION                = NO
LIVE ORDER CHANGE          = NO
PAPER ADMISSION CHANGE     = YES — fail closed on stale geometry
PAPER FILL CHANGE          = YES — second execution-geometry guard
TELEGRAM PRESENTATION      = YES — actionable time/execution semantics
PERFORMANCE READ MODEL     = YES — fill-based TP economics
```

## Deployment acceptance

Require before/after cutover:

1. exact Git SHA deployment;
2. Python syntax validation for all changed Python files;
3. execution-geometry smoke: APE fixture rejected at 0.1701;
4. live read-only replay of current persisted signals shows APE/ACH/BIGTIME
   would fail the new geometry gate;
5. runtime blob SHA256 parity with merged Git;
6. next natural Signal Dev cycle has zero lifecycle errors;
7. new stale/consumed plans are rejected before Telegram/public ID allocation;
8. documentation and deployment receipt committed to Git.

## Production core deployment closeout — 2026-10-03

PR #708 merged as `0df1153fd3c51b9a7ed72e059ba047eb636b10f3` and the two Signal Dev core runtime files were deployed from that exact SHA. Runtime SHA256 parity and Python compile passed. Focused Signal Dev regression passed 20/20; the APE geometry smoke and fill-based performance metric smoke also passed.

First natural cycle after cutover evaluated at `2026-10-03T04:41:48.612731Z` with `PASS_WITH_BLOCKED_ROWS`, `lifecycle_error_count=0`, and the new `execution_geometry_gate` present with `minimum_tp1_edge_pct=4.0`, `minimum_tp1_rr=2.0`, and price source `BINANCE_SPOT_TICKER_ASK_PRICE_FALLBACK_LAST_PRICE`.

Active Telegram messages were refreshed to `CANONICAL_BS_SIGNAL_DEV_BF_HTML_V2`. `BS#900000770` retained message id `19363` and was edited at `2026-10-03T04:41:52.676548Z`.

Deployment receipt: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/P0_SIGNAL_EXECUTION_SAFETY_0df1153f_20261003T044104Z/deploy.receipt.txt`.

The web read-model files require the existing privileged FastAPI service restart before Python backend changes become active. No root action was executed through SentinelX. The JS closeout patch keeps the static surface backward-compatible while that restart is pending.

## Web restart acceptance — 2026-10-03

Operator restarted `fresh-rotation-web.service` at 2026-10-03 06:52:16 CEST. Post-restart verification returned `SERVICE_ACTIVE=active` and `/api/v2/performance` served `SPOT_V4_WEB_PERFORMANCE_READ_MODEL_V2@2.0.0` from the updated backend.

Observed production semantics after restart:

```text
APEUSDT BS#900000768
  plan entry                    = 0.1642
  paper fill                    = 0.1701
  TP1                           = 0.1708
  effective TP1 return          = +0.4115226337%
  effective TP1 RR              = 0.0786516854R
  execution_tp1_qualified       = false
  execution_tp1_hit             = false
  raw plan highest_tp_hit       = 1

ACHUSDT BS#900000770
  plan entry                    = 0.00614
  paper fill                    = 0.00646
  TP1                           = 0.00646
  effective TP1 return          = 0.0%
  effective TP1 RR              = 0.0R
  execution_tp1_qualified       = false
  execution_tp1_hit             = false
```

This proves the web KPI no longer counts those stale-plan target touches as valid execution TP1 wins. The `/performance` page now serves `performance.js?v=10b5`, and the active JS contains fill-based `execution_return_pct` / `execution_rr` rendering with legacy-read-model compatibility.

Residual observation: `BS#900000769` / BIGTIMEUSDT is still present in the canonical Signal Dev PAPER store and Telegram registry, but is not projected into the current `/api/v2/performance` history rows. Its persisted fill is `0.00959` against TP1 `0.00970`, so its remaining TP1 edge was only about +1.15%; this is also below the new 4% execution minimum. This is a separate history-projection completeness issue, not a failure of the P0 admission guard, and remains to be audited independently.
