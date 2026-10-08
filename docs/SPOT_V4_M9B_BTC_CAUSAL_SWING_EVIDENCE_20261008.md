# M9B BTC Causal Swing / BOS-CHoCH Evidence — 8 October 2026

Canonical: SOP-ANALISIS-CRYPTO-v2.1.md and SOP-Weekly-Macro-BTC.md v1.3.

## Read-only causal source model

The existing SOP packet supplies Binance D1, 12H, 8H, 6H, 4H, 1H,
15M and 5M original OHLCV. The new pure causal swing evidence model
re-runs strict fully closed OHLCV source validation and requires
two closed left and two closed right bars before a local HIGH or LOW
pivot can be confirmed. A break requires a later fully closed candle
body to cross the confirmed pivot level. Wick-only excursions have
separate unconfirmed flags. Pivot timestamps, confirmation timestamps,
break-close timestamps, and HH/HL/LH/LL labels are separately retained.

A closed-body break is merely a MECHANICAL evidence event. Genuine
BOS versus CHoCH trend context and entry/retest authorization continue
to require reasoning. No automatic complete status, no trading
permission, no signal, and no FRED/M9E/M9F runtime modifications.

The BTC quality gate recomputes the evidence from the SHA-verified SOP
packet. M9B stores it in btc_technical_geometry.causal_swing_evidence.
The preview includes its source status and timeframe count. Technical
Geometry remains PARTIAL unless separate structural assessment exists.
The complete M9B gate remains WAIT_SOURCE with missing DXY/US2Y/US10Y
and full-week event inventory. Git-first; no service restart, paid
source, timer, baseline, revision, Telegram, Paper, BE, or LIVE mutation.