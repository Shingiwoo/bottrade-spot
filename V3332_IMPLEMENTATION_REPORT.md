# Coin Screener v3.3.32 — Implementation Report

## Scope

v3.3.32 memperbaiki kasus COTIUSDT: discovery, SMC, dan S&R sudah menemukan struktur sebelum pump, tetapi kandidat berhenti pada `LANE_ELIGIBILITY_GATE` sebagai diagnostic-only record.

## Perubahan runtime

1. **Lane `PRE_PUMP_STRUCTURE_ARMED`**
   - promosi narrow dari gainer diagnostic ke Main;
   - status baru `PRE_PUMP_WATCH`;
   - `WAIT_TRIGGER` hanya jika S&R room minimal 4%.

2. **Fail-closed structure gate**
   - fresh setup bullish CHoCH→BOS wajib;
   - latest internal bearish memblokir;
   - SMC final direction gate wajib pass;
   - post-pump retrace wajib rearm, tidak boleh memakai evidence bullish lama.

3. **Closed-candle trigger contract**
   - timeframe 5M;
   - reclaim/BOS reference, bullish candle, EMA13 acceptance, micro break, dan volume reacceleration;
   - diagnostic promotion tidak pernah langsung menjadi READY.

4. **Trade-plan integrity**
   - lower-timeframe structural invalidation tetap authoritative;
   - risk/TP caps tidak dilonggarkan;
   - plan `complete` dihitung ulang setelah entry-zone adjustment;
   - invalidation di atas entry zone menurunkan status ke `PRE_PUMP_WATCH`.

5. **Telegram**
   - canonical store default `.screener_state/telegram_delivery_v3332.json`;
   - state schema 1.1 menyimpan `delivered_at` dan `material_state`;
   - non-READY fingerprint tidak berubah hanya karena `plan_generation_id` baru;
   - run-local output diubah menjadi `telegram_scan_summary_v3332.json` dengan `delivered_count`.

6. **Shadow observability**
   - counts diagnostic promotions, `PRE_PUMP_WATCH`, and pre-pump `WAIT_TRIGGER`;
   - preserves SMC conflict, S&R room-block, conversion, and outcome metrics.

7. **Migration**
   - ready/lifecycle v3.3.31 dapat digabung ke v3.3.32;
   - `runs.jsonl` dan Telegram fingerprint lama tidak digabung;
   - source shadow dan Telegram store diarsipkan.

## Local verification

```text
VERSION=3.3.32
PYTHON_COMPILE=PASS
BASH_SYNTAX=PASS
UNIT_TEST_SUITE=264_PASS
COTI_PRE_PUMP_PROMOTION=PASS
COTI_BEARISH_INTERNAL_REJECTION=PASS
COTI_POST_PUMP_REARM_GUARD=PASS
```

Mock failure logs `indicator failed` dan `ticker down` merupakan negative-path test evidence; suite tetap harus berakhir `OK`.

## Non-claims

Local verification tidak membuktikan:

- exact live COTI READY timing;
- future profitability;
- 24-hour gainer recall;
- network Telegram delivery;
- episode-control exchange replay.

Status release tetap `DOMAIN_ACCEPTANCE_PENDING` sampai replay/network/shadow VPS selesai.
