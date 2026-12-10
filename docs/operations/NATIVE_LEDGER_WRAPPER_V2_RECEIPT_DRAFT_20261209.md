# Draf Receipt Kelas D — Deploy Wrapper Scrub v2 (belum dipasang)

**Tanggal:** 2026-12-10 (revisi pemetaan PASS_GROWTH)
**Status:** `DRAFT / NOT DEPLOYED / NO RUNTIME CHANGE`
**Kelas perubahan:** C (perilaku berubah di dalam kontrak wrapper existing) + pemetaan kosakata baru
**Modul:** `scripts/ops/spot_v4_native_ledger_scrub_scheduled_v1.py`
**Unit terdampak:** tidak ada (`spot-v4-native-ledger-scrub-v1.service/.timer` tidak berubah)

---

## 1. SHA yang diuji = yang akan dideploy

| Objek | SHA-256 |
|---|---|
| Berkas repo yang diuji (HEAD `2545e2f`) | `986a098509dabb07c96b9d1d62884bab1bdacf92341315d2871d1313310a5b72` |
| Salinan terpasang SEBELUM deploy (`/usr/local/libexec/...`) | `61f377c62b64f0f420a4d7ccbefbdce49e84ce6f3d3021af25f5d2a047bc9216` |
| Berkas repo lama (= terpasang, C1) | `61f377c62b64f0f420a4d7ccbefbdce49e84ce6f3d3021af25f5d2a047bc9216` |

Commit: `2545e2fd` (di atas `8678587`)
Test: `pytest -q tests/ops/test_spot_v4_native_ledger_scrub_scheduled_v1.py` → **30 passed**.

## 2. Perubahan perilaku (ringkas)

1. Status/reason di luar allowlist → `ALERT` `SCRUB_UNKNOWN_STATUS:*`, termasuk `problems=[]`
   dan rc 0/2. (Celah D1: rc=0 dulu `OK` diam.)
2. `subprocess.TimeoutExpired` ditangkap → `ALERT` `SCRUB_TIMEOUT`; child dibunuh & di-reap
   oleh `subprocess.run(timeout=...)`; timeout dapat dikonfigurasi (`--timeout-seconds`,
   default **600**).
3. Kosakata B2 dipetakan: `PASS_GROWTH` dengan **gap < 30 → OK** dan bukti
   `PASS_GROWTH`/`ANCHOR_STALE:<gap>seg` hanya di field `info` status.json (tanpa notifikasi);
   `PASS_GROWTH` gap >= 30 → WARN `ANCHOR_STALE_DEEP:<gap>seg`; status `ANCHOR_STALE_DEEP`
   → WARN; `ALERT_PREFIX_*`, `ALERT_LEDGER_SHORTER_THAN_ANCHOR`, `ADVANCE_REFUSED_*` → ALERT.
4. Kompatibilitas v1: `INVALID`/`UNAVAILABLE` dengan reason exception bebas tidak berubah;
   ambang `ANCHOR_STALE_DEEP` lama **gap >= 6** tetap untuk keluaran v1; ambang 30 hanya
   untuk status `PASS_GROWTH` dari scrub Tahap 1.
5. Dedup notifikasi: WARN `PASS_GROWTH`/`ANCHOR_STALE` (shallow) tidak pernah menjadi
   REMINDER; transisi shallow WARN→OK **tidak** mengirim RECOVERY. RECOVERY tetap dikirim
   setelah ALERT atau WARN deep (gap >= 30). State notifikasi tetap memakai signature
   level+reasons, jadi field `info` tidak pernah memicu pengiriman.

## 3. Perintah instal (TEKS SAJA — jangan jalankan dari sesi agen)

```bash
NEW=/root/.gh-bottrade-spot/scripts/ops/spot_v4_native_ledger_scrub_scheduled_v1.py
DST=/usr/local/libexec/spot-v4-native-ledger-scrub-scheduled-v1.py
BAK=/usr/local/libexec/spot-v4-native-ledger-scrub-scheduled-v1.py.pre-v2-<ts>

# 1) prasyarat: SHA berkas baru harus sama dengan yang diuji
sha256sum "$NEW"    # harus 986a098509dabb07c96b9d1d62884bab1bdacf92341315d2871d1313310a5b72

# 2) backup berverifikasi byte-for-byte
cp -a "$DST" "$BAK"
sha256sum "$DST" "$BAK"   # keduanya harus 61f377c62b64f0f420a4d7ccbefbdce49e84ce6f3d3021af25f5d2a047bc9216

# 3) pasang atomik, pertahankan mode executable
install -m 0755 "$NEW" "$DST.new"
mv "$DST.new" "$DST"
sha256sum "$DST"    # harus 986a098509dabb07c96b9d1d62884bab1bdacf92341315d2871d1313310a5b72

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
{"case": "clean_pass",    "exit": 0, "level": "OK",    "reasons": [], "info": [], "notification_sent": false}
{"case": "growth_gap3",   "exit": 0, "level": "OK",    "reasons": [], "info": ["PASS_GROWTH", "ANCHOR_STALE:3seg"], "notification_sent": false}
{"case": "growth_gap30",  "exit": 0, "level": "WARN",  "reasons": ["ANCHOR_STALE_DEEP:30seg"], "info": ["PASS_GROWTH", "ANCHOR_STALE:30seg"], "notification_sent": false}
{"case": "unknown_status","exit": 3, "level": "ALERT", "reasons": ["SCRUB_UNKNOWN_STATUS:BRAND_NEW_STATUS"], "notification_sent": false}
{"case": "timeout",       "exit": 3, "level": "ALERT", "reasons": ["SCRUB_TIMEOUT"], "notification_sent": false}
child_leftover= none
```

## 5. Kriteria sukses / gagal

**Sukses:**
- SHA terpasang = `986a098…`; backup = `61f377c…`.
- Canary `clean_pass` = OK tanpa info, `growth_gap3` = OK dengan info (tanpa notifikasi),
  `growth_gap30` = WARN `ANCHOR_STALE_DEEP:30seg`, status tak dikenal = ALERT,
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
