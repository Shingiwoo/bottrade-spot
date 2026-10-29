
## OWNER ADDENDUM — FORECAST-FIRST DAN PREDIKSI ARAH (29 Oktober 2026)

**Normative:** Library `SOP-Weekly-Macro-BTC-v1.4.md`, addendum 29 Oktober 2026, dan `AGENTS.md` berlaku untuk modul existing M1–M9 / M27 / M37. Dokumen plan lama yang menyebut `M1–M8 DONE` adalah status kapabilitas kode pada tanggalnya, **bukan bukti weekly forecast lengkap telah diterbitkan**. Tidak mengganti arsitektur, tidak membuat source/timer baru.

### Kewajiban sebelum rilis (M9A/B/C/D → M1)
- **Deadline target:** source preflight Minggu 17.00 WIB; reasoning sejak 19.00; target publikasi 19.00–22.00; retry terakhir 23.30. Emergency Senin 05.30 adalah **LATE**, bukan sukses Minggu. Jika gate gagal, tandai `PARTIAL`/`WAIT_SOURCE`/`FAIL_CLOSED`; tidak boleh menyatakan prediksi mingguan lengkap.
- **M9B** kumpulkan event schedule berikutnya, previous original/revised, consensus beserta sumber dan `as_of`, sejarah, clusters, kondisi BTC, DXY/yields, liquidity, flow, weekend/global catalysts beserta completeness/freshness.
- **M9C** hasilkan prediksi **arah setiap high-impact indicator NAIK / TURUN / STABIL terhadap previous**, **arah surprise** DI_ATAS / DI_BAWAH / DEKAT consensus secara terpisah, **kisaran low–high dengan unit/confidence dan alasan**. Jika arah tidak dapat dipertanggungjawabkan, status `ARAH_BELUM_TERKONFIRMASI` menjadi blocker forecast, bukan diam-diam diganti `STABIL`.
- **BTC weekly path** wajib menyebut bias arah **BASE NAIK/TURUN/SIDEWAYS**, skenario BULL/BEAR bersyarat, path harian berurutan, confirmation US2Y/US10Y/DXY/technical close-retest/flow, path switch, invalidation, area target dan % dari harga referensi.
- **M1/M9D** validasi dan publish hash-verified immutable baseline **sebelum T0**. `PUBLISHED` atau kalender lengkap tanpa arah forecast tidak berarti weekly prediction lengkap. `forecast_generated_before_release=true` dengan 0 row tidak dapat diterima sebagai klaim sukses prediksi.

### Tabel pre-release → post-release wajib di M37
| Previous (original/revised) | Consensus referensi, source/as-of | Prediksi **ARAH + kisaran/unit/confidence** | Official actual + source | Evaluasi **arah + kisaran** |
| --- | --- | --- | --- | --- |
| 40 | 39, verified before T0 | **TURUN**, 33–38 poin, MEDIUM | 35 poin official verified | **SESUAI** arah & kisaran |
| — | UNVERIFIED | ARAH & RANGE BELUM TERSEDIA | actual resmi tersedia | **BELUM BISA DINILAI** |

**Tabel hanya ilustrasi dan angkanya bukan data pasar.** Tampilkan release WIB, indikator, status revisi, surprise, dan penjelasan confirmation BTC. Consensus adalah baseline ekspektasi publik, bukan forecast model. Range saja tidak memenuhi kriteria prediksi. Makro NAIK tidak berarti BTC harus NAIK.

### Verification dan integrity
- Setelah T0, **M2 official** hanya dari publisher yang diverifikasi. Hitung akurasi arah terhadap previous yang dibekukan dan akurasi range terhadap actual secara **terpisah**, beserta surprise vs point-in-time consensus. Jangan beri `SESUAI` hanya dari range tanpa prediksi arah sah.
- **M3** ukur transmisi DXY/yields/flow, BTC closed-bar reaction dan timing; **M7** KEEP/MINOR_REVISE/REBASE/FAILED berdasarkan evidence baru, tidak mengubah frozen forecast; **M8** audit terpisah DATA DIRECTION, RANGE, SURPRISE, TRANSMISSION, BTC DIRECTION/TIMING/MAGNITUDE.
- **No hindsight:** actual yang terbit setelah baseline kosong tidak boleh digunakan untuk mengisi forecast W41–W44. Revisi ke depan harus immutable, diberi timestamp dan tidak mengklaim dibuat sebelum rilis lama.
- **Precedence:** SOP owner + `AGENTS.md` → canonical contract → exact runtime → documented plans. M2 coverage adalah pekerjaan bawahan forecast-first; `M9E PASS` saja tidak boleh menandai M9 weekly COMPLETE.
- **Status W44 yang diaudit:** baseline Senin 26 Oktober 03.43 WIB, `forecast_actual_ranges=[]`, tidak ada reasoning M9C W44; actual M2 bisa masuk namun score forecast `BELUM BISA DINILAI`. Ini **catatan kegagalan** untuk pemulihan proses minggu berikutnya; dokumentasi ini bukan perbaikan fungsi runtime.

---

# Spot V4 — Weekly Macro BTC → Unified BS Macro Context V1

Status: **IMPLEMENTATION-READY PLAN / DOCUMENTATION ONLY / NO RUNTIME CHANGE**

Date: **2026-10-03**

Repository: `Shingiwoo/bottrade-spot`

Canonical methodology source:

- `SOP-Weekly-Macro-BTC.md` **V1.1 / CANONICAL / LATEST / WEEKLY MACRO LAYER**
- `SOP-ANALISIS-CRYPTO-v2.1.md`
- `docs/canonical/SYSTEM_CONTRACT.md`
- `docs/canonical/PRIMARY_SYSTEM_OBJECTIVE_V1.md`
- `docs/canonical/CHANGE_CONTROL.md`
- `docs/plans/SPOT_V4_FOUR_CANDIDATE_FUNNEL_RECONCILIATION_ALERT_V1_20261003.md`

This document translates the complete Weekly Macro BTC V1.1 methodology into an implementation plan for the current Unified BS architecture. It does **not** replace or reinterpret the SOP.

---

# 1. Primary objective

Weekly Macro BTC becomes a first-class **upstream macro evidence layer** for Unified BS Market Context.

It must help BS understand:

```text
WHAT IS THE WEEKLY MACRO BACKDROP?
WHAT HIGH-IMPACT EVENT IS NEXT?
WHAT WAS EXPECTED BEFORE THE RELEASE?
WHAT ACTUALLY RELEASED?
WAS THE SURPRISE MATERIAL?
HOW DID RATES / DXY / OIL TRANSMIT IT?
WAS THE EVENT ALREADY PRICED?
DID BTC ACCEPT / FADE / ABSORB THE CATALYST?
WHERE IS BTC RELATIVE TO ITS TECHNICAL PATH SWITCH?
DOES THE CURRENT EVENT ENVIRONMENT CHANGE THE QUALITY OF THE TRADE WINDOW?
```

It must **not** answer by itself:

```text
BUY ALTCOIN
SELL ALTCOIN
CANONICAL READY
EXECUTE ORDER
```

Final authority remains:

```text
MACRO EVIDENCE
        ↓
UNIFIED BS MARKET CONTEXT
        ↓
BS causal structure / lane / strategy / profile / entry / qualification
        ↓
CANONICAL READY
        ↓
immutable BS plan
        ↓
BE execution
```

---

# 2. Non-negotiable SOP principle

The canonical Weekly Macro principle is preserved exactly:

```text
Weekly macro forecast
= probabilistic scenario map
!= deterministic prediction

Macro
= pressure / catalyst

Technical
= reaction location

Flow
= follow-through

Market reaction
= keep / revise / rebase / fail the thesis
```

Hard integration rule:

```text
MACRO CANNOT TURN A TECHNICAL FAIL INTO BUY.
```

A strong altcoin may continue to qualify while weekly BTC macro is mixed if its causal BS evidence remains strong. Macro context may describe risk and expected environment, but V1 does not override BS entry authority.

---

# 3. Architecture — three distinct macro layers

Do not collapse weekly planning, live event updates, and current context into one mutable object.

```text
LAYER 1 — MACRO_BASELINE
weekly reasoning / scenario map
frozen after publication

        +

LAYER 2 — MACRO_EVENT_STATE
official actual / revision
surprise
pre-pricing
rates/DXY/oil transmission
BTC reaction snapshots
changes through the week

        ↓

LAYER 3 — CURRENT_MACRO_CONTEXT
causal merge of:
frozen baseline
+ latest event state
+ latest transmission
+ latest BTC reaction
+ current revision state

        ↓

SPOT_V4_UNIFIED_MARKET_CONTEXT_V1
        ↓
Unified BS
```

Proposed models:

```text
SPOT_V4_MACRO_BASELINE_V1
SPOT_V4_MACRO_EVENT_STATE_V1
SPOT_V4_MACRO_CONTEXT_V1
SPOT_V4_MACRO_REVISION_V1
SPOT_V4_MACRO_ACCURACY_AUDIT_V1
```

---

# 4. Critical naming / legacy collision rule

A legacy runtime artifact already exists:

```text
MODEL = SPOT_V4_MACRO_CONTEXT_SHADOW_V1
script = app/scripts/spot_v4_macro_context_shadow_v1.py
legacy state root = research/spot_v4_macro_context_v1
```

VPS audit on 2026-10-03 shows:

```text
spot-v4-macro-context-shadow-v1.timer   = disabled / inactive
spot-v4-macro-context-shadow-v1.service = disabled / inactive
```

That legacy model is **not Weekly Macro BTC**. It was forward-only BTC/USDT.D/RS telemetry for historical early-entry detections.

Important current dependency:

```text
research/spot_v4_macro_context_v1/usdt_d_history.jsonl
```

is still refreshed by the active Unified Market Context owner.

Therefore:

