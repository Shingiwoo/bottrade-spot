# Draf Receipt Kelas D — Deploy Wrapper Scrub v2 (belum dipasang)

**Tanggal:** 2026-12-09
**Status:** `DRAFT / NOT DEPLOYED / NO RUNTIME CHANGE`
**Kelas perubahan:** C (perilaku berubah di dalam kontrak wrapper existing) + pemetaan kosakata baru
**Modul:** `scripts/ops/spot_v4_native_ledger_scrub_scheduled_v1.py`
**Unit terdampak:** tidak ada (`spot-v4-native-ledger-scrub-v1.service/.timer` tidak berubah)

---

## 1. SHA yang diuji = yang akan dideploy

| Objek | SHA-256 |
|---|---|
| Berkas repo yang diuji (HEAD `8678587`) | `9f0304df7fb5d1e0be6ab118780b08805950f33e0366e4a20be6f7c02ea40682` |
| Salinan terpasang SEBELUM deploy (`/usr/local/libexec/...`) | `61f377c62b64f0f420a4d7ccbefbdce49e84ce6f3d3021af25f5d2a047bc9216` |
| Berkas repo lama (= terpasang, C1) | `61f377c62b64f0f420a4d7ccbefbdce49e84ce6f3d3021af25f5d2a047bc9216` |

Commit: `86785873314a97fd2bef207d5c11f7320850dc9e`
Test: `pytest -v tests/ops/test_spot_v4_native_ledger_scrub_scheduled_v1.py` → **25 passed**.

## 2. Perubahan perilaku (ringkas)

1. Status/reason di luar allowlist → `ALERT` `SCRUB_UNKNOWN_STATUS:*`, termasuk `problems=[]`
   dan rc 0/2. (Celah D1: rc=0 dulu `OK` diam.)
2. `subprocess.TimeoutExpired` ditangkap → `ALERT` `SCRUB_TIMEOUT`; child dibunuh & di-reap
   oleh `subprocess.run(timeout=...)`; timeout dapat dikonfigurasi (`--timeout-seconds`,
   default **600**).
3. Kosakata B2 dipetakan: `PASS_GROWTH`/`ANCHOR_STALE_DEEP` → WARN; `ALERT_PREFIX_*`,
   `ALERT_LEDGER_SHORTER_THAN_ANCHOR`, `ADVANCE_REFUSED_*` → ALERT.
4. Kompatibilitas v1: `INVALID`/`UNAVAILABLE` dengan reason exception bebas tidak berubah;
   ambang `ANCHOR_STALE_DEEP` lama **gap >= 6** tetap untuk keluaran v1; ambang 30 hanya
   untuk status `ANCHOR_STALE_DEEP` dari scrub Tahap 1.

## 3. Perintah instal (TEKS SAJA — jangan jalankan dari sesi agen)

```bash
NEW=/root/.gh-bottrade-spot/scripts/ops/spot_v4_native_ledger_scrub_scheduled_v1.py
DST=/usr/local/libexec/spot-v4-native-ledger-scrub-scheduled-v1.py
BAK=/usr/local/libexec/spot-v4-native-ledger-scrub-scheduled-v1.py.pre-v2-<ts>

# 1) prasyarat: SHA berkas baru harus sama dengan yang diuji
sha256sum "$NEW"    # harus 9f0304df7fb5d1e0be6ab118780b08805950f33e0366e4a20be6f7c02ea40682

# 2) backup berverifikasi byte-for-byte
cp -a "$DST" "$BAK"
sha256sum "$DST" "$BAK"   # keduanya harus 61f377c62b64f0f420a4d7ccbefbdce49e84ce6f3d3021af25f5d2a047bc9216

# 3) pasang atomik, pertahankan mode executable
install -m 0755 "$NEW" "$DST.new"
mv "$DST.new" "$DST"
sha256sum "$DST"    # harus 9f0304df7fb5d1e0be6ab118780b08805950f33e0366e4a20be6f7c02ea40682

# 4) TIDAK ada perubahan unit/timer; jangan restart/enable apa pun.
```

Backup `$BAK` adalah titik rollback satu langkah; jangan dihapus sampai canary lulus.

## 4. Canary (notifier palsu, tanpa jaringan)

Jalankan wrapper **dari repo** terhadap release root palsu yang menjalankan scrub palsu
(keluaran JSON tersimpan), dengan `--no-notify`, state-dir di `/var/tmp`:

```bash
/usr/bin/python3 /root/.gh-bottrade-spot/scripts/ops/spot_v4_native_ledger_scrub_scheduled_v1.py \
  --root /tmp/canary/ledger --anchor-dir /tmp/canary/anchors \
  --state-dir /tmp/canary/state --release-root /tmp/canary/rel \
  --no-notify --timeout-seconds 1
```

Harness yang dipakai sesi ini: `/var/tmp/ledger_next2_<ts>/c4_canary.py` (dihapus setelah
bukti dicatat). Hasil persis:

```
{"case": "clean_pass",    "exit": 0, "level": "OK",    "reasons": [], "notification_sent": false}
{"case": "pass_growth",   "exit": 0, "level": "WARN",  "reasons": ["PASS_GROWTH", "ANCHOR_STALE:3seg"], "notification_sent": false}
{"case": "unknown_status","exit": 3, "level": "ALERT", "reasons": ["SCRUB_UNKNOWN_STATUS:BRAND_NEW_STATUS"], "notification_sent": false}
{"case": "timeout",       "exit": 3, "level": "ALERT", "reasons": ["SCRUB_TIMEOUT"], "notification_sent": false}
child_leftover= none
```

## 5. Kriteria sukses / gagal

**Sukses:**
- SHA terpasang = `9f0304df…`; backup = `61f377c…`.
- Canary `clean_pass` = OK, `pass_growth` = WARN, status tak dikenal = ALERT,
  timeout = ALERT `SCRUB_TIMEOUT`, tidak ada child tertinggal.
- `notification_sent=false` pada semua canary.
- Satu run terjadwal berikutnya (`03:17 ± 10 menit`) menghasilkan status yang sama seperti
  scrub v1 (OK atau `ANCHOR_STALE`) — tidak ada ALERT baru.

**Gagal → rollback segera:**
- SHA tidak cocok, canary menyimpang, ada notifikasi tak terduga, atau status berubah
  menjadi ALERT pada scrub v1 yang bersih.

## 6. Rollback satu langkah

```bash
cp -a /usr/local/libexec/spot-v4-native-ledger-scrub-scheduled-v1.py.pre-v2-<ts> \
      /usr/local/libexec/spot-v4-native-ledger-scrub-scheduled-v1.py
sha256sum /usr/local/libexec/spot-v4-native-ledger-scrub-scheduled-v1.py
# harus 61f377c62b64f0f420a4d7ccbefbdce49e84ce6f3d3021af25f5d2a047bc9216
```

Tidak ada unit/timer/anchor/ledger yang perlu diubah saat rollback.

## 7. Urutan lanjutan

1. **Deploy wrapper v2** (receipt ini) — target ≈ 2026-12-20.
2. Verifikasi satu siklus terjadwal bersih.
3. **Scrub Tahap 1** (anchor v1 apa adanya + GUARD ADVANCE) — sesi kode terpisah;
   target ≈ 2027-01-10. Lihat desain §3a.
4. **Kapasitas 2048** — target ≈ 2027-02-05 (alarm 410 paling awal 2027-03-06).

Jangan men-deploy scrub Tahap 1 sebelum wrapper v2 terbukti aktif: scrub baru di bawah
wrapper lama bisa `OK` diam untuk status baru dengan `problems=[]` dan rc=0.
