# Coin Screener v3.3.35 Hardened

## v3.3.35 leader rotation, forward recall, and premium retest hardening

This release adds bounded Spot leader-rotation diagnostics, a forward high-mover denominator, `ARMED` before premium READY, a two-stage closed-candle retest, live null-room fail-closed behavior, read-only cohort reporting, non-destructive v3.3.34 state migration, and compact OOM-safe shadow resume. The v3.3.34 active Spot/freshness/HTF-resistance guard remains mandatory. No order executor is included.

# Binance Coin Screener v3.3.35 Hardened

Versi ini adalah perbaikan modular atas script v3.2 yang diunggah.

## Patch 3.3.33 — READY quality, retest, rearm, and Telegram event routing

- Role-reversal support is not authoritative until it has aged and recorded an accepted touch/retest.
- `PREMIUM_ZONE` in `PRE_PUMP_STRUCTURE_ARMED` is held at `WAIT_RETEST`; it cannot jump directly to READY.
- Pre-pump invalidation is rebuilt below mature support using ATR, spread, and minimum percentage buffers, while a maximum-risk gate prevents universal stop widening.
- Gainer diagnostics persist rank/change/price across scans; READY promotion can require two consecutive observations.
- Terminal plans cannot be resurrected. A fresh post-stop episode requires cooldown, EMA13 hold, a higher low, and a new plan generation.
- READY output is flat and canonical: one object per signal with `signal_id`, `state_key`, generation, `tp1/tp2/tp3`, and planned R:R.
- Telegram routes WATCH, READY, EXECUTION, OUTCOME, INVALID, and SYSTEM to separate topics or chat IDs while preserving dedupe history.
- Shadow reports separate current-window records from historical state and add MFE/MAE plus post-stop recovery classification.

## Patch 3.3.32 — Pre-pump structure promotion

- Mempromosikan kandidat gainer diagnostic yang memiliki fresh setup bullish CHoCH→BOS ke lane `PRE_PUMP_STRUCTURE_ARMED`.
- Lifecycle baru: `PRE_PUMP_WATCH` → `WAIT_TRIGGER` → `READY_SIGNAL`; diagnostic tidak otomatis menjadi READY.
- RSI/Stoch/4H alignment lama menjadi context untuk lane ini, sedangkan SMC recency, S&R room, post-pump state, plan geometry, dan anti-chase tetap fail-closed.
- Menambahkan closed-candle 5M trigger contract untuk reclaim/BOS, EMA13 acceptance, bullish close, dan volume reacceleration.
- Telegram dedupe v1.1 menyimpan material-state audit dan mengabaikan regenerasi plan pada alert non-READY.
- Run-local Telegram artifact sekarang bernama `telegram_scan_summary_v3333.json` dan memakai `delivered_count`.

## Status

- Read-only public market data.
- Closed-candle-only.
- Mendukung point-in-time satu simbol dengan `--as-of`.
- Tidak mengirim order.
- Menghasilkan candidate, canonical `READY_SIGNAL`, dan historical outcome tanpa execution.
- CVD adalah `KLINE_TAKER_CVD_PROXY`, bukan trade-level CVD.

