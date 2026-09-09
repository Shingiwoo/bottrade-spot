# Spot V4 Telegram Monitoring Context V5.1

Date: 2026-09-09
Scope: Telegram presentation only

## Reason for hotfix

A real production notification for COTI/USDT exposed three presentation defects after V5 activation:

1. `Move` reused `last_forward_return_pct`, which could represent a different forward-return basis than the immutable Telegram detection checkpoint. For the observed COTI row, checkpoint `0.0177` to latest `0.01862` is approximately `+5.20%`, while the notification displayed `+1.80%`.
2. Opportunity age used compact `h/j/m` labels where `h` meant hari and could be read as hour.
3. Incomplete/future causal fields could render as `Trigger -: TRIGGER` and could show a trigger timestamp later than the notification snapshot time.

## V5.1 contract

V5.1 remains presentation-only and does not change strategy qualification, READY ownership, risk, entry planning, execution, cohort membership, scheduler policy, or live-order policy.

### Move

`Move` is derived directly from:

`(last_price / checkpoint_price - 1) * 100`

The immutable discovery checkpoint is therefore the only basis for the displayed move from detection.

### Opportunity age

Age is rendered with explicit Indonesian units, for example:

`1 hari 0 jam 45 menit`

### Causal provenance

CHoCH is rendered only when both timeframe and timestamp are present and timestamp is not later than the current snapshot.

BOS is rendered only when both timeframe and timestamp are present and timestamp is not later than the current snapshot.

Entry trigger is rendered only when timeframe, trigger type, and trigger timestamp are all present and trigger timestamp is not later than the current snapshot.

Incomplete or future-dated provenance is suppressed. If no valid causal structure remains, Telegram renders:

`Struktur causal: BELUM TERSEDIA`

The formatter never manufactures missing timeframe, trigger type, or timestamp.

## Version

`PRESENTATION_VERSION=SPOT_V4_TELEGRAM_MONITORING_CONTEXT_V5_1`

The inherited strict firewall remains:

`HM_TELEGRAM_STRICT_SIMPLE_V5_R1`

## Safety invariants

- `STRATEGY_CHANGE=NO`
- `READY_POLICY_CHANGE=NO`
- `COHORT_RESET=NO`
- `LIVE_ORDER_CHANGE=NO`
- `CRON_CHANGE=NO`

## Regression fixture

COTI/USDT production example:

- detection price: `0.0177`
- latest price: `0.01862`
- expected displayed move: `+5.20%`
- detection time: `08-09-2026 19:18 WIB`
- update time: `09-09-2026 20:03 WIB`
- expected age: `1 hari 0 jam 45 menit`
- future/incomplete trigger at `09-09-2026 20:09 WIB`: must not render
