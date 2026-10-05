# BS Focused Position Intelligence V1 — FPI-3 Position Truth + MFE/MAE

Status: **IMPLEMENTED / PREDEPLOY VALIDATED / NOT WIRED TO PRODUCTION**  
Date: **2026-10-05**  
Change ID: **SPOT_V4_FOCUSED_POSITION_INTELLIGENCE_V1_FPI3**  
Parent: **FPI-2 Evidence Adapter**

## 1. Scope

FPI-3 implements the position-truth calculation layer required by the frozen
Focused Position Intelligence plan.

For each `ACTIVE_MANUAL_POSITION` it derives:

~~~text
current_price
current_return_pct
highest_price_since_entry
lowest_price_since_entry
peak_price
trough_price
mfe_pct
mae_pct
profit_giveback_pp
bars_since_entry
position_age
unrealized_pnl_quote when quantity is available
~~~

The calculation basis is always:

~~~text
ACTUAL MANUAL ENTRY
~~~

Canonical BS/candidate entry values are not accepted as a replacement basis.

## 2. New implementation

~~~text
spot_v4_web/focused_position_truth.py
tests/test_spot_v4_focused_position_truth_v1.py
~~~

FPI-2 is integrated so every evidence packet now embeds the FPI-3 truth
projection under:

~~~text
position_truth
~~~

Fuel-history rows now also preserve:

~~~text
market_price_observed_at
market_price_source_id
position_truth
~~~

This prevents future truth replay from treating packet build-time as the actual
price observation time.

## 3. Model

~~~text
MODEL          = SPOT_V4_FOCUSED_POSITION_TRUTH_V1
SCHEMA_VERSION = 1.0.0
~~~

Truth status:

~~~text
COMPLETE
PARTIAL
NOT_APPLICABLE_WATCH_ONLY
INVALID_POSITION_TRUTH
~~~

No state-engine or recommendation semantics are introduced.

## 4. Formulas

For Spot LONG manual positions:

~~~text
current_return_pct
= (current_price / actual_entry - 1) × 100

mfe_pct
= (highest_price_since_entry / actual_entry - 1) × 100

mae_pct
= (lowest_price_since_entry / actual_entry - 1) × 100

profit_giveback_pp
= mfe_pct - current_return_pct
~~~

The manual entry itself is included in the extrema set.

Consequences:

~~~text
MFE cannot be below 0
MAE cannot be above 0
giveback cannot be negative when current price is fresh
~~~

If quantity is available:

~~~text
unrealized_pnl_quote
= (current_price - actual_entry) × quantity
~~~

If quantity is absent, FPI reports percentage P/L only.

## 5. Current-price safety

`current_return_pct` is emitted only when the FPI-2 market-price envelope is:

~~~text
status = FRESH
price > 0
observed_at >= entry_at
observed_at <= calculation time
~~~

If price is stale or unavailable:

~~~text
current_price          = null
current_return_pct      = null
profit_giveback_pp      = null
unrealized_pnl_quote    = null
truth_status            = PARTIAL
truth_reason            = CURRENT_PRICE_NOT_FRESH
~~~

Historical extrema may still be reported from valid causal history, but FPI-3
does not pretend the current P/L is known.

## 6. Causal candle rule

MFE/MAE must never use market movement that happened before the operator's
manual entry.

Therefore a candle is eligible only when:

~~~text
candle.open_time >= entry_at
candle.open_time <= calculation time
~~~

A candle that opened before the manual entry is excluded entirely even when it
closed after entry.

This is intentionally conservative. It prevents a pre-entry high/low from
inflating MFE/MAE.

Example:

~~~text
manual entry at 01:02
5M candle opens 01:00
→ candle excluded

next 5M candle opens 01:05
→ eligible
→ 01:02–01:05 extrema are unknown
→ coverage marked PARTIAL
~~~

No backward inference is allowed.

## 7. Extrema coverage contract

FPI-3 reports explicit coverage metadata:

~~~text
extrema_coverage.status
extrema_coverage.continuous_interval
extrema_coverage.entry_gap_seconds
extrema_coverage.intervals
extrema_coverage.fuel_samples_used
extrema_coverage.current_price_used
~~~

Allowed status:

~~~text
FULL_FROM_ENTRY
PARTIAL
ENTRY_AND_CURRENT_ONLY
ENTRY_ONLY
UNAVAILABLE
~~~

`FULL_FROM_ENTRY` requires at least one fresh timeframe whose bars:

~~~text
start exactly at entry_at
+
are contiguous
+
cover through calculation time
~~~

The engine checks 5M first, then 15M, then 1H.

A bounded cache, missing bar, non-aligned entry, or stale candle source cannot
be promoted to full coverage.