```text
DO NOT revive legacy macro shadow.
DO NOT delete its historical evidence.
DO NOT overwrite research/spot_v4_macro_context_v1.
DO NOT relocate current USDT.D history in this project without a separate migration.
```

New runtime namespace:

```text
research/spot_v4_weekly_macro_context_v1/
```

New model may still be named:

```text
SPOT_V4_MACRO_CONTEXT_V1
```

but documentation and code must explicitly state:

```text
SPOT_V4_MACRO_CONTEXT_V1
!=
SPOT_V4_MACRO_CONTEXT_SHADOW_V1
```

---

# 5. Current Unified Market Context compatibility

Current source contract:

```text
MODEL          = SPOT_V4_UNIFIED_MARKET_CONTEXT_V1
SCHEMA_VERSION = 1.4.0

decision_authority = NONE
execution_effect   = NONE
```

Current required completeness:

```text
BTC
COIN_CLOSED_BAR
RELATIVE_STRENGTH
```

USDT.D is currently telemetry-only under:

```text
NOT_APPLIED_TELEMETRY_ONLY_V1
```

Macro V1 follows the same additive safety principle.

Initial integration:

```text
macro context fresh
→ attach evidence

macro context stale / unavailable
→ mark MACRO_DEGRADED / MACRO_UNAVAILABLE
→ DO NOT set otherwise valid market_context to incomplete
```

Target additive Unified Market Context schema after implementation:

```text
1.4.0 → 1.5.0
```

subject to implementation review.

No existing BTC/coin/RS completeness rule is relaxed.

---

# 6. Weekly source hierarchy — preserve SOP V1.1

Source priority:

## 6.1 Official actual macro

Prefer official publisher for actual/revision:

```text
BLS
BEA
Census Bureau
Federal Reserve / official Fed releases
U.S. Treasury
Department of Labor
other official publisher appropriate to the indicator
```

Official actual has authority over calendar-site actual.

## 6.2 Consensus / market expectation

Use a verified public economic-calendar source for:

```text
scheduled release
consensus
market expectation
importance
```

Consensus is not an official actual.

Every consensus value must retain provider provenance.

## 6.3 Crypto / BTC

Reuse existing Binance public data where possible:

```text
Spot
USD-M Futures
BTC / ETH / ETHBTC
spot volume
futures klines
OI
funding
taker buy/sell
global long/short
top-trader ratios
positioning
```

Existing repo already implements many of these endpoints in:

```text
scripts/spot_v4_sop_analysis_data_packet_v2.py
scripts/spot_v4_major_mover_context_v1.py
```

Macro implementation must reuse existing fetch/parsing utilities or bounded shared cache before creating duplicate network calls.

## 6.4 Rates / dollar / risk

Required when available:

```text
DXY
US2Y
US10Y
2s10s
VIX
S&P 500 / Nasdaq context
oil / Brent / WTI when relevant
```

## 6.5 Liquidity

When available:

```text
US M2
Fed balance sheet
RRP
TGA
stablecoin supply as supplemental crypto-liquidity evidence
```

## 6.6 Institutional

When relevant and verifiable:

```text
BTC ETF net flow
institutional spot-flow evidence
```

## 6.7 Unified BS / VPS

Unified BS/VPS is supplemental context for Weekly Macro construction. It does not become the source of official macro actual.

---

# 7. Verified API / source implementation notes

Before this plan was written, current documentation was rechecked.

Relevant public interfaces include:

```text
BLS Public Data API
https://www.bls.gov/developers/

BEA API
https://apps.bea.gov/api/

FRED API / release observations / vintage support
https://fred.stlouisfed.org/docs/api/fred/

Binance Developer Documentation
https://developers.binance.com/
```

Implementation must recheck the exact official endpoint before coding each adapter.

Do not assume that every official publisher exposes the same API semantics.

For providers without a stable documented API:

```text
source adapter must be explicit
parser must be tested against current source
rate/usage terms must be respected
failure → WAIT_OFFICIAL / UNAVAILABLE
not fabricated fallback
```

Secrets/API keys:

```text
must be environment/config secrets
must never be committed
must never be exposed to Web UI
```

---

# 8. Time handling — WIB operational, UTC causal storage

The SOP requires all operator times in WIB.

Implementation must also remain robust to U.S. daylight-saving shifts.

Store:

```text
source_scheduled_at
source_timezone
scheduled_at_utc
scheduled_at_wib
display_timezone = Asia/Jakarta
```

Never hardcode assumptions such as:

```text
NFP is always 19:30 WIB
CPI is always 19:30 WIB
```

because U.S. DST changes the WIB conversion.

The source timestamp is parsed first, converted to UTC, then rendered in WIB.

All causal joins use UTC timestamps.

All operator display uses WIB.

---

# 9. Layer A — frozen MACRO_BASELINE

Baseline is created once per weekly cycle, normally Saturday/Sunday.

Minimum identity:

```text
schema = SPOT_V4_MACRO_BASELINE_V1
schema_version
baseline_id
week_id
generated_at
generated_at_wib
valid_from
valid_until
sop_version = SOP_WEEKLY_MACRO_BTC_V1_1
content_hash
parent_revision_id = null
status = FROZEN
```

Minimum baseline content:

```text
weekly_regime
macro_cluster_state
macro_consistency
financial_conditions
liquidity_regime
macro_confidence

btc_current_state
btc_base_path
btc_bull_path
btc_bear_path
btc_bull_switch
btc_bear_switch
major_support
major_resistance

scheduled_events[]
event_clusters[]

daily_paths:
  SUN_NIGHT_TO_MON
  MON_TO_TUE
  TUE_TO_WED
  WED_TO_THU
  THU_TO_FRI
  FRI_TO_WEEKEND

main_high_risk_windows_wib
forecast_actual_ranges
surprise_scenarios
priced_in_risk
invalidation
source_manifest
completeness
```

Baseline is immutable after activation.

Forbidden:

```text
edit Sunday baseline on Tuesday so that it looks correct in hindsight
replace predicted range with actual
replace original path with realized path
```

---

# 10. Weekly data packet — full SOP V1.1 contract

Canonical packet version:

```text
packet_version = WEEKLY_MACRO_BTC_PACKET_V1_1
schema_version = 1.1.0
packet_class   = BTC_WEEKLY_MACRO_PATH_PACKET
```

All required sections must be represented:

```text
1.  current_btc_state
2.  weekly_calendar
3.  historical_macro_series
4.  macro_cluster_state
5.  forecast_actual_ranges
6.  surprise_scenarios
7.  rates_dxy_transmission
8.  liquidity_state
9.  institutional_flow
10. btc_technical_geometry
11. btc_derivatives_flow
12. priced_in_state
13. absorption_state
14. daily_paths
15. weekly_path
16. path_switch_levels
17. invalidation
18. completeness
19. event_clusters
20. pre_event_pricing
21. reaction_timing
22. reaction_snapshots
23. geopolitical_energy_override
24. catalyst_acceptance_state
25. transmission_conflict_state
26. rebase_reason
```

Data-status enum:

```text
COMPLETE
PARTIAL
UNAVAILABLE
WAIT_OFFICIAL
REQUIRES_EXTERNAL_VERIFICATION
```

Packet presents evidence.

Weekly roadmap remains reasoning output.

---

# 11. Current BTC / crypto state requirements

Weekly baseline packet must include, subject to source availability:

```text
BTCUSDT price

BTC timeframes:
D1
12H
8H
6H
4H
1H
15M
5M

indicators:
EMA13
EMA21
EMA50
RSI14
ATR

structure:
HH
HL
LH
LL
BOS
CHoCH

location:
major support / demand
major resistance / supply
24H high-low
7D high-low
30D high-low

cross-market:
ETHUSDT
ETHBTC
BTC.D
USDT.D
broad alt breadth
```

Timeframe interpretation:

```text
D1 / 12H / 8H / 6H / 4H
= weekly context + major supply/demand

1H
= setup / reaction authority

15M
= reaction structure

5M
= precision
!= weekly-direction authority
```

---

# 12. Weekly macro calendar requirements

At minimum consider these event families:

```text
Fed / FOMC / Powell / Fed speakers
CPI / PPI / PCE
NFP / unemployment / ADP / JOLTS / claims
PMI / ISM
retail sales / consumer confidence / sentiment
GDP
durable goods / factory orders
housing starts / permits / sales
Treasury auctions when relevant
M2 / Fed balance sheet / RRP / TGA when materially changing
geopolitics / tariff / energy events material to USD/inflation/risk assets
```

Every scheduled event stores:

```text
event_id
event_name
event_category
importance
source_schedule
source_consensus
release_time_wib
scheduled_at_utc
previous_original
previous_revised
consensus
consensus_as_of
verification_status
```

Hard rules:

```text
forecast != actual
unknown actual = WAIT_OFFICIAL / UNAVAILABLE
unverified schedule is not asserted as fact
previous revision is preserved
```

---

# 13. Calendar completeness and event clusters

Calendar errors can be more damaging than directional errors.

Before baseline activation:

```text
calendar completeness must be reviewed by release time / cluster
```

High-impact events close together must be represented as a cluster, not treated as independent narratives.

Cluster fields:

```text
event_cluster_id
cluster_start_wib
cluster_end_wib
cluster_components[]
cluster_primary_driver
cluster_conflict_risk
cluster_importance
```

If components conflict:

```text
cluster_state = MIXED / WHIPSAW_RISK
```

Baseline activation states:

```text
CALENDAR_VERIFIED
CALENDAR_PARTIAL
CALENDAR_UNVERIFIED
```

A baseline may not claim full completeness if high-impact cluster verification is incomplete.

---

# 14. Historical macro-series requirements

For each major event/cluster, retrieve ideally 12–36 months or enough to represent the current regime.

Required analysis fields:

```text
historical_window
trend
slope
acceleration / deceleration
seasonality if visible
last_outlier
revision_tendency
related_cluster_evidence
```

