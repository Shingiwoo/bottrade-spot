# TradingView 4in1 HHLL history consistency patch (2026-10-23)

**Status:** R0 / external TradingView reference; not a BOTTRADE-SPOT runtime or decision-owner change. **Pine Editor compile/visual validation not yet verified.**

## Change scope

File: `tradingview/4in1_hhll_p0_v6.pine`. Source inputs were supplied by the operator as `4in1.md` and `HHLL.md`.

- Retain Supertrend, EMA/Cross, Bollinger Bands and four HH/HL/LL/LH visual label toggles.
- Replace conditional `ta.valuewhen()` usages with eight explicitly global, sequential snapshots matching the supplied P0 HHLL reference, preserving original order.
- Call `findprevious()` once on every bar before assigning a–e; match HHLL reference classifier expressions exactly.
- Remove HHLL module's candle recoloring and support/resistance line drawings/settings, as requested. Other modules not changed.
- Do not transfer HHLL forensic log instrumentation, which was bound to an expired historical cutoff and is not required for displaying HHLL labels.

## Verification and caveats

- Static structural checks: PASS (eight `ta.valuewhen()` calls, global `findprevious()`, four HHLL labels, no `barcolor()`, no `line.new()` or S/R inputs).
- Pine Script v6 compilation: **PENDING**, requires TradingView Pine Editor.
- Historical/realtime visual equivalence: **PENDING**, compare same symbol/timeframe/lb/rb.
- Pivot confirmation occurs `rb` bars after the pivot, despite the labels being plotted at `offset=-rb`. Never treat plotted historical location as causal early availability.
- No runtime VPS, strategy, READY, paper, Telegram or live order changed.

Official execution-model rationale: https://www.tradingview.com/pine-script-docs/language/execution-model/

BASE_MAIN_SHA=`b34083ed84032cbff73ef255b4ed8a425fd93b94`