## 8. Bars since entry

FPI-3 records observed causal bars separately by timeframe:

~~~text
bars_since_entry = {
  5m,
  15m,
  1h
}
~~~

This is evidence coverage, not a Lane inference and not a trading rule.

## 9. Peak/trough time precision

OHLC candles reveal the high/low price of a time window but not the exact
instant inside the candle when the high/low occurred.

Therefore FPI-3 does not fabricate an exact `peak_at` / `trough_at` when an
extremum comes from candle OHLC.

Instead the source records:

~~~text
kind
interval
window_open_at
window_close_at
exact_event_time = false
~~~

For exact point observations such as fresh current price or a fresh stored
market-price sample:

~~~text
observed_at
exact_event_time = true
~~~

This preserves causal provenance without false timestamp precision.

## 10. Compact fuel history

Fresh historical market-price samples may contribute to extrema when:

~~~text
source_status.market_price = FRESH
+
price observation time >= entry_at
+
price observation time <= calculation time
~~~

Stale historical samples are ignored for extrema.

FPI-3 uses the dedicated:

~~~text
market_price_observed_at
~~~

when present.

Older rows lacking that field fall back to their row observation timestamp, but
only when the historical row says the market price was FRESH.

## 11. WATCH_ONLY

`WATCH_ONLY` has no trade basis.

Therefore:

~~~text
truth_status = NOT_APPLICABLE_WATCH_ONLY

current_return_pct = null
mfe_pct            = null
mae_pct            = null
giveback            = null
~~~

FPI must not invent an entry for a watch-only symbol.

## 12. Invalid truth

FPI-3 fails closed when:

~~~text
actual_entry invalid
entry_at invalid
entry_at is in the future
position type unsupported
~~~

No canonical BS entry is substituted.

## 13. Canonical boundary

Every FPI-3 result declares:

~~~text
entry_basis          = ACTUAL_MANUAL_ENTRY
canonical_entry_used = false
decision_authority   = NONE_CANONICAL
execution_effect     = NONE
~~~

FPI-3 does not mutate:

~~~text
Discovery
Opportunity
Market Context
Lane
Strategy
Profile
Entry
Qualification
Target/Exit
Canonical READY
PAPER
Canonical Telegram
BE
LIVE orders
~~~

## 14. Validation

Focused FPI-1/FPI-2/FPI-3 validation:

~~~text
59/59 PASS
2 known stale asset-version assertions deselected
python compile = PASS
~~~

Coverage includes:

~~~text
current return exact formula
MFE exact formula
MAE exact formula
giveback exact formula
quantity P/L
position age
bars since entry
full coverage detection
entry-gap partial coverage
pre-entry candle exclusion
stale price fail-closed
fresh fuel sample contribution
stale fuel sample rejection
WATCH_ONLY no-trade metrics
future entry fail-closed
manual entry cannot be replaced by other entry-like fields
discontinuous candles cannot claim full coverage
FPI-3 embedded into FPI-2 packet
~~~

## 15. Production-shaped live dry-run

A read-only dry-run used current production BS sources and the existing backend
price/kline caches for `CHIPUSDT`.

The test position was ephemeral and was not written to the focused registry.

Observed sample:

~~~text
manual entry        = 0.04993
entry_at            = 2026-10-05T01:55:00Z
current price       = 0.04968
current return      ≈ -0.500701%
peak                = 0.05019
trough              = 0.04968
MFE                 ≈ +0.520729%
MAE                 ≈ -0.500701%
giveback            ≈ 1.021430 pp
bars                = 5M:7 / 15M:2 / 1H:1
coverage            = FULL_FROM_ENTRY
continuous interval = 5M
entry basis         = ACTUAL_MANUAL_ENTRY
canonical entry used= false
recommendation      = null
~~~

Packet quality remained `DATA_PARTIAL` because optional evidence such as the
disabled MI live provider was unavailable. Position truth itself was
`COMPLETE` because the current price and the continuous 5M path from entry
were fresh.

All mutation flags remained false.

## 16. Runtime boundary

FPI-3 is reviewed source only at this phase.

~~~text
PRODUCTION_RUNTIME_CHANGE = NO
WEB_API_ROUTE_CHANGE       = NO
UI_CHANGE                  = NO
NEW_SERVICE                = NO
NEW_TIMER                  = NO
MI_SERVICE_CHANGE          = NO
READY_MUTATION             = NO
PAPER_MUTATION             = NO
CANONICAL_TELEGRAM_MUTATION= NO
BE_MUTATION                = NO
LIVE_ORDER_CHANGE          = NO
~~~

Next phase: **FPI-4 State Engine SHADOW**.