Historical data helps estimate the release.

It must not be used to label an unpublished actual.

---

# 15. Macro cluster model

Required macro clusters:

```text
LABOR_DEMAND
LABOR_STRESS
CONSUMER
MANUFACTURING
HOUSING
INFLATION
GROWTH
LIQUIDITY
FINANCIAL_CONDITIONS
```

Each cluster:

```text
IMPROVING
WEAKENING
MIXED
TRANSITION
UNAVAILABLE
```

Overall consistency:

```text
HIGH
MEDIUM
LOW
```

Meaning:

```text
HIGH   = major clusters tell a coherent story
MEDIUM = some conflicts but dominant theme remains readable
LOW    = conflicting evidence; weekly directional confidence decreases
```

---

# 16. Forecast actual / manual nowcasting

For each high-impact event, preserve:

```text
previous_original
previous_revised
consensus
historical_trend
recent_momentum
related_cluster_evidence
predicted_actual_range
predicted_surprise_direction
forecast_confidence
forecast_generated_at
```

Surprise bands are indicator-specific.

Allowed abstract classes:

```text
DOVISH_OR_BTC_FRIENDLY_SURPRISE
NEAR_CONSENSUS_OR_PRICED_IN
HAWKISH_OR_BTC_UNFRIENDLY_SURPRISE
```

Do not encode those labels as universal numeric direction for every indicator.

---

# 17. Transmission model V1.1

Required conceptual chain:

```text
MACRO ACTUAL / SURPRISE
        ↓
GROWTH + INFLATION IMPLICATION
        ↓
FED EXPECTATION
        ↓
US2Y / US10Y
        ↓
DXY
        ↓
GEOPOLITICAL / ENERGY OVERRIDE
        ↓
ETF / INSTITUTIONAL / EQUITY RISK FLOW
        ↓
BTC TECHNICAL LOCATION
        ↓
BTC SPOT + DERIVATIVES FLOW
        ↓
ACCEPT / FADE / ABSORB
```

Actual alone has no final BTC-direction authority.

---

# 18. Soft-data interpretation matrix

Forbidden simplification:

```text
weak growth / weak labor
= automatically bullish BTC
```

Required contextual classes:

```text
HEALTHY_COOLING
GROWTH_SCARE
STAGFLATION_RISK
GOLDILOCKS
```

Interpretation must consider:

```text
growth/labor magnitude
inflation
US2Y/US10Y
DXY
oil
equity risk
BTC reaction
```

---

# 19. Geopolitical / energy override

When relevant:

```text
Brent / WTI
oil intraday / 1D
energy inflation implication
US10Y
DXY
equity risk
BTC flow
```

Headline alone is not authority.

Required principle:

```text
geopolitical headline
→ seek transmission confirmation
→ do not infer BTC direction directly
```

---

# 20. Liquidity horizon separation

Do not mix three different horizons:

```text
INTRADAY CATALYST
= release / Fed headline

WEEKLY FINANCIAL CONDITIONS
= DXY / yields / VIX / ETF / positioning

STRUCTURAL LIQUIDITY
= M2 / Fed balance sheet / RRP / TGA
```

Hard rule:

```text
structural liquidity
!= single-candle trigger
```

---

# 21. BTC spot / derivatives flow

Required when available:

```text
spot volume / RVOL
futures OI 1H / 8H / 24H
funding
taker buy/sell
global long/short
top trader account ratio
top trader position ratio
liquidation / squeeze context
ETF net flow when relevant
```

Current repo already retrieves a large portion of this evidence.

Implementation should consolidate/reuse rather than create another full BTC collector.

---

# 22. Technical geometry of macro reaction

For each major event:

```text
support_before_event
resistance_before_event
bull_trigger
bear_trigger
reclaim_level
breakdown_level
upside_target_1
upside_target_2
upside_target_3
downside_target_1
downside_target_2
downside_target_3
invalidation
```

Each important path-switch level also needs:

```text
level
wick_status
15m_close_status
1h_close_status
4h_close_status
reclaim_status
follow_through_status
```

Hard rule:

```text
wick beyond level
!= accepted breakout/breakdown

15M/1H close + follow-through
= intraday acceptance evidence

4H acceptance
= weekly-path/regime confirmation
```

---

# 23. Daily path model

Every day is conditional, not one deterministic arrow.

Per day:

```text
STARTING BTC STATE
KEY SUPPORT
KEY RESISTANCE

BASE CASE
BULL BTC CASE
BEAR BTC CASE

PATH SWITCH LEVEL
CONFIDENCE
```

Each scenario includes:

```text
macro trigger
DXY/yield expectation
BTC path
target
invalidation
```

---

# 24. Sequential state transition

Weekly roadmap is a state machine.

```text
STATE_t
+ actual macro event
+ market reaction
+ technical close
+ flow
= STATE_t+1
```

The next day starts from the realized prior state.

It must never restart from Sunday assumptions after market state has changed.

---

# 25. Weekly roadmap

Minimum output:

```text
CURRENT STATE:
BTC
DXY
US2Y
US10Y
BTC.D
USDT.D
liquidity regime

SUN NIGHT → MON
MON → TUE
TUE → WED
WED → THU
THU → FRI
FRI → WEEKEND

WEEKLY BASE PATH
WEEKLY BULL ALTERNATIVE
WEEKLY BEAR ALTERNATIVE

KEY WEEKLY BULL SWITCH
KEY WEEKLY BEAR SWITCH
MAJOR SUPPORT
MAJOR RESISTANCE
MAIN HIGH-RISK WINDOWS WIB
```

The path is sequential, for example:

```text
range
→ breakout attempt
→ event volatility
→ pullback
→ reclaim
```

not only:

```text
weekly bullish
```

---

# 26. Layer B — MACRO_EVENT_STATE

This state updates automatically through the week.

Minimum identity:

```text
event_state_id
event_id
event_cluster_id
baseline_id
observed_at
observed_at_wib
state_version
source_manifest
```

Lifecycle may include:

```text
SCHEDULED
PRE_EVENT
WAIT_OFFICIAL
OFFICIAL_ACTUAL
TRANSMISSION_PENDING
REACTION_PENDING
REACTION_CLASSIFIED
CLOSED
```

Event fields:

```text
previous_original
previous_revised
consensus
actual
actual_verified
surprise_value
surprise_class
event_risk
```

No official actual:

```text
actual = null
actual_status = WAIT_OFFICIAL
```

Never substitute forecast or calendar-site estimate for official actual without explicit source labeling.

---

# 27. Priced-in model V1.1

Required pre-event checkpoints:

```text
T-24H
T-4H
T-1H
T-30M
```

Track:

```text
pre_event_btc_return
pre_event_dxy_change
pre_event_us2y_change
pre_event_us10y_change
pre_event_oi_change
pre_event_positioning_state
```

Classification:

```text
NOT_PRICED
PARTIALLY_PRICED
MOSTLY_PRICED
OVERPRICED
PRE_POSITIONED_OPPOSITE
UNCLEAR
```

Do not assume a second move of the same magnitude when BTC already front-ran the forecast.

---

# 28. Reaction Timing Model — mandatory

Canonical enum:

```text
PRE_PRICED
INSTANT
DELAYED
SECOND_ORDER
FADE_REVERSAL
NO_REACTION
MIXED
```

Definitions remain those of SOP V1.1.

Implementation must keep timing separate from direction and separate from catalyst acceptance.

---

# 29. Event reaction checkpoints

Required event snapshots:

```text
T-4H
T-1H
T-30M
T0
T+5M
T+15M
T+1H
T+4H
```

Each snapshot should preserve when available:

```text
BTC price
BTC return_from_T0
US2Y
US10Y
DXY
oil
BTC OI
taker buy/sell
funding
spot volume / RVOL
technical level status
source cutoffs
source freshness
```

Authority interpretation:

```text
T+5M
= immediate only, not final

T+15M
= initial acceptance / fade

T+1H
= primary intraday reaction authority

T+4H
= regime / weekly-path confirmation
```

Do not fail the macro call from one 5M candle.

Do not wait mechanically for 4H when 15M/1H accepted structure + transmission + flow are already aligned.

---

# 30. Catalyst state

Required classes:

```text
POSITIVE_CATALYST_ACCEPTED
POSITIVE_CATALYST_FAILED
NEGATIVE_CATALYST_ACCEPTED
NEGATIVE_CATALYST_ABSORBED
CATALYST_CONFLICT
UNRESOLVED
```

Rules:

```text
POSITIVE_CATALYST_FAILED
→ supportive macro but BTC fails breakout/reclaim or pump fades
→ strong confirmation by T+1H

NEGATIVE_CATALYST_ABSORBED
→ bearish macro but BTC refuses breakdown or quickly reclaims
→ strong confirmation by T+1H / T+4H

CATALYST_CONFLICT
→ actual / rates / DXY / oil / BTC disagree
→ default lower-confidence / wait context
```

---

# 31. Event authority hierarchy after release

Preserve SOP V1.1 ordering:

```text
1. OFFICIAL ACTUAL + REVISION
2. SURPRISE VS CONSENSUS
3. US2Y / US10Y
4. DXY
5. OIL / GEOPOLITICAL / EQUITY OVERRIDE
6. BTC TECHNICAL ACCEPTANCE
7. BTC SPOT/FUTURES FLOW
8. BTC 1H / 4H FOLLOW-THROUGH
```

Actual data alone does not own BTC direction.

---

# 32. Reforecast / rebase state machine

Weekly baseline is frozen.

Live path state:

```text
KEEP
MINOR_REVISE
REBASE
FAILED
```

Triggers include:

```text
actual materially outside predicted range
large previous revision
US2Y/US10Y/DXY react against thesis
BTC rejects catalyst
accepted major technical break
OI/taker/spot-flow regime change
ETF/institutional flow becomes dominant
geopolitical shock
Fed communication changes rate path
```