## Instalasi

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.lock.txt
```

## Penggunaan

Live seluruh market:

```bash
python coin_screener_v3_3.py --output-dir output
```

Smoke test 10 simbol:

```bash
python coin_screener_v3_3.py --max-symbols 10 --output-dir output
```

Satu simbol live:

```bash
python coin_screener_v3_3.py --symbol ERAUSDT --output-dir output
```

Point-in-time satu simbol:

```bash
python coin_screener_v3_3.py   --symbol ERAUSDT   --as-of 2026-07-16T23:59:59Z   --pump-only   --output-dir output
```

Resolve event pertama sesudah timestamp historis:

```bash
python coin_screener_v3_3.py   --symbol ERAUSDT   --as-of 2026-07-16T23:59:59Z   --pump-only   --replay-hours 168   --output-dir output
```

Outcome replay:

```text
STOP_FIRST
TARGET_FIRST
AMBIGUOUS_SAME_CANDLE
NO_EVENT
```

## Tes

```bash
python -m compileall -q .
python -m unittest discover -s tests -v
```

Expected saat paket dibuat:

```text
288 tests PASS
```

## Struktur

```text
coin_screener_v3_3.py       CLI
screener_v33/config.py      konfigurasi dan evaluation context
screener_v33/client.py      Binance public client dan closed-candle parsing
screener_v33/indicators.py  RSI/EMA/Stoch/HHLL/VWAP/CVD/BBW/OBV/ATR
screener_v33/smc.py         recency-aware CHoCH/BOS/EQH-EQL/OB/FVG + direction gate
screener_v33/support_resistance.py point-in-time Pivot/Donchian S&R zone lifecycle
screener_v33/pre_pump_structure.py strict diagnostic-to-pre-pump promotion
screener_v33/leader_rotation.py bounded multi-source Spot discovery
screener_v33/premium_retest.py touch→acceptance→hold confirmation
screener_v33/forward_high_mover.py forward recall denominator
screener_v33/telegram_notifier.py private-group READY dan SMC shadow delivery
screener_v33/strategies.py  Pullback/Breakout/Volume Anomaly
screener_v33/engine.py      orchestration, Pump Watch, output
screener_v33/production_path.py Pump→promotion→Main acceptance parity
screener_v33/trade_plan.py   trade-plan evidence dan blocker invariant
screener_v33/acceptance.py   highest-progress checkpoint selection
screener_v33/replay_forensics.py trigger/touch forensic evidence
```

## Output

```text
hasil_screener_v3_3.csv
hasil_screener_v3_3.json
hasil_gainer_diagnostic_v3_3.json
hasil_leader_rotation_v3335.json
forward_high_mover_tracker_summary_v3335.json
hasil_pump_watch_v3_3.csv
hasil_pump_watch_v3_3.json
```

## Batas integrasi BotTrade

Jangan menyalin script ini mentah ke Signal Worker. Mapping yang aman:

```text
market data/features -> CandidateSnapshot
jalur screening      -> candidate route
READY_CANDIDATE      -> belum READY_SIGNAL
trade_reference      -> referensi untuk evaluator lanjutan
```

BotTrade tetap memerlukan MarketSnapshot immutable, raw replay parity, canonical SignalDecision, anti-chase, objective room, dan DB/API/UI parity.





## Patch 3.3.28 — Plan generations, continuation re-arm, exact ranking, shadow acceptance

- Immutable `plan_generation_id` and episode lifecycle metadata.
- Re-arm only after `INVALID_BEFORE_READY` when the prior plan never filled and a new local continuation base is proven.
- No resurrection after READY, fill, or `STOP_FIRST`.
- Cross-sectional screenshot-time inference and aggregate-trade rolling 24h reconstruction.
- Real-market positive-control registry for every production mode.
- One-shot or 24–48h shadow acceptance with candidate-to-READY conversion and ordered outcome tracking.

```bash
bash scripts/verify_v3328.sh
bash scripts/replay_acceptance_cohort_v3328.sh
bash scripts/replay_zkc_zama_v3328.sh
bash scripts/replay_missed_movers_v3328.sh
python scripts/shadow_acceptance_v3328.py --once
python scripts/validate_positive_mode_controls_v3328.py
```

## Patch 3.3.27 — Pump freshness, detection boundary, ranking parity

Perubahan utama:

```text
Pump Squeeze/Reversal memakai 15M phase freshness dan snapshot age
partial detection candle memakai post-detection aggTrades
missed mover memakai rolling 24h ranking parity gate
streaming revalidation memiliki hard accounting invariant
```

Verifikasi dan acceptance:

```bash
bash scripts/verify_v3327.sh
bash scripts/replay_acceptance_cohort_v3327.sh
bash scripts/replay_zkc_zama_v3327.sh
bash scripts/replay_missed_movers_v3327.sh
```

## Patch 3.3.26 — Signal quality, local continuation risk, adaptive replay

- Pump READY sekarang memakai owned closed-candle execution trigger; tidak ada lagi unconditional Pump trigger pass untuk current schema.
- Continuation Reclaim memakai invalidasi struktur lokal 15M + ATR floor, dengan HTF fallback fail-closed.
- Pullback `CHOPPY + DECREASING volume` diturunkan menjadi `WAIT_TRIGGER_RISK`.
- RR memakai epsilon konsisten dan blocker `REWARD_RISK_BELOW_MIN`.
- Quality cohort memisahkan MIRA/MITO positive control dari enam late STOP_FIRST negative control.
- Missed-mover replay melakukan adaptive backward sweep dari episode ranking 24 jam.
- ZKC/ZAMA exact-evidence wrapper memvalidasi input sebelum menulis output dan tidak menghapus run sebelumnya.

### Verifikasi lokal

```bash
bash scripts/verify_v3326.sh
```

### Acceptance VPS

```bash
bash scripts/replay_acceptance_cohort_v3326.sh
bash scripts/replay_zkc_zama_v3326.sh
bash scripts/replay_missed_movers_v3326.sh
```

## Patch 3.3.25 — Recovery reclaim dan missed-mover forensics

- Historical Main revalidation sekarang membangun ulang phase 15M secara
  point-in-time pada setiap checkpoint; snapshot phase deteksi tidak dipakai
  sebagai pengganti state saat trigger.
- Pullback recovery setelah impulse hanya dapat READY melalui exception sempit:
  closed 5M EMA13/micro-LH reclaim, harga masih di entry zone asli, HTF tetap
  konstruktif, drawdown episode maksimal 18%, risk/target/anti-chase tetap lolos.
- ZKC post-pump retrace tetap diblokir; exception tidak berlaku pada legacy
  trigger, struktur CHOPPY, harga di luar entry zone, atau drawdown di atas cap.
- Targeted ZAMA menambahkan Main diagnostic setelah Pump/promotion reject tanpa
  menganggap jalur diagnostik sebagai production acceptance.
- Cohort missed mover Spot 24 Juli 2026 ditambahkan untuk ESP, PUMP, C, SIGN,
  AEVO, KITE, GUN, TOWNS, dan MAV.
- YALA, ATH, STBL, RIVER, TAG, ROAM, dan LAB ditandai sebagai Alpha/non-Spot,
  sehingga memerlukan adapter market terpisah dan tidak dicampur ke screener
  Binance Spot USDT.

## Patch 3.3.1

Perbaikan runtime startup:

- `EvaluationContext` sekarang benar-benar dataclass dan dapat menerima `as_of` serta `historical`.
- `BinancePublicClient` mengimpor `VERSION` untuk User-Agent.
- `--no-pump` dan `--pump-only` dibuat mutually exclusive.
- Regression test mencakup bootstrap live dan historical CLI tanpa koneksi jaringan.


## Patch 3.3.2

Single-symbol Pump Watch now honors change/volume gates, 52-week low is point-in-time including current-week closed 1H candles, and replay waits for entry trigger before resolving stop/target.


## Patch 3.3.3 — Quality gates

- USD1, XUSD, PAXG, dan XAUT dikeluarkan sebelum indikator dihitung.
- Pullback dengan trigger aktif tetapi flow bearish tidak dapat menjadi
  `READY_CANDIDATE`; status diturunkan ke `WAIT_TRIGGER_RISK`.
- Vol Anomaly long menolak dump di bawah -10%, EMA 4H `FULL_BEAR`,
  CVD distribusi, dan OBV distribusi.
- Pump Watch mewajibkan radius low 52 minggu dan pola compression.
- Struktur `DISTRIBUTION` ditolak. `DOWNTREND` hanya dapat masuk
  `REVERSAL_WATCH` setelah micro-reversal dan buyer confirmation.
- Kandidat Pump Watch berisiko disimpan terpisah dan tidak sendable.
- `BLOCKED_RR` tidak lagi dihitung sebagai kandidat utama sendable.
- Cache kline menghindari fetch ulang 1D/4H/1H antara main dan Pump Watch.
- Replay adaptif turun dari 1H ke 15M lalu 1M saat outcome ambigu.


## Patch 3.3.4 — Replay runtime hotfix

- `get_klines_between_paginated()` sekarang merupakan method nyata
  `BinancePublicClient`.
- Regression test memanggil method melalui instance client, sehingga
  kesalahan indentasi/class membership tidak dapat lolos lagi.
- Pullback dengan bearish flow selalu ditandai `WAIT_TRIGGER_RISK`.


## Patch 3.3.5 — Exact replay and output semantics

- Replay yang masih ambigu pada 1M dilokalisasi ke event candle dan
  diselesaikan menggunakan ordered public aggregate trades.
- Setelah entry terkonfirmasi di aggregate trades, replay melanjutkan candle
  berikutnya sampai STOP_FIRST, TARGET_FIRST, atau akhir window.
- `WAIT_TRIGGER_RISK` dipisahkan dari `main_sendable` menjadi `main_risk`.
- Output risk main disimpan sebagai `hasil_screener_risk_v3_3.*`.
- Output kosong menghapus file lama agar hasil scan sebelumnya tidak terbaca
  sebagai hasil terbaru.
- Unit test dijalankan dengan DeprecationWarning sebagai error.


## Patch 3.3.7 — Pandas/NumPy compatibility hotfix

- Menghapus penggunaan `pd.Timedelta(...)` keyword constructor dari
  fixture MIRA dan runtime replay.
- Close time fixture dihitung dengan nanosecond integer yang presisi.
- Menambahkan regression test dengan `DeprecationWarning` sebagai error.
- Menambahkan `requirements.lock.txt` untuk environment VPS yang
  menggunakan Pandas 2.3.3 dan NumPy 2.5.1.
- Menambahkan `scripts/verify_v337.sh`.


## Patch 3.3.8 — Fresh READY_SIGNAL pipeline

- Satu immutable `SymbolMarketSnapshot` digunakan bersama oleh main lane
  dan Pump Watch untuk simbol yang sama.
- Full scan memakai `ThreadPoolExecutor` dengan worker berbatas dan
  global request pacing.
- Hasil parsial ditulis ke `scan_incremental_v3_3.jsonl` serta
  `scan_progress_v3_3.json`.
- Kandidat entry direvalidasi memakai ticker terbaru dan candle 15M
  tertutup sebelum dapat berubah menjadi `READY_SIGNAL`.
- `READY_SIGNAL` selalu memiliki entry zone, invalidasi, tiga target,
  TP1 minimum 4%, R:R minimum 2, dan anti-chase pass.
- Signal yang sudah melewati entry zone berubah menjadi `AVOID_CHASE`.
- Setup yang menembus invalidasi sebelum entry menghasilkan
  `INVALID_BEFORE_FILL` dan tidak dapat hidup kembali.


## Patch 3.3.9 — Streaming READY_SIGNAL

- `WAIT_TRIGGER` pada main lane sekarang ikut revalidasi dan dapat
  dipromosikan menjadi `READY_SIGNAL`.
- Revalidasi dimulai segera setelah evaluasi sebuah simbol selesai;
  tidak menunggu seluruh universe selesai.
- Main dan Pump untuk simbol yang sama memakai satu fresh ticker dan
  satu candle 15M tertutup.
- `READY_SIGNAL` langsung ditulis ke
  `ready_signal_stream_v3_3.jsonl`.
- `signal_incremental_v3_3.jsonl` berisi hasil final setiap simbol
  setelah revalidasi.
- Progress memisahkan scan dan revalidasi.
- Kegagalan revalidasi bersifat fail-closed:
  `REVALIDATION_ERROR`, `sendable=false`.


## Patch 3.3.10 — WBTC exclusion and trade-plan geometry

- `WBTC` diklasifikasikan sebagai benchmark proxy dan dikeluarkan
  sebelum main serta Pump Watch universe dibentuk.
- Canonical `READY_SIGNAL` mensyaratkan:
  `invalid_below < entry_zone[0]`.
- Invalidation yang berada di dalam entry zone menghasilkan
  `INVALID_TRADE_PLAN` dan `sendable=false`.


## Patch 3.3.11 — Main lane observability

- Progress terminal memisahkan counter Main dan Pump.
- Main mencatat `selected`, `attempted`, `evaluated`, `matched`,
  `no_lane_match`, dan `errors`.
- Hasil final mencatat `sendable`, `risk`, `blocked_rr`, dan
  `ready_signal` per lane.
- Main risk dan blocked R:R ditampilkan sebagai tabel beserta alasan.
- `hasil_scan_metrics_v3_3.json` menjadi artifact audit canonical.
- `scan_progress_v3_3.json` memuat counter Main/Pump selama scan.


## Patch 3.3.12 — Responsive Pump table

- Default Pump output sekarang menggunakan dua tabel:
  Trade Plan dan Market Context.
- Terminal sempit otomatis menggunakan stacked cards.
- Full legacy table tetap tersedia dengan
  `--pump-table-mode full`.
- `--pump-table-mode auto` hanya memakai full table pada terminal
  minimal 190 kolom.
- Memperbaiki crash jalur FINALIZING karena parameter
  `scan_metrics` tidak dikirim.
- Test streaming lama diperketat agar exception di background thread
  benar-benar menggagalkan test.


## Patch 3.3.13 — Historical READY state machine

Historical single-symbol replay with `--as-of` and `--replay-hours`
now executes the same canonical readiness contract for Main and Pump:

`WAIT_TRIGGER -> WAIT_RETEST_AFTER_CHASE -> READY_SIGNAL -> outcome`

Terminal no-READY states are explicit:

- `INVALID_BEFORE_READY`
- `PUMP_COMPLETED_BEFORE_READY`
- `EXPIRED_NO_READY`
- `EXPIRED_WAIT_RETEST`

A historical READY contains plan TTL, closed-15M readiness provenance,
one-minute peak proof, severe-chase proof, and ordered stop/TP1 outcome.

Example:

```bash
python coin_screener_v3_3.py \
  --symbol MIRAUSDT \
  --as-of 2026-07-21T22:47:40Z \
  --pump-only \
  --replay-hours 12 \
  --output-dir output_mira_replay \
  --log-level INFO

