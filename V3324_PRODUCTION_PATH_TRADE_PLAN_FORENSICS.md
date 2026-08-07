# v3.3.24 — Production Path, Trade-Plan Evidence, dan Replay Forensics

## Status

```text
CODE_FIX=IMPLEMENTED
LOCAL_TESTS=PASS
LIVE/HISTORICAL_DOMAIN_ACCEPTANCE=PENDING_EXACT_ADMISSION_ARTIFACT
EXECUTION=OFF
```

## Defect yang ditutup

1. Replay ZKC/ZAMA tidak lagi memanggil Main secara terpisah dari jalur produksi.
2. Jalur acceptance sekarang mengikuti:

```text
Pump discovery
→ promotion gate
→ promoted Main evaluation
→ strategy-owned revalidation
→ historical outcome
```

3. Setiap checkpoint menyimpan trade-plan evidence lengkap.
4. Validator memilih checkpoint dengan progres tertinggi, bukan rejection terakhir.
5. Replay MITO menyimpan trigger/touch forensics 5m/15m.
6. `BLOCKED_TRADE_PLAN` wajib mempunyai alasan deterministik.
7. Pemeriksaan pump selesai memakai TP1 canonical dari execution checkpoint bila candidate sudah lolos revalidation.

## Kontrak evidence produksi

Historical Pump→Main promotion memerlukan data yang memang tersedia pada jalur produksi:

- full-market dynamic thresholds;
- core membership;
- exact 24h ticker volume dan trade count;
- exact bid/ask atau spread;
- timestamp checkpoint.

Data spread historis tidak dibuat dari candle atau perkiraan. Tanpa artifact exact, promotion replay berstatus fail-closed dengan `PROMOTION_SPREAD_UNAVAILABLE` / `admission_evidence_exact=false`.

Capture checkpoint baru:

```bash
python scripts/capture_admission_evidence_v3324.py \
  --symbols ZKCUSDT,ZAMAUSDT \
  --output admission_evidence_v3324.json \
  --append
```

Replay acceptance:

```bash
ADMISSION_EVIDENCE_V3324=admission_evidence_v3324.json \
  bash scripts/replay_zkc_zama_v3324.sh
```

## Acceptance wajib

ZKC:

```text
pump_detected=true
promotion_considered=true
promotion_passed=true
main_promoted_match=true
READY_SIGNAL sebelum peak
entry_zone tersedia
invalid_below tersedia
targets tersedia
severe_chase=false
```

ZAMA:

```text
highest progress harus mempertahankan CONTINUATION_RECLAIM evidence
READY tidak boleh diganti oleh rejection checkpoint yang lebih akhir
```

MITO:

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

Global verdict tetap:

```text
historical READY total = 0
→ FAIL_NO_READY_SIGNAL_PRODUCED

historical READY total > 0 tetapi cohort gagal
→ gunakan failure cohort spesifik, bukan FAIL_NO_READY_SIGNAL_PRODUCED
```
