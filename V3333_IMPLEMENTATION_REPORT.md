# Coin Screener v3.3.33 — Implementation Report

## Scope

Patch ini menindaklanjuti audit 24 jam v3.3.32. Dua READY baru (`LQTYUSDT` dan `FFUSDT`) sama-sama menghasilkan `STOP_FIRST`, tetapi penyebabnya berbeda:

- LQTY melanjutkan penurunan setelah stop; memperlebar stop akan memperbesar kerugian.
- FF juga turun lebih dalam setelah stop, lalu beberapa jam kemudian membentuk pump baru. Pump itu merupakan episode baru dan harus diproses sebagai rearm/generation berikutnya.

Karena itu v3.3.33 tidak menerapkan pelebaran stop universal.

## Perubahan domain

### 1. Support maturity

Role-reversal support hanya menjadi support authoritative setelah:

- `duration_bars >= SNR_ROLE_REVERSAL_MIN_AGE_BARS`; dan
- `touch_episodes >= SNR_ROLE_REVERSAL_MIN_TOUCH_EPISODES`.

Zone baru dengan umur dan touch nol tetap disimpan sebagai `nearest_support_candidate`, tetapi tidak dapat membentuk READY.

### 2. Premium retest

`PRE_PUMP_STRUCTURE_ARMED + PREMIUM_ZONE` sekarang menghasilkan `WAIT_RETEST`. READY memerlukan touch/retest terhadap support dan candle tertutup yang kembali diterima di atas zone/EMA13.

### 3. Risk geometry

Invalidasi pre-pump dihitung di bawah support matang menggunakan buffer terbesar dari:

- ATR;
- spread; dan
- minimum persentase dari support/entry-low.

Setup diblok bila invalidasi yang aman membuat risiko melebihi batas mode. Ini mencegah dua kegagalan ekstrem: stop terlalu rapat dan stop terlalu lebar.

### 4. Gainer persistence

State baru `.screener_state/gainer_persistence_v3333.json` menyimpan:

- ranking antarscan;
- consecutive scans;
- perubahan 24 jam;
- akselerasi perubahan;
- harga dan return antarscan.

Kandidat pertama tetap terlihat sebagai watch, tetapi promosi dapat menunggu observasi kedua.

### 5. Post-stop rearm

Lifecycle baru:

```text
READY generation 1
→ STOP_FIRST / SIGNAL_INVALIDATED
→ cooldown
→ WAIT_REARM_STRUCTURE
→ fresh base + higher low + EMA13 hold
→ READY generation 2
```

Plan terminal yang sama tidak boleh hidup kembali. Rearm harus memakai `plan_generation_id` baru dan membawa parent plan.

### 6. Canonical READY

`hasil_ready_signal_v3_3.json` dan `ready_signal_stream_v3_3.jsonl` sekarang memakai satu object flat per signal. Field utama:

- `signal_id`;
- `state_key`;
- `plan_generation_id`;
- `signal_generation`;
- `parent_plan_generation_id`;
- `entry_reference` dan `entry_reference_type`;
- `entry_zone` dan `invalid_below`;
- `tp1`, `tp2`, `tp3`, `targets`;
- `planned_rr`.

Tidak ada nested duplicate `canonical_signal` pada artifact READY.

### 7. Telegram event routing

Satu bot dapat diarahkan ke topic atau chat terpisah:

- WATCH;
- READY;
- EXECUTION;
- OUTCOME;
- INVALID;
- SYSTEM.

State v1.2 tetap flat dan backward-compatible. Record lama dipertahankan; tidak ada penghapusan fingerprint.

### 8. Shadow outcome

Shadow v3.3.33 menggunakan state baru dan tidak mengimpor `ready_state` lama. Report memisahkan current window dan historical, serta menambahkan:

- MFE/MAE sebelum event;
- waktu menuju event;
- post-stop low/high;
- recovery ke entry;
- target level setelah stop;
- klasifikasi `STOP_CONTINUED_DOWN`, `STOP_THEN_REBOUND_ENTRY`, atau `STOP_THEN_TARGET_LEVEL`.

## Batasan

- Tidak ada live/paper order executor dalam paket ini.
- Event execution/outcome Telegram hanya dikirim oleh shadow/paper lifecycle producer.
- Patch belum production-final sampai shadow baru memperoleh sampel current-window yang cukup.