python scripts/validate_historical_ready.py \
  output_mira_replay/hasil_historical_replay_v3_3.json
```


## Patch 3.3.14 — Live/replay parity

- Replay evaluates the latest closed trigger candle at detection.
- Trigger timeframe is mode-specific and shared by live plus replay.
- Detection execution price uses last aggTrade or closed 1m fallback.
- Pre-detection lows no longer invalidate a newly created plan.
- Pre-detection TP1 remains a strict late-pump block.
- Partial ready minute is reconstructed from post-READY aggregate trades.
- Use `scripts/replay_acceptance_cohort_v3314.sh` for the mandatory cohort.


## Patch 3.3.15 — Pandas/NumPy timedelta compatibility

- Menghapus `pd.Timedelta(<generic string>)` dari historical replay.
- Durasi trigger sekarang direpresentasikan sebagai integer nanosecond
  dan dikonversi memakai `pd.to_timedelta(..., unit="ns")`.
- Regression guard memeriksa seluruh modul runtime, bukan hanya
  `engine.py`.
- Verification tetap menjalankan seluruh test dengan
  `error::DeprecationWarning`.
- Live/replay parity v3.3.14 tidak diubah.


## Patch 3.3.16 — Structural invalidation and continuation reclaim

- Main invalidation prefers HTF support over the nearest 1H EMA.
- Minimum invalidation distance is volatility-adaptive through ATR.
- Main TP1 uses the first known structural target satisfying both
  minimum 4% and minimum 2R.
- Added `CONTINUATION_RECLAIM`:
  EMA13 hold, rising EMA13, higher low, contracting sell volume,
  micro-LH reclaim, at least 4% room, and extension gating.
- Added `STOP_FIRST` recovery proof without rewriting stopped trades
  as winners.
- Cohort output separates structural acceptance, target-first quality,
  and full-cohort acceptance.


## Patch 3.3.17 — Continuation trigger and replay maturity

- Continuation trigger and entry zone use micro-LH.
- Closed 5m must reclaim micro-LH before READY.
- Weak flow/HTF continuation records become `WAIT_TRIGGER_RISK`.
- Main risk and TP1 are capped per mode.
- TP1, TP2, TP3 are strictly ascending.
- Incomplete replay windows become `PENDING_INCOMPLETE_WINDOW`.
- Cohort separates pass, confirmed fail, and pending.


## Patch 3.3.18 — Terminal versus pending accounting

- `TARGET_FIRST` remains terminal success even when the requested replay
  window extends beyond available data.
- `STOP_FIRST` remains terminal failure under the same condition.
- Only `PENDING_INCOMPLETE_WINDOW` is pending.
- Window completeness remains diagnostic metadata and cannot override a
  terminal outcome.
- Strategy, trigger, invalidation, risk caps, and targets are unchanged
  from v3.3.17.


## Patch 3.3.19 — Cohort and Main accounting consistency

- Confirmed terminal failures take precedence over pending window
  maturity in the full-cohort verdict.
- Pending count remains visible and never hides a confirmed failure.
- Main `BLOCKED_TRADE_PLAN` records are no longer counted as Main risk.
- Metrics separate `blocked_trade_plan` and `blocked_rr`.
- Terminal output and JSON/CSV artifacts use the same classification.
- Legacy combined blocked artifacts remain available.
- Trading strategy and trade-plan behavior are unchanged.


## Patch 3.3.20 — Dynamic Main universe and Pump promotion

- Main Core no longer uses only the static USD 2,000,000 admission gate.
- Core threshold is the exact nearest-rank 60th percentile of eligible
  Spot-USDT quote volume, bounded by a USD 750,000 safety floor.
- Pump candidates outside Main Core can enter Main through an explicit
  promotion gate covering liquidity, trade count, spread, plan geometry,
  room to TP1, sendability, and anti-chase.
- Shared Pump 1D/4H/1H history is loaded at Main depth; a promoted symbol
  fetches only the missing 15M frame.
- Every Main record carries admission provenance.
- Universe and promotion counters are emitted to metrics and a dedicated
  JSON artifact.
- STOP_FIRST forensic artifacts are generated by the cohort script.
- Main/Pump strategy rules and mandatory replay acceptance are unchanged.


## Patch 3.3.21 — ZKC/ZAMA trigger ownership and phase control

- Main READY requires the trigger contract owned by its selected mode.
- Pullback revalidation recomputes the closed 15m pullback trigger.
- Continuation keeps the micro-LH reclaim contract.
- Recent 15m phase blocks late `POST_PUMP_RETRACE` READY records.
- Live `before_pump_complete` is `null/UNPROVEN_LIVE`.
- Historical replay remains the only authority for before-pump proof.
- Added `INITIAL_IMPULSE_15M` watch/retest lane.
- Added ZKC and ZAMA replay validation scripts.


## Patch 3.3.22 — replay discovery and early Pullback execution

- Historical single-symbol replay always emits a decision artifact.
- No-candidate checkpoints include exact lane blockers.
- Pullback remains a 15m setup but executes on a closed 5m EMA13 or
  micro-LH reclaim/acceptance.
- Impulse episodes persist for 96 closed 15m candles (24 hours).
- ZKC/ZAMA acceptance uses a checkpoint sweep and fails closed.
- Empty historical replay still writes a deterministic JSON artifact.


## Patch 3.3.23 — acceptance harness bootstrap

- Fixed direct imports from scripts executed outside the package root.
- Added root `sys.path` bootstrap and wrapper `PYTHONPATH` export.
- Added external-CWD subprocess regression tests.
- Trading and replay domain logic are unchanged from v3.3.22.

## Patch 3.3.24 — production-path acceptance closure

- ZKC/ZAMA sweep memakai jalur produksi Pump → promotion → Main, bukan Main-only shortcut.
- Historical promotion memakai threshold/core membership/ticker/spread dari artifact checkpoint exact. Spread historis tidak diperkirakan dari candle.
- Artifact checkpoint menyimpan trade reference, plan status/blockers, risk, TP1, R:R, entry zone, invalidation, targets, trigger source, peak, dan drawdown.
- Validator memilih progres tertinggi: READY → WAIT_TRIGGER → WAIT_RETEST → BLOCKED_TRADE_PLAN → lane eligible/reject → universe reject.
- MITO replay menyimpan forensic trigger 5m/15m dan urutan TP1/invalidation touch.
- `BLOCKED_TRADE_PLAN` tanpa alasan adalah hard failure.
- Pemeriksaan late READY menggunakan canonical TP1 dari actual execution checkpoint setelah revalidation.

Local verification:

```bash
bash scripts/verify_v3324.sh
```

Capture admission evidence untuk checkpoint baru:

```bash
python scripts/capture_admission_evidence_v3324.py \
  --symbols ZKCUSDT,ZAMAUSDT \
  --output admission_evidence_v3324.json \
  --append