Rebase reason enum:

```text
REBASE_DATA_SURPRISE
REBASE_RATES_DXY
REBASE_GEOPOLITICAL_ENERGY
REBASE_TECHNICAL_BREAK
REBASE_FLOW_REGIME
REBASE_CATALYST_FAILURE
REBASE_CATALYST_ABSORPTION
```

Revision chain:

```text
FROZEN_BASELINE
→ REVISION_1
→ REVISION_2
...
```

No revision overwrites historical baseline or prior revision.

---

# 33. Heavy reasoning / reforecast boundary

Normal event handling is automatic:

```text
official actual
→ revision
→ surprise
→ transmission
→ BTC reaction snapshots
→ current context update
```

A full reasoning reforecast is not required for every minute.

System can set:

```text
REFORECAST_REQUIRED = true
```

when material conflict/rebase conditions occur.

V1 behavior:

```text
system flags REFORECAST_REQUIRED
→ ChatGPT / operator reasoning generates MACRO_REVISION_n
→ validator
→ activate revision
```

V2 future option:

```text
automatic reasoning engine
→ revision candidate
→ validate
→ activate
```

V2 is separate work and must not be smuggled into V1.

---

# 34. Layer C — CURRENT_MACRO_CONTEXT

Every Unified BS cycle reads the newest causally valid context.

Merge:

```text
active frozen baseline
+
active revision if any
+
latest relevant event state
+
latest transmission
+
latest BTC reaction
=
CURRENT_MACRO_CONTEXT
```

Minimum schema:

```text
schema
schema_version
macro_context_id
generated_at
as_of_timestamp
as_of_wib

baseline_id
active_revision_id
week_id
sop_version

weekly_regime
macro_cluster_state
macro_consistency
financial_conditions
liquidity_regime
macro_confidence

btc_base_path
btc_bull_path
btc_bear_path
btc_bull_switch
btc_bear_switch
btc_path_state
major_support
major_resistance

next_event_id
next_event_name
next_event_at_wib
minutes_to_event
event_cluster_id
event_risk

previous_original
previous_revised
consensus
actual
actual_verified
surprise
surprise_class

pre_priced_state
reaction_timing
catalyst_state
transmission_conflict_state

US2Y
US10Y
DXY
VIX
oil
equity_risk
ETF_or_institutional_state

btc_price
btc_technical_acceptance
btc_OI
btc_funding
btc_taker
btc_spot_flow

path_status
reforecast_required
rebase_reason

macro_alignment
macro_risk

source_freshness
source_complete
degraded_sources[]
decision_authority = NONE
ready_effect = NONE
execution_effect = NONE
```

---

# 35. Causality / point-in-time contract

A BS decision may only bind the Macro Context that existed at or before its decision time.

Example:

```text
18:00
ARB decision
CPI scheduled at 19:30
→ context may contain schedule / consensus / pre-event risk

19:30
CPI actual released

19:35
new Macro Context includes official actual / transmission / reaction

The 18:00 decision remains bound to the 18:00 context.
```

Forbidden:

```text
future actual backfilled into earlier decision
future reaction attached to earlier plan
nearest-after-event join
symbol-only join replacing exact causal timestamp
historical baseline rewritten after outcome
```

Every BS plan/research snapshot that stores macro evidence should preserve:

```text
macro_context_id
macro_context_as_of
baseline_id
active_revision_id
event_state_id
```

---

# 36. Macro publisher bridge — V1

Weekly reasoning currently happens in ChatGPT.

BS cannot read chat content implicitly.

V1 publication flow:

```text
ChatGPT Weekly Macro
        ↓
human-readable Weekly Macro
        +
SPOT_V4_MACRO_BASELINE_V1 JSON
        ↓
restricted Macro Publisher
        ↓
VPS macro inbox
        ↓
schema + source + completeness validator
        ↓
content hash
        ↓
freeze
        ↓
macro_baseline_active.json
```

Operator experience:

```text
user asks:
"buat Weekly Macro"

ChatGPT:
- performs SOP analysis
- emits human analysis
- builds machine baseline
- publishes through the approved VPS bridge
- reports baseline_id + hash + activation status
```

No manual copy/paste should be required.

The publisher has **data publication authority only**, not BS trading authority.

---

# 37. Macro publisher safety

Recommended state root:

```text
research/spot_v4_weekly_macro_context_v1/
  inbox/
  baselines/
  revisions/
  events/
  reaction_snapshots/
  audits/
  latest_baseline.json
  latest_event_state.json
  current_macro_context.json
  latest_summary.json
```

Publisher validation:

```text
schema valid
SOP version valid
week bounds valid
timestamps valid
WIB conversion valid
source manifest nonempty
forecast / consensus / actual fields not conflated
event schedule provenance present
calendar completeness declared
baseline content hash unique
no overwrite of frozen baseline
```

Bad publish:

```text
FAIL_CLOSED_FOR_MACRO_PUBLISH
```

but BS continues using the prior valid macro context or marks macro unavailable.

---

# 38. IntrawEEK automatic updater

V1 should implement a real Macro Context component, not a shadow trading system.

Preferred orchestration:

```text
existing Unified BS cadence
→ invoke bounded Macro Event Updater
→ update event/transmission/reaction state
→ build CURRENT_MACRO_CONTEXT
→ build Unified Market Context
```

Prefer this over another standalone daemon/timer unless timing evidence proves the existing cadence insufficient.

No duplicate full-market fetcher.

No alternate READY owner.

No alternate candidate engine.

---

# 39. Event updater resource policy

Do not poll every official source every minute all week.

Use event-aware bounded cadence.

Example policy:

```text
weekly baseline build
→ fetch calendar + historical series once / bounded refresh

far from event
→ low-frequency metadata refresh

T-4H
→ begin priced-in checkpoints

T-1H
→ refresh relevant transmission/flow

T-30M
→ freeze pre-event checkpoint

T0 until official verified
→ bounded actual polling with backoff

T+5M / T+15M / T+1H / T+4H
→ exact reaction checkpoints
```

Reuse current market caches/collectors whenever available.

Every network source receives:

```text
source
fetched_at
as_of
freshness
error
retry_state
```

---

# 40. Failure / degraded behavior

Macro must not take down BS.

Examples:

```text
BLS timeout
BEA unavailable
FRED key missing
calendar provider delayed
DXY source stale
oil unavailable
ETF flow unavailable
```

Result:

```text
macro_context_status = DEGRADED
affected field = UNAVAILABLE / WAIT_OFFICIAL
degraded_sources[] populated
```

BS continues using:

```text
BTC
coin closed-bar context
RS
flow
structure
entry evidence
```

V1 contract:

```text
macro unavailable
!=
Unified Market Context incomplete
```

---

# 41. No fabricated macro facts

Absolute prohibitions:

```text
forecast stored as actual
calendar estimate stored as official actual
invented event time
invented consensus
invented revision
invented market reaction
stale value presented as fresh
future release attached to past decision
```

If unknown:

```text
UNAVAILABLE
WAIT_OFFICIAL
REQUIRES_EXTERNAL_VERIFICATION
```

---

# 42. Integration with Dynamic Trade Window

Historical WIB session priors already exist and are not re-tested merely because of clock time.

Macro adds **live event/risk context**, not a replacement clock system.

```text
HISTORICAL SESSION PRIOR
+
BTC / USDT.D
+
breadth
+
rotation
+
flow / volatility
+
MACRO EVENT / RISK CONTEXT
=
WINDOW CONTEXT
```

Initial V1 behavior:

```text
macro risk appears in Window detail
macro event countdown appears in Live UI
macro context does NOT independently change canonical READY
macro context does NOT silently remove a Primary-4 candidate
macro context does NOT create a new opaque score
```

Any future rule:

```text
VERY_HIGH macro risk
→ hard WAIT / reject
```

requires a separate authority/promotion PR.

---

# 43. Lane-sensitive interpretation

The same macro state is not applied identically to every lane.

## FAST

```text
strong coin RS / ignition / flow / non-chase
+ macro event nearby
→ macro warning/context
→ do not auto-block V1
```

## MEDIUM

Macro context is more relevant to holding risk and confirmation requirements, but V1 remains descriptive.

## SWING

Weekly BTC macro regime, path-switch acceptance, financial conditions and 4H follow-through are highly relevant context.

Still:

```text
macro context
!= technical override
```

No lane mutation in V1.

---

# 44. Four-Candidate Funnel integration

Current K1–K4 funnel architecture is preserved.

Candidate card may display compact macro annotation:

```text
MACRO
HIGH EVENT RISK · CPI 28m

or

MACRO
CATALYST CONFLICT

or

MACRO
NEGATIVE CATALYST ABSORBED
```

Detailed Window/Market panel may show:

```text
WEEKLY REGIME
FINANCIAL CONDITIONS
NEXT EVENT
EVENT RISK
PRE-PRICED STATE
REACTION TIMING
CATALYST STATE
BTC PATH STATE
MACRO ALIGNMENT
FRESHNESS
```

Macro must not become a fifth candidate selector or a separate screener.

---

# 45. Why / Blocker / Next interaction

K4 `WHY / BLOCKER / NEXT` remains BS-owned presentation.

Macro V1 may add explanatory context:

```text
WHY
strong RS · broad rotation · BTC holding

CONTEXT
CPI in 24m · VERY_HIGH_EVENT_RISK

BLOCKER
15M reclaim

NEXT
reclaim + hold
```

Do not invent:

```text
BLOCKER = MACRO
```

unless a future promoted BS rule explicitly makes macro a blocker.

---

# 46. Alert / notification integration

Existing P7 durable server alerts remain the only alert engine.

Macro V1 does not create another alert service.

When an existing alert triggers, current macro state may be attached:

```text
GLMRUSDT · REQUALIFICATION

Previous:
WAIT_RECLAIM

Current BS:
NEAR ENTRY

MACRO:
VERY_HIGH EVENT RISK
CPI in 8m
REACTION = PRE_EVENT

WINDOW:
SELECTIVE

Canonical READY:
NO
```

Important:

```text
macro warning
!= trigger suppression in V1
```

Future macro-aware alert conditions require explicit scope/review.

---

# 47. Canonical READY / Telegram snapshot rule

If macro context is later included in canonical signal presentation, it must use the context bound at the BS decision time.

Do not render the newest event state onto an old immutable READY as though it were known when READY was created.

Allowed:

```text
READY decision-time macro snapshot
+
separate CURRENT MARKET UPDATE
```

Forbidden:

```text
rewrite immutable READY explanation using future macro actual
```

Signal Dev, Paper, Telegram routing and BE remain unchanged by initial Macro Context activation.

---

# 48. Post-week accuracy audit — mandatory

Do not score Weekly Macro only by BTC up/down.

Required separated metrics include:

```text
DATA_FORECAST_ACCURACY
DATA_DIRECTION_ACCURACY
DATA_RANGE_ACCURACY
SURPRISE_CLASS_ACCURACY

RATES_REACTION_ACCURACY
DXY_REACTION_ACCURACY
OIL_OVERRIDE_ACCURACY

BTC_DIRECTION_ACCURACY
BTC_IMMEDIATE_REACTION_ACCURACY
BTC_1H_REACTION_ACCURACY
BTC_4H_REACTION_ACCURACY
REACTION_TIMING_ACCURACY
BTC_TURNING_WINDOW_ACCURACY
BTC_MAGNITUDE_ACCURACY

TECHNICAL_LEVEL_ACCURACY
SUPPORT_RESISTANCE_REACTION_ACCURACY
ABSORPTION_CLASSIFICATION_ACCURACY
```

Per event retain:

```text
predicted_actual_range
actual
forecast_error

predicted_dxy_direction
actual_dxy_direction

predicted_yield_direction
actual_yield_direction

predicted_btc_path
actual_btc_path

path_status:
HIT
PARTIAL
MISS
INVALIDATED

root_cause
```

A valid audit may conclude:

```text
DATA = HIT
TRANSMISSION = MISS
BTC = MISS
```

or:

```text
DATA = MISS
TRANSMISSION = HIT
BTC = HIT
```

Do not collapse all layers into one accuracy percentage.

---

# 49. Natural evidence without a shadow trading stack

Initial macro context:

```text
decision_authority = NONE
ready_effect = NONE
execution_effect = NONE
```

But every natural BS decision can preserve its causal:

```text
macro_context_id
baseline_id
revision_id
event state
macro alignment
macro risk
```

Then existing outcomes can later be evaluated against that frozen context.

This is enough to answer questions such as:

```text
Does event proximity change TP1 precision?
Does CATALYST_CONFLICT worsen MAE?
Does NEGATIVE_CATALYST_ABSORBED improve FAST relative leaders?
Does weekly bull-switch acceptance improve SWING continuation?
```

No separate shadow trade engine is needed.

Promotion of a macro rule is a later decision.

---

# 50. Promotion boundary

Displaying/recording macro context does not require macro trading authority.

The following remain non-authoritative initially:

```text
macro alignment
event risk
reaction timing
priced-in state
catalyst state
weekly path state
```

A later PR is required before any of these can automatically change:

```text
candidate inclusion/exclusion
Primary-4 ordering authority
lane
strategy
profile
entry
qualification
target
runner
exit
READY
Paper
BE
LIVE
```

Evidence lifecycle remains governed by `docs/canonical/CHANGE_CONTROL.md`.

---

# 51. Implementation components

Proposed code ownership:

```text
screener_v33/spot_v4/macro_baseline_v1.py
screener_v33/spot_v4/macro_event_state_v1.py
screener_v33/spot_v4/macro_reaction_v1.py
screener_v33/spot_v4/macro_context_v1.py
screener_v33/spot_v4/macro_accuracy_audit_v1.py

scripts/spot_v4_macro_baseline_validate_v1.py
scripts/spot_v4_macro_baseline_publish_v1.py
scripts/spot_v4_macro_context_v1.py
scripts/spot_v4_macro_accuracy_audit_v1.py
```

Exact filenames may be adjusted during implementation if current repo conventions require it.

Do not reuse `spot_v4_macro_context_shadow_v1.py`.

---

# 52. Baseline machine schema outline

Example structural skeleton only:

```json
{
  "schema": "SPOT_V4_MACRO_BASELINE_V1",
  "schema_version": "1.0.0",
  "baseline_id": "MW-...",
  "week_id": "2026-10-05/2026-10-11",
  "sop_version": "1.1",
  "status": "FROZEN",
  "weekly_regime": [],
  "macro_cluster_state": {},
  "macro_consistency": "MEDIUM",
  "financial_conditions": "TIGHT",
  "macro_confidence": "MEDIUM",
  "btc_path": {
    "base": [],
    "bull": [],
    "bear": [],
    "bull_switch": null,
    "bear_switch": null
  },
  "scheduled_events": [],
  "event_clusters": [],
  "daily_paths": {},
  "forecast_actual_ranges": [],
  "source_manifest": [],
  "completeness": {}
}
```

Exact market levels are data, never schema constants.

---

# 53. Current context machine schema outline

```json
{
  "schema": "SPOT_V4_MACRO_CONTEXT_V1",
  "schema_version": "1.0.0",
  "macro_context_id": "MCRO-...",
  "as_of_timestamp": "...",
  "as_of_wib": "...",
  "baseline_id": "MW-...",
  "active_revision_id": null,
  "weekly_regime": [],
  "next_event": {},
  "event_risk": "HIGH",
  "pre_priced_state": "PARTIALLY_PRICED",
  "reaction_timing": "PRE_PRICED",
  "catalyst_state": "UNRESOLVED",
  "transmission": {},
  "btc_path_state": "...",
  "path_status": "KEEP",
  "reforecast_required": false,
  "macro_alignment": "NEUTRAL",
  "macro_risk": "HIGH",
  "source_freshness": {},
  "degraded_sources": [],
  "decision_authority": "NONE",
  "ready_effect": "NONE",
  "execution_effect": "NONE"
}
```

---

# 54. Human Weekly Macro output remains required

The operator still receives the human-readable weekly analysis.

Minimum presentation:

```text
BTC WEEKLY MACRO — week

CURRENT BTC STATE
WEEKLY MACRO REGIME
HIGH-IMPACT CALENDAR
FORECAST ACTUAL
TRANSMISSION
PRICED-IN / ABSORPTION
DAILY PATH
BASE / BULL / BEAR
PATH SWITCH
TARGET AREAS
INVALIDATION / REFORECAST
FINAL WEEKLY STATUS
```

Machine JSON does not replace human reasoning output.

---

# 55. Live event-update presentation

For a material event update:

```text
EVENT
ACTUAL
CONSENSUS
SURPRISE
PRE-PRICED STATE

T+5M
T+15M
T+1H
T+4H

US2Y
US10Y
DXY
OIL
BTC TECHNICAL
OI / TAKER

REACTION TIMING
CATALYST STATE
OVERRIDE STATE
PATH STATUS
NEXT CHECKPOINT
```

Unknown future checkpoints remain pending.

Do not fill T+1H/T+4H before those timestamps exist.

---

# 56. Operational workflow

## PRE-WEEK

```text
1. Freeze current BTC state
2. Pull verified 7-day calendar
3. Audit calendar completeness per event cluster
4. Pull historical series
5. Build manual nowcast + surprise bands
6. Pull US2Y / US10Y / DXY
7. Pull oil + geopolitical context
8. Pull liquidity + ETF / institutional context
9. Map BTC technical levels
10. Map pre-pricing risk
11. Build BASE / BULL / BEAR daily paths
12. Freeze baseline
13. Publish human + machine versions
```

## T-4H → T0

```text
1. Refresh BTC / rates / DXY / oil
2. Save T-4H / T-1H / T-30M
3. classify pre-priced state
4. inspect positioning / OI / taker
5. do not rewrite baseline
```

## T0 → T+1H

```text
1. verify official actual + revision
2. calculate surprise vs consensus
3. save T+5M
4. save T+15M
5. inspect rates / DXY / oil
6. inspect technical acceptance / fade
7. inspect OI / taker / spot flow
8. classify catalyst at T+1H when enough evidence exists
```

## T+1H → T+4H

```text
1. inspect delayed / second-order reaction
2. inspect 1H / 4H acceptance
3. KEEP / MINOR_REVISE / REBASE / FAILED
4. persist rebase reason
5. realized state becomes next event's starting state
```

## POST-WEEK

```text
1. compare expected vs actual path
2. audit data forecast
3. audit rates / DXY transmission
4. audit BTC direction / timing / magnitude
5. audit technical levels / absorption
6. persist root-cause misses
7. update model only from repeated evidence
```

---

# 57. Implementation phases

## MACRO-M0 — plan / schema freeze

This documentation PR.

```text
runtime mutation = NO
```

## MACRO-M1 — Baseline schema + validator + publisher

Implement:

```text
SPOT_V4_MACRO_BASELINE_V1
VPS inbox
validation
immutable freeze
hash
active pointer
source manifest
no manual copy/paste
```

No live event updater yet.

## MACRO-M2 — Event calendar + official actual state

Implement:

```text
event identities
event clusters
official actual/revision verification
consensus provenance
WAIT_OFFICIAL
surprise classification
timezone/WIB correctness
```

Prefer existing Unified BS cadence.

## MACRO-M3 — Transmission + reaction snapshots

Implement:

```text
T-24H priced-in inputs
T-4H/T-1H/T-30M/T0/T+5M/T+15M/T+1H/T+4H
rates/DXY/oil
BTC technical
spot/futures flow
reaction timing
catalyst state
```

