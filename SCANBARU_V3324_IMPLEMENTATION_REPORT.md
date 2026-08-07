# Scanbaru v3.3.24 — Implementation and Verification Report

Tanggal: 2026-07-24
Paket sumber: `coin_screener_v3_3_23_hardened_package(1).zip`
Target hasil: `coin_screener_v3_3_24_hardened_package.zip`

## Verdict

```text
VERSION                     = 3.3.24
LOCAL_REGRESSION            = PASS
TEST_COUNT                  = 199
PRODUCTION_PATH_IMPLEMENTED = PASS
TRADE_PLAN_EVIDENCE         = PASS
PROGRESS_SELECTION          = PASS
MITO_FORENSICS_CONTRACT     = PASS
BLOCKER_INVARIANT           = PASS
BINANCE_DOMAIN_ACCEPTANCE   = NOT_RUN_NETWORK_UNAVAILABLE
ZKC_ZAMA_HISTORICAL_ADMISSION = REQUIRES_EXACT_ARTIFACT
```

Status ini tidak mengklaim acceptance domain MIRA/MITO/ZKC/ZAMA yang belum dijalankan terhadap Binance. Sandbox verifikasi tidak dapat me-resolve `api.binance.com`. Selain itu, pembuktian historical Pump promotion ZKC/ZAMA membutuhkan artifact admission exact—termasuk spread, trade count, threshold, dan core membership pada checkpoint produksi—dan tidak boleh diganti estimasi OHLC.

## Pemetaan requirement `scanbaru.md`

### A. Jalur produksi ZKC: Pump → promotion → Main

Implemented:

- `screener_v33/production_path.py`
- `scripts/replay_discovery_sweep_v3324.py`
- `scripts/replay_zkc_zama_v3324.sh`
- `scripts/validate_zkc_zama_v3324.py`

Evidence yang dikeluarkan:

```text
pump_detected
promotion_considered
promotion_passed
main_promoted_match
first_wait_trigger
first_ready
peak_at
lead_time_to_peak
```

Promotion memakai `evaluate_pump_to_main_promotion()` yang sama dengan production logic. Replay tidak membuat shortcut langsung ke Main.

### B. Trade-plan evidence lengkap

Implemented di `screener_v33/trade_plan.py` dan diintegrasikan ke evaluator/replay.

Field canonical:

```text
trade_reference
plan_status
plan_blockers
risk_pct
tp1_pct
reward_risk
entry_zone
invalid_below
targets
trigger_source
recent_peak
drawdown_from_peak
```

### C. Highest-progress checkpoint

Implemented di `screener_v33/acceptance.py` dengan precedence exact:

```text
READY_SIGNAL
> WAIT_TRIGGER
> WAIT_RETEST
> BLOCKED_TRADE_PLAN
> LANE_ELIGIBLE
> LANE_REJECT
> UNIVERSE_REJECT
```

Tie-breaker memakai timestamp UTC deterministik dan lane preference yang eksplisit.

### D. MITO forensics

Implemented di `screener_v33/replay_forensics.py` dan extractor:

- `scripts/extract_mito_forensics_v3324.py`

Field wajib:

```text
detection_at
first_5m_execution_trigger_at
first_15m_trigger_at
tp1_first_touch_at
invalid_first_touch_at
entry_reference
entry_zone
invalid_below
targets
EMA13_5M
micro_lh_5M
trigger_reason
detection_checkpoint_high
tp1_source
first_valid_trigger_close
first_valid_execution_price
```

### E. Blocker invariant

Kontrak:

```text
BLOCKED_TRADE_PLAN -> plan_blockers non-empty
```

Violation menghasilkan:

```text
FAIL_BLOCKED_TRADE_PLAN_WITHOUT_REASON
```

Invariant diuji pada regression suite dan verifier v3.3.24.

## Koreksi penting historical READY

Versi sebelumnya dapat salah menyatakan pump selesai ketika source-plan TP1 lama sudah disentuh sebelum canonical revalidation membentuk trade plan aktual.

v3.3.24 mengubah aturan menjadi:

1. Kandidat direvalidasi pada checkpoint eksekusi aktual.
2. Trade plan canonical dibentuk dari checkpoint tersebut.
3. `READY_SIGNAL` dianggap terlambat hanya bila canonical TP1 untuk keputusan tersebut sudah tersentuh.
4. Source-plan TP1 tetap disimpan sebagai evidence, tetapi tidak boleh membatalkan canonical READY secara keliru.

Ini mempertahankan anti-late-entry tanpa false rejection terhadap continuation valid.

## Exact admission artifact

File contoh:

```text
ADMISSION_EVIDENCE_V3324.example.json
```

Capture live:

```bash
python scripts/capture_admission_evidence_v3324.py \
  --symbols ZKCUSDT,ZAMAUSDT \
  --output admission_evidence_v3324.json
```

Periodic append:

```bash
python scripts/capture_admission_evidence_v3324.py \
  --symbols ZKCUSDT,ZAMAUSDT \
  --output admission_evidence_v3324.json \
  --append
```

Replay exact:

```bash
bash scripts/replay_zkc_zama_v3324.sh \
  --admission-evidence admission_evidence_v3324.json
```

Tanpa artifact exact, promotion replay harus fail-closed. Sistem tidak mengarang historical spread dari candle.

## Local verification

Command:

```bash
bash scripts/verify_v3324.sh
```

Hasil:

```text
VERSION=3.3.24
PROGRESS_SELECTION_CONTRACT=PASS
EXTERNAL_CWD_IMPORTS=PASS
Ran 199 tests
OK
BLOCKED_TRADE_PLAN_INVARIANT=PASS
PASS_V3324_PRODUCTION_PATH_TRADE_PLAN_FORENSICS
```

## Acceptance yang masih wajib dijalankan pada host berinternet

```text
1. MIRA historical replay -> TARGET_FIRST
2. MITO historical replay -> TARGET_FIRST + forensic fields lengkap
3. ZKC exact Pump promotion -> promoted Main READY sebelum peak
4. ZAMA highest-progress evidence -> READY continuation atau blocker exact
5. Global verdict memakai FAIL_NO_READY_SIGNAL_PRODUCED hanya bila READY historical total = 0
```

## Hardened R1 — koreksi verifikasi VPS

Verifikasi pertama pada VPS Python 3.12 dengan dependency lock menemukan lima
konstruksi `pd.Timedelta(minutes=...)` di `tests/test_patch_3324.py`. Ketika
`DeprecationWarning` diperlakukan sebagai error, tiga test v3.3.24 gagal.

Hardened R1 mengganti seluruh konstruksi tersebut dengan
`pd.to_timedelta(value, unit="min")` dan menambahkan AST guard ke
`scripts/verify_v3324.sh` agar pemanggilan deprecated `pd.Timedelta(...)` pada
runtime, script, atau test tidak dapat masuk lagi.

```text
RUNTIME_SOURCE_CHANGED       = NO
STRATEGY_DOMAIN_CHANGED      = NO
TEST_FIXTURE_CHANGED         = YES
VERIFIER_HARDENED            = YES
LOCAL_UNIT_TEST              = 199/199 PASS
DEPRECATION_WARNING_AS_ERROR = PASS
```