```

Historical ZKC/ZAMA acceptance:

```bash
ADMISSION_EVIDENCE_V3324=admission_evidence_v3324.json \
  bash scripts/replay_zkc_zama_v3324.sh
```

Tanpa exact admission artifact, replay promotion sengaja fail-closed dan tidak boleh diklaim PASS.


## Patch 3.3.31 — Recency-aware SMC, S&R zones, gainer diagnostics, and Telegram

The v3.3.31 release changes the final READY contract. It adds a point-in-time
Support/Resistance zone engine and makes current SMC direction a fail-closed
execution gate. Existing risk and TP caps are unchanged.

Key behavior:

```text
confirmed pivot/Donchian S&R zones
ATR-normalized zone width and buffered breaks
unique touch/sweep episodes and role reversal
nearest-resistance room gate (minimum 4%)
recency-aware CHoCH/BOS retirement
SMC structure score 0–5
execution-readiness score 0–5
WAIT_FRESH_BULLISH_STRUCTURE on directional conflict
WAIT_RESISTANCE_BREAK_RETEST when nearby resistance leaves insufficient room
non-production top-gainer diagnostic admission
```

New diagnostic outputs:

```text
hasil_gainer_diagnostic_v3_3.json
hasil_gainer_diagnostic_v3_3.csv
```

Telegram private Spot group setup:

```bash
cp .env.example .env
chmod 600 .env
nano .env
python scripts/test_telegram_v3331.py
```

Variables:

```text
TELEGRAM_BOT_TOKEN
TELEGRAM_CHAT_ID
TELEGRAM_MESSAGE_THREAD_ID        optional
SCREENER_TELEGRAM_NOTIFY_READY=1
SCREENER_TELEGRAM_NOTIFY_SMC_SHADOW=1
```

Shadow acceptance:

```bash
scripts/run_shadow_v3331.sh \
  --duration-hours 24 \
  --interval-minutes 15 \
  --output-root shadow_acceptance_v3331

python scripts/smc_shadow_report_v3331.py \
  --shadow-root shadow_acceptance_v3331 \
  --output smc_shadow_report_v3331.json
```

Persistent state to back up during VPS migration:

```text
.screener_state/lifecycle_store_v3331.json
.screener_state/telegram_delivery_v3333.json
shadow_acceptance_v3331/
```

See `SMC_SNR_V3331.md`, `V3331_IMPLEMENTATION_REPORT.md`, and
`V3331_VPS_ACCEPTANCE.md` before enabling production use.