Reuse current Binance collectors.

## MACRO-M4 — Current Macro Context + Unified Market Context

Implement:

```text
CURRENT_MACRO_CONTEXT
point-in-time identity
additive field in SPOT_V4_UNIFIED_MARKET_CONTEXT_V1
schema target 1.5.0
macro stale does not fail core context
```

## MACRO-M5 — Live Monitor / Four-Candidate presentation

After current Live UI K5/K6 alert work is merged or file overlap is explicitly reconciled:

```text
Market header macro chip
Window detail macro block
event countdown
macro freshness
candidate compact macro annotation
no ranking/READY authority
```

## MACRO-M6 — Alert / notification context

Reuse P7:

```text
triggered alert
+ current Macro Context
+ event risk
+ next event
```

No second alert engine.

## MACRO-M7 — Revision / reforecast bridge

Implement:

```text
REFORECAST_REQUIRED
ChatGPT/operator revision publication
immutable REVISION_n chain
current active revision
```

## MACRO-M8 — Accuracy audit

Implement post-week separated audit.

## MACRO-M9 — V2 full automatic weekly reasoning — future only

Not part of V1 implementation.

Requires separate plan/review.

---

# 58. Current-work compatibility — updated 2026-10-04

Git main at planning time:

```text
BASE_SHA = f912a2ea333db7cf08becc47f277eaae0188e9de

K1 Candidate Reconciliation         = DONE / production accepted
K2 Omission Guard / Primary-4       = DONE / production accepted
K3 Window-aware Live Funnel         = DONE / production accepted
K4 WHY / BLOCKER / NEXT             = DONE / production accepted
K5 One-Click Blocker Alert          = DONE / production accepted
K6 Server-truthful Alert UX         = DONE / production accepted
K7 Optional enrichment              = OPTIONAL / not a blocker
K8 Final Production Acceptance      = DONE
```

Open documentation/research PRs include:

```text
#716 Asset Intelligence + Sector Rotation
#717 SWING lane-native invalidation forensic
legacy research PRs pending cleanup
```

This plan PR is documentation-only and safe in parallel.

Future code overlap:

```text
MACRO-M1–M4
primarily Market Context / new macro modules
→ low overlap with K5/K6 alert UI

MACRO-M5
Live presentation is now unblocked after K8
→ integrate additively through CURRENT_MACRO_CONTEXT
→ do not invent a standalone canonical market_window owner object

MACRO-M6
Alert context is now unblocked after K8
→ reuse accepted P7 server-evaluated alert path
→ no second alert engine

#716
may enrich candidate context
→ do not duplicate sector/asset schemas

#717
independent lane-invalidation research
→ no macro authority coupling
```

---

# 59. Root / scheduler rule

Initial preference:

```text
NO NEW STANDALONE MACRO SHADOW TIMER
```

Use existing Unified BS cadence for intrawEEK updates when technically sufficient.

If later a dedicated systemd timer is proven necessary for exact release timing:

```text
separate implementation review
resource budget
root install command
deployment receipt
failure isolation
```

must be documented before activation.

---

# 60. Test requirements

At minimum:

```text
baseline schema validation
baseline immutability
baseline hash stability
duplicate publish idempotency
revision does not overwrite baseline

WIB / UTC conversion
DST-sensitive source-time fixture

forecast != actual guard
WAIT_OFFICIAL behavior
official actual precedence
previous original/revised preservation

event cluster completeness
cluster conflict → MIXED / WHIPSAW

pre-priced checkpoint causality
reaction snapshot time gating
T+1H cannot exist before T+1H
T+4H cannot exist before T+4H

future-source guard
decision-time macro snapshot freeze
no backfill into older READY

macro source stale → degraded only
core Unified Market Context remains valid

legacy macro-shadow state untouched
current USDT.D history path untouched

no new READY authority
no Paper mutation
no BE mutation
no LIVE mutation
```

---

# 61. Acceptance criteria

The V1 project is complete only when:

```text
SOP_WEEKLY_MACRO_BTC_V1_1_COVERAGE = COMPLETE

baseline human output                    = YES
baseline machine output                  = YES
manual copy/paste required              = NO
baseline frozen                          = YES
revision overwrites baseline             = NO

calendar completeness tracked            = YES
event clusters tracked                   = YES
all operator times rendered WIB          = YES
causal timestamps stored UTC             = YES

forecast separated from actual           = YES
official actual verified                 = YES
previous revisions preserved             = YES
surprise vs consensus                    = YES

historical series / clusters             = YES
rates/DXY transmission                   = YES
oil/geopolitical override                = YES
liquidity horizon separation             = YES
ETF/institutional override context       = YES

priced-in T-24H/T-4H/T-1H/T-30M         = YES
reaction T0/T+5M/T+15M/T+1H/T+4H        = YES
reaction timing enum                     = YES
catalyst state                           = YES
technical acceptance > wick              = YES

BASE/BULL/BEAR paths                     = YES
sequential state transition              = YES
KEEP/MINOR_REVISE/REBASE/FAILED          = YES
immutable revision chain                 = YES

CURRENT_MACRO_CONTEXT                    = YES
macro_context_id causal snapshot         = YES
future backfill                          = 0

Unified Market Context additive          = YES
macro unavailable kills BS               = NO

Live Macro context                       = YES
new opaque score                         = NO
new candidate engine                     = NO
new alert engine                         = NO

decision_authority                       = NONE
ready_effect                             = NONE
execution_effect                         = NONE
READY mutation                           = NO
Paper mutation                           = NO
Signal Dev mutation                      = NO
BE mutation                              = NO
LIVE order mutation                      = NO

legacy macro shadow revived              = NO
legacy macro evidence deleted            = NO
current USDT.D history broken            = NO

post-week separated accuracy audit       = YES
hindsight rewriting                      = 0
```

---

# 62. SOP V1.1 completeness matrix

This matrix is the implementation audit checklist.

| SOP area | Required implementation |
|---|---|
| §0 Basis/boundary | probabilistic scenario map; macro/technical/flow/reaction separation |
| §1 Purpose | weekly event/path/regime output; no direct altcoin entry |
| §2 Architecture | full macro → transmission → technical → flow → weekly roadmap → reforecast pipeline |
| §3 Sources | official actual priority; consensus provenance; Binance/public-market sources |
| §4.1 BTC state | D1→5M + EMA/RSI/ATR/structure/SR + ETH/BTC.D/USDT.D/breadth |
| §4.2 Calendar | full event-family coverage + exact provenance/WIB |
| §4.3 Historical | 12–36m ideal + trend/slope/seasonality/outlier/revision |
| §4.4 Transmission | DXY/US2Y/US10Y/2s10s/VIX/equities/oil |
| §4.5 Liquidity | M2/Fed BS/RRP/TGA/stablecoin optional |
| §4.6 Flow | volume/RVOL/OI/funding/taker/L-S/top traders/liquidation/ETF |
| §5 Clusters | 9 macro clusters + consistency |
| §6 Nowcast | previous/revised/consensus/range/surprise/confidence |
| §7 Transmission | macro → Fed → rates → DXY → conditions → BTC |
| §8 Priced-in/absorption | pre-pricing + negative absorption + positive failure |
| §9 Technical geometry | D1→5M authority + event levels + invalidation |
| §10 Daily path | BASE/BULL/BEAR |
| §11 Sequential state | STATE_t → STATE_t+1 |
| §12 Weekly roadmap | sequential week + switches + risk windows |
| §13 Live reforecast | 9 trigger classes + KEEP/MINOR_REVISE/REBASE/FAILED |
| §14 Institutional | ETF/spot override context |
| §15 Liquidity horizons | intraday / weekly / structural separation |
| §16 Packet | full V1 + V1.1 26-section packet |
| §17 Output | human Weekly Macro format |
| §18 Accuracy | per-layer audit |
| §19 Crypto V2 | upstream context only; technical fail cannot become BUY |
| §20 Hard rules 1–18 | regression/policy checklist |
| §21 Workflow | pre-week / before event / after release / post-week |
| §22 Principles | probabilistic map and conditional reforecast |
| V1.1 A | DATA / TRANSMISSION / BTC REACTION audited separately |
| V1.1 B | PRE_PRICED/INSTANT/DELAYED/SECOND_ORDER/FADE/NO_REACTION/MIXED |
| V1.1 C | T-4H→T+4H checkpoints and window authority |
| V1.1 D | event cluster completeness / whipsaw |
| V1.1 E | geopolitical/energy + institutional override |
| V1.1 F | healthy cooling / growth scare / stagflation / goldilocks |
| V1.1 G | T-24H pre-event pricing state |
| V1.1 H | catalyst accepted/failed/absorbed/conflict |
| V1.1 I | technical acceptance > wick |
| V1.1 J | separated accuracy metrics |
| V1.1 K | immutable revision/rebase reasons |
| V1.1 L | event authority hierarchy |
| V1.1 M | packet V1.1 sections 19–26 |
| V1.1 N | live event output block |
| V1.1 O | hard rules 19–30 |
| V1.1 P | pre-week / T-4H→T0 / T0→T+1H / T+1H→T+4H |
| V1.1 Q | timing/transmission/acceptance final principle |

Implementation may not claim SOP-complete while any row above is unimplemented without an explicit documented `DEFERRED_WITH_REASON`.

---

# 63. Hard rules carried into implementation

All SOP rules are preserved. Operationally:

```text
1  Forecast != actual.
2  Official actual must be verified.
3  Surprise vs consensus matters.
4  Macro is not a single BTC trigger.
5  Rates + DXY confirm transmission.
6  Technical owns reaction location.
7  Flow owns follow-through evidence.
8  Bad news that fails to push BTC down matters.
9  Good news that fails to push BTC up matters.
10 Structural liquidity is not intraday trigger.
11 Weekly roadmap is sequential.
12 Actual divergence changes next state.
13 Failed prediction is FAILED/REBASE, not rewritten.
14 No unverified exact fact.
15 Operator time = WIB.
16 BASE/BULL/BEAR, not deterministic path.
17 Path switch requires technical confirmation.
18 Per-layer accuracy audit is mandatory.
19 Pre-event move is measured.
20 5M reaction is not final authority.
21 Delayed 1H–4H reaction is allowed.
22 Soft data is not automatically bullish BTC.
23 Geopolitical headline needs transmission confirmation.
24 Close-together releases are event clusters.
25 Calendar completeness is mandatory.
26 Catalyst failure/absorption requires time-window confirmation.
27 Wick != accepted breakout/breakdown.
28 Baseline is frozen; revisions are new states.
29 Data accuracy != BTC reaction accuracy.
30 Domestic macro/global override conflict lowers confidence and prioritizes market reaction.
```

---

# 64. Explicit non-actions

```text
DO NOT revive SPOT_V4_MACRO_CONTEXT_SHADOW_V1.
DO NOT overwrite the current USDT.D state namespace.
DO NOT create a new trading shadow system.
DO NOT create another candidate screener.
DO NOT create another alert engine.
DO NOT create another READY owner.
DO NOT create another BE path.
DO NOT convert macro bullish into altcoin BUY.
DO NOT convert macro bearish into automatic altcoin reject in V1.
DO NOT let a future actual leak into an earlier decision.
DO NOT rewrite a failed baseline.
DO NOT collapse forecast/transmission/reaction into one label.
DO NOT treat 5M reaction as final.
DO NOT treat a wick as accepted path switch.
DO NOT treat M2 as an intraday trigger.
DO NOT treat a geopolitical headline alone as direction authority.
DO NOT invent calendar/consensus/actual/revision.
DO NOT poll every external source every minute without need.
DO NOT duplicate Binance collection that already exists.
DO NOT expose source credentials to the browser.
```

---

# 65. Change-control declaration

```text
CHANGE_ID=SPOT_V4_WEEKLY_MACRO_CONTEXT_V1_PLAN_20261003
PLAN=WEEKLY_MACRO_BASELINE_EVENT_REACTION_CURRENT_CONTEXT_INTEGRATION
SECTOR_OWNER=MARKET_CONTEXT + WEB_PRESENTATION_FUTURE
CHANGE_TYPE=DOCUMENTATION_ONLY
CANONICAL_BEHAVIOR_CHANGE=NO

DIRECTLY_AFFECTED=
docs/plans only

INDIRECTLY_AFFECTED=
future macro baseline publisher,
event updater,
reaction classifier,
Unified Market Context additive schema,
Live Window presentation,
alert presentation,
post-week audit

EXPLICITLY_UNCHANGED=
Discovery,
Opportunity identity,
Lane authority,
Strategy authority,
Profile authority,
Causal Structure authority,
Entry authority,
Final Qualification authority,
Target/Exit authority,
Canonical READY,
Paper,
Signal Dev,
Telegram routing,
BE,
LIVE orders

INPUT_CONTRACT_CHANGE=NO
OUTPUT_CONTRACT_CHANGE=NO
SCHEMA_VERSION_BEFORE=NONE
SCHEMA_VERSION_AFTER=NONE

RESEARCH_EVIDENCE=
SOP_WEEKLY_MACRO_BTC_V1_1_CANONICAL
+
CURRENT_UNIFIED_MARKET_CONTEXT_1_4_0_AUDIT
+
CURRENT_VPS_LEGACY_MACRO_SHADOW_INACTIVE_AUDIT
+
CURRENT_BINANCE_DATA_REUSE_AUDIT

HOLDOUT=NOT_APPLICABLE_DOCUMENTATION_PLAN
FORWARD_VALIDATION=NOT_APPLICABLE_DOCUMENTATION_PLAN

REPLACED_RULE=NONE
RETIRED_COMPONENTS=NONE

ROLLBACK_TARGET=DELETE_DOCUMENTATION_PLAN
DEPLOY_SHA=NOT_APPLICABLE
RUNTIME_PARITY=NOT_APPLICABLE
DOCUMENTATION_UPDATED=YES

NEW_TRADING_SHADOW=NO
NEW_READY_OWNER=NO
NEW_ALERT_ENGINE=NO
LEGACY_MACRO_SHADOW_REACTIVATION=NO
```

---

# 66. Final target architecture

```text
                         WEEKLY MACRO REASONING
                           Saturday / Sunday
                                  │
                                  ↓
                      SPOT_V4_MACRO_BASELINE_V1
                                  │
                              FROZEN
                                  │
            ┌─────────────────────┴──────────────────────┐
            │                                            │
            ↓                                            ↓
   OFFICIAL EVENT UPDATER                      PRE-EVENT MARKET STATE
 actual / revision / surprise              DXY / rates / oil / BTC / OI
            │                                            │
            └─────────────────────┬──────────────────────┘
                                  ↓
                        EVENT REACTION ENGINE
                   T+5M / T+15M / T+1H / T+4H
                                  ↓
                   SPOT_V4_MACRO_EVENT_STATE_V1
                                  │
                  baseline + revision + event state
                                  ↓
                      SPOT_V4_MACRO_CONTEXT_V1
                                  │
                                  ↓
                 SPOT_V4_UNIFIED_MARKET_CONTEXT_V1
                                  │
                                  ↓
                            UNIFIED BS
                                  │
                                  ↓
                      CURRENT CAPTURABILITY
                                  │
                                  ↓
                    FOUR-CANDIDATE FUNNEL
                                  │
                       ┌──────────┴──────────┐
                       ↓                     ↓
               CANDIDATE WORKSPACE      ALERT / WAIT
                       │                     │
                       └──────────┬──────────┘
                                  ↓
                         CANONICAL READY
                                  ↓
                         IMMUTABLE BS PLAN
                                  ↓
                           BE EXECUTION

Throughout V1:

macro decision_authority = NONE
macro ready_effect       = NONE
macro execution_effect   = NONE
```

---

# 67. Definition of done for each implementation PR

Every code PR derived from this plan must finish with:

```text
exact merged Git SHA
focused tests
full relevant regression
git diff --check
runtime/source hash parity
natural-cycle acceptance where applicable
current Unified BS health
current Live UI health
P7 alert regression when UI/alert touched
deployment receipt
Git documentation update
DONE / NOT DONE report
```

No code phase may silently declare later macro authority merely because the observational component is operational.

---

## 68. Post-K8 implementation note — 2026-10-04

K8 closed the Live/Alert dependency that existed when this plan was drafted. MACRO-M1 through M4 remain isolated from Live presentation. MACRO-M5 and M6 are now implementation-unblocked, but must preserve the accepted K8 contracts.

The K3 Window concept is a presentation/read-model interpretation, not a standalone canonical `market_window` owner object. Future M5 wiring must flow from `CURRENT_MACRO_CONTEXT` through the additive Unified Market Context / live-root adapter into Window detail or Macro presentation.

K8 production acceptance reference: accepted presentation/custom-signal runtime `ceaf74abb1c35ad6f7f71330fd95d5b946f48f26`; Primary-4 4/4; omission guard zero unexplained omissions; P7 schema 1.2.0; no new timer, scheduler, alert engine, READY authority, Paper mutation, BE mutation, or LIVE-order mutation.

---

## 69. MACRO-M1 implementation closeout — 2026-10-04

MACRO-M1 is complete and controlled-deployed from exact Git SHA
09fb20ab2e213ead74794b289cb4647521f80647.

Implemented: baseline schema, validator, immutable freeze, stable content hash,
active pointer, source/calendar provenance validation and publisher interface.

Acceptance: 17/17 M1 targeted tests, 47/47 M1 + related Market Context/doc
regression, source/runtime parity 3/3, isolated runtime publisher smoke PASS,
legacy USDT.D state unchanged, existing timers active/enabled, and Live Root /
Candidate / Custom Signal endpoints HTTP 200.

M2 through M8 remain NOT DONE and are not implied by this M1 closeout.

---

## 70. MACRO-M2 implementation closeout — 2026-10-04

MACRO-M2 is complete as an observational calendar/official-actual state
capability and controlled-deployed from exact Git SHA
627d81fe9817931c9c6d96e5a1857b26b9663f1f.

Implemented: stable event identities, explicit event clusters, schedule and
consensus provenance, SCHEDULED / WAIT_OFFICIAL / OFFICIAL_ACTUAL lifecycle,
official-publisher authority enforcement, previous revision preservation,
surprise classification, and DST-safe UTC/WIB normalization.

Acceptance: 14/14 M2 targeted tests; 61/61 M1+M2+related regression; source
runtime parity 2/2; isolated WAIT_OFFICIAL / official actual / surprise smoke
PASS; no production event state mutation; Live Root / Candidate / Custom Signal
remain HTTP 200.

M3 through M8 remain NOT DONE. M2 does not implement rates/DXY/oil,
pre-pricing, BTC reaction snapshots, reaction timing, catalyst acceptance,
Unified Market Context consumption, Live UI, or Alert context.

---

## 71. MACRO-M3 implementation closeout — 2026-10-04

MACRO-M3 is complete as an observational causal transmission/reaction snapshot
capability and controlled-deployed from exact Git SHA
34be28318548dcd1b69d190aec52a52571db1cc2.

Implemented: T-24H/T-4H/T-1H/T-30M/T0/T+5M/T+15M/T+1H/T+4H
snapshots; reuse of SOP_ANALYSIS_DATA_PACKET_V2 BTC evidence; OI/funding/taker/
spot RVOL/positioning preservation; US2Y/US10Y/DXY/oil provenance and freshness;
look-ahead rejection; policy-driven priced-in classification; reaction timing;
and catalyst accepted/failed/absorbed/conflict states.

Acceptance: 16/16 M3 targeted tests; 77/77 M1+M2+M3+related regression;
runtime source parity 2/2; isolated reaction snapshot smoke PASS; production
reaction files remained 0 -> 0; no production baseline activation; Live Root /
Candidate / Custom Signal remain HTTP 200.

M4 through M8 remain NOT DONE. M3 does not create CURRENT_MACRO_CONTEXT, does
not change Unified Market Context schema/runtime consumption, and does not add
Live UI, Alert context, revision persistence, or accuracy audit.

---

## 72. MACRO-M4 implementation closeout — 2026-10-04

MACRO-M4 is complete and controlled-deployed from exact Git SHA
da4a436c46863ed7be6851e688c28f8bde6025de.

Implemented:
- SPOT_V4_CURRENT_MACRO_CONTEXT_V1;
- causal active-baseline + M2/M3 evidence merge;
- newest-at-or-before-cycle binding;
- future actual/reaction backfill prevention;
- Unified Market Context schema 1.5.0;
- shared current_macro_context;
- per-opportunity macro_context_ref;
- explicit AVAILABLE / STALE / UNAVAILABLE macro degradation;
- macro stale/unavailable fail-open relative to core BTC + coin + RS context.

Predeploy acceptance:
M4 targeted 19/19 PASS.
M1-M4 + downstream regression 166/166 PASS.
Documentation sync PASS.

Natural production cycle:
UMC schema=1.5.0.
Observed_at=2026-10-03T23:50:22.340497Z.
Macro status=UNAVAILABLE because no real production baseline is active.
75/75 opportunity contexts remained core complete.
75/75 carried macro_context_ref.
macro_context_policy.core_context_gate=false.
Unified BS service result=success, exit=0.
Live Root / Candidate / Custom Signal remained HTTP 200.

M5 through M8 remain NOT DONE.
M5 is next: expose Current Macro Context in Live Monitor/Four-Candidate
presentation only, without new rank/READY authority.

---

## 73. MACRO-M5 implementation predeploy — 2026-10-04

MACRO-M5 source implementation is complete for Live Monitor presentation.

Implemented:
- bounded Current Macro Context in existing /api/v3/live-root;
- detailed Window Context macro fields;
- compact shared macro annotation on Primary-4 cards;
- explicit unavailable/stale/fresh presentation;
- no additional browser fetch;
- no candidate selector, score, blocker or alert authority.

Predeploy acceptance:
- M5 targeted 8/8 PASS;
- current K2/K3/K4/K6/FUI7 presentation regression with M5 32/32 PASS;
- node --check PASS;
- Python compile PASS.

M6 through M8 remain NOT DONE.
Production presentation cutover and exact deploy receipt are still pending.


---

## 74. MACRO-M5 root cutover handoff — 2026-10-04

PR #768 merged the M5 source implementation. The first non-root cutover attempt
failed safely at immutable release directory creation because production
`presentation/releases` is root-owned.

No production presentation mutation occurred. Runtime remained on
`1275ae8355685e323587f45508fb8a345393a3c1`, `fresh-rotation-web.service`
remained active, and Live Root remained HTTP 200.

A Git-first root-only cutover with automatic rollback is now maintained at
`deploy/weekly_macro_m5/cutover.sh`. It requires a detached exact-SHA worktree
and rejects any HEAD mismatch or dirty source. It verifies full
`spot_v4_web` blob parity, M5 read-only macro authority, compact-root size,
static asset contract, candidate-selection separation, HTTP acceptance and
post-cutover timer/service boundaries.

M5 is source-complete but production cutover remains PENDING until the operator
runs the root command and the resulting receipt is independently verified.
M6-M8 remain NOT STARTED.

---

## 75. MACRO-M5 final closeout — 2026-10-04

MACRO-M5 is complete.

Production presentation exact SHA:
75b2bfeee85c3f93c075461abb40e752cf696e41

Acceptance:
- stage parity 40/40 PASS;
- release parity 40/40 PASS;
- presentation parity 40/40 PASS;
- read-only M5 preflight PASS;
- M5 static contract PASS;
- Live Root / Candidate / Custom Signal feed HTTP 200;
- web service active, Result=success, exit=0;
- Unified BS and Custom Signal timers active/enabled;
- legacy Macro Shadow inactive/disabled;
- no selector/ranking/Quick Lens/blocker/alert/READY/Paper/Telegram/BE/LIVE-order authority change.

The macro display is currently UNAVAILABLE by design because a real production
weekly baseline has not yet been activated. Core BS operation is unaffected.

M6 Alert Context is next. M7 Revision and M8 Accuracy Audit remain NOT DONE.

---

## 76. MACRO-M6 implementation predeploy — 2026-10-04

MACRO-M6 source implementation is complete.

Implementation reuses the accepted P7 Custom Signal evaluator. M4 Current Macro
Context is captured only after the existing evaluator increments trigger_count.

The frozen context is attached to the triggered alert record, existing server
feed, lifecycle event and existing event-only Telegram message.

Hard boundaries:
- no new alert type;
- no macro trigger;
- no macro-only send/edit;
- no pre-M6 backfill;
- no second alert engine;
- no ranking/READY authority;
- no new Binance collector;
- no new service/timer.

Predeploy:
M6 + K6 targeted 19/19 PASS.
Focused current regression 40 PASS with two pre-existing stale assertions
deselected and confirmed stale on main.

Root-only exact-SHA Custom Signal cutover is versioned at
deploy/weekly_macro_m6/cutover.sh.
Production cutover remains pending operator root command.

M7 Revision/Reforecast and M8 Accuracy Audit remain NOT DONE.

---

## 77. MACRO-M6 final closeout — 2026-10-04

MACRO-M6 is complete.

Production Custom Signal exact SHA:
2a88fec1b6ac917894eff4cc309777bcb1251a17

Acceptance:
- stage parity 2/2 PASS;
- release parity 2/2 PASS;
- natural timer acceptance PASS;
- Custom Signal service success/0;
- Custom Signal and Unified BS timers active/enabled;
- legacy Macro Shadow inactive/disabled;
- no second alert engine;
- macro binding only after existing trigger;
- no macro-only Telegram send/edit;
- no canonical READY Telegram/READY/Paper/BE/LIVE-order mutation.

Forward runtime evidence already shows one active post-M6 alert with
macro_context_at_trigger=UNAVAILABLE and trigger_authority=NONE, which is the
correct behavior while production Weekly Macro baseline remains inactive.

M7 Revision/Reforecast is next. M8 Accuracy Audit remains NOT DONE.

---

## 78. MACRO-M7 implementation predeploy — 2026-10-04

MACRO-M7 source implementation is complete.

Implemented: REFORECAST_REQUIRED conservative evaluator; operator/ChatGPT revision publication; immutable REVISION_n chain; sequential parent identity/hash enforcement; active revision pointer; Current Macro Context 1.1.0 revision consumption; exact event/reaction consumption and future-revision guard.

The reforecast evaluator never changes path_status by itself. REBASE/FAILED requires a validated operator revision. Baseline and prior revision bodies remain immutable.

Validation: M7 + M4 targeted 17/17 PASS; M1–M7 + Unified Market Context relevant regression 94/94 PASS; Python compile PASS; git diff --check PASS.

No real production revision is activated while the production Weekly Macro baseline remains inactive.

M8 Accuracy Audit remains NOT DONE.

---

## 79. MACRO-M7 final closeout — 2026-10-04

MACRO-M7 is complete and controlled-deployed from exact SHA ebf6c3bb86dc9482f643787ea9a6423e685dd4f2.

Acceptance: runtime parity 3/3 PASS; isolated immutable revision-chain smoke PASS; Current Macro Context schema 1.1.0; natural Unified Market Context cycle PASS; no production baseline/revision activation; existing Unified BS and Custom Signal timers remain active/enabled; legacy Macro Shadow remains inactive; Live/Candidate/Custom Signal endpoints remain healthy.

M7 creates revision/reforecast capability only. It does not fabricate a real weekly revision without an active baseline and operator reasoning.

M8 Accuracy Audit is next and remains NOT DONE.

---

## 80. MACRO-M8 implementation predeploy — 2026-10-04

MACRO-M8 source implementation is complete.

Implemented separated post-week audit metrics for DATA / TRANSMISSION / BTC_REACTION / TECHNICAL_PATH, coverage-aware HIT/PARTIAL/MISS/INVALIDATED/UNAVAILABLE verdicts, immutable audit publication, official-actual conflict guard, post-week timing guard, source/revision identity retention, and explicit no-hindsight invariants.

An overall combined accuracy score is structurally forbidden. Missing evidence is UNAVAILABLE and is not silently counted as a miss or inferred from future outcome.

Validation: M8 targeted 14/14 PASS; M1–M8 + Unified Market Context relevant regression 108/108 PASS; Python compile PASS; git diff --check PASS.

No real production audit is published while no real Weekly Macro baseline/week is active and mature.

---

## 81. MACRO-M8 final closeout — 2026-10-04

MACRO-M8 is complete and controlled-deployed from exact SHA
61164a8d89b56ef2d03f57a1222ab00fd5e32f23.

Acceptance:
- M8 targeted 14/14 PASS;
- M1–M8 + Unified Market Context relevant regression 108/108 PASS;
- runtime parity 2/2 PASS;
- isolated immutable accuracy-audit smoke PASS;
- Live Root / Candidate / Custom Signal feed HTTP 200;
- Unified BS and Custom Signal timers remain active/enabled;
- legacy Macro Shadow remains inactive;
- no production audit was published without a real mature Weekly Macro week.

M0–M8 implementation capability is now complete. This does not mean historical
accuracy has been proven: real accuracy evidence begins only after real frozen
weekly baselines and post-week settlements accumulate.

MACRO-M9 automatic weekly reasoning remains future-only and is not part of V1.
