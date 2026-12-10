# Runbook Restore — Native WATCH Ledger (v2)

**Model:** `SPOT_V4_NATIVE_LEDGER_RESTORE_RUNBOOK_V2`
**Tanggal:** 2026-12-09
**Menggantikan:** v1 (2026-12-09) — lihat §14 untuk diff ringkas
**Status:** `OPERATIONS / MANUAL / NEEDS OPERATOR AUTHORIZATION`
**Ruang lingkup:** memulihkan berkas native (`native_pattern_lane_watch_receipts.part-*.jsonl`, aktif `native_pattern_lane_watch_receipts.jsonl`, dan isi `native_ledger_meta/`) dari salinan backup ke direktori ledger native. Tidak menyentuh trading, READY/PAPER/Telegram/BE/LIVE, atau strategi.

> **Peringatan:** restore adalah operasi tulis pada data otoritatif. Jangan pernah menimpa ledger live secara langsung. Kerjakan di staging pada **filesystem yang sama**, verifikasi, lalu tukar **hanya berkas native** per-berkas saat writer benar-benar berhenti.

**Label yang dipakai di setiap bagian:**
- `[SANDBOX-TESTED]` — diuji end-to-end pada salinan di `/var/tmp` (bukti §12).
- `[BELUM-DIUJI-PRODUKSI]` — prosedur belum pernah dijalankan pada data produksi.
- `[TIDAK-DIUJI]` — langkah butuh jendela operator (stop/start unit produksi); tidak dijalankan agen.

---

## 0. Prasyarat `[SANDBOX-TESTED sebagian]`

- [ ] Otorisasi operator tertulis (tiket/telegram) untuk restore.
- [ ] Backup terverifikasi (§2) berisi:
  - `native_pattern_lane_watch_receipts.part-000001.jsonl` … `part-NNNNNN.jsonl`
  - `native_pattern_lane_watch_receipts.jsonl` (aktif)
  - manifest backup (`native_ledger_meta/segment_manifest.json`) **sebagai bukti**, bukan untuk dipasang
- [ ] Path ledger live: `/var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_opportunity_v1`
- [ ] Ruang disk: **minimal 3× ukuran backup** pada filesystem yang sama (staging + salinan native lama + margin). Pada 82 segmen ukuran native ±655 MB → siapkan ≥2,0 GB bebas. Cek dengan `df -hT <parent-ledger>`.
- [ ] Staging **wajib** di filesystem yang sama dengan ledger (`findmnt -T`), mis. `/var/lib/bottrade-spot-s8/bs/research/.restore-<ts>`; `rename()` antar-filesystem akan gagal.
- [ ] Akses root (berkas `spotv4bs:spotv4bs`, mode 600; meta 700).
- [ ] Catat waktu mulai, host, path backup, `sha256` manifest backup.
- [ ] Perkiraan durasi (terukur pada 82 segmen, §12): re-seal **15,4 s**, scrub penuh **9,4 s**. Proyeksi 512 segmen dari benchmark A4c: re-seal ±96 s (0,19 s/segmen), scrub ±25–60 s (0,12–0,19 s/segmen). Tambahkan waktu salin disk.
- [ ] **Batas anchor v1:** anchor hanya berkomitmen pada `manifest_sha256` seluruh array, bukan per-segmen. Perbandingan §2/§5 karena itu tidak membuktikan prefix secara independen; v2 (belum diimplementasikan) yang akan menutup batas ini.

## 1. Quiesce writer `[TIDAK-DIUJI — butuh jendela operator]`

Writer native berjalan di bawah flock pemilik Opportunity pada `.stage_provenance.lock`. Restore tidak boleh berjalan saat writer aktif.

Pemicu yang harus dihentikan (hasil audit 9 Des 2026):

| Unit | Peran | Jadwal |
|---|---|---|
| `spot-v4-unified-bs-v1.timer` → `.service` | **satu-satunya penulis** ledger native (append/rotasi) | tiap ±5 menit |
| `spot-v4-native-ledger-scrub-v1.timer` → `.service` | scrub read-only terjadwal | harian 03:17 ± 10 menit |
| `spot-v4-dev-sonar-fresh.service` | hanya **membaca** `latest.json` (non-native); tidak menulis ledger | — |

1. Catat keadaan sebelumnya agar dapat dipulihkan **persis**:
   ```bash
   systemctl is-enabled spot-v4-unified-bs-v1.timer spot-v4-native-ledger-scrub-v1.timer
   systemctl is-active  spot-v4-unified-bs-v1.timer spot-v4-native-ledger-scrub-v1.timer
   ```
   Simpan keluaran di receipt. Jangan mengubah enable/disable permanen; §9 harus mengembalikan keadaan ini.
2. Hentikan **semua timer pemicu**, lalu unit yang sedang berjalan:
   ```bash
   systemctl stop spot-v4-unified-bs-v1.timer spot-v4-native-ledger-scrub-v1.timer
   systemctl stop spot-v4-unified-bs-v1.service spot-v4-native-ledger-scrub-v1.service
   ```
3. Pastikan tidak ada pemegang flock (lock pemilik ada di dalam direktori ledger):
   ```bash
   fuser -v /var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_opportunity_v1/.stage_provenance.lock
   ```
   `fuser` harus tidak menampilkan PID. Jika ada, **berhenti** dan tunggu/eskalasi.
4. Jangan membuat mekanisme lock baru. Operasi manual yang menulis ledger harus memakai flock yang sama.

## 2. Verifikasi backup sebelum restore `[SANDBOX-TESTED]`

Di direktori backup:

```bash
cd <backup-dir>
sha256sum native_pattern_lane_watch_receipts.part-*.jsonl > /tmp/restore-backup.sha256
sha256sum native_pattern_lane_watch_receipts.jsonl >> /tmp/restore-backup.sha256
wc -l /tmp/restore-backup.sha256
```

- Bandingkan tiap `sha256` dengan **manifest backup** (§5) **dan** dengan manifest/anchor produksi terakhir yang diketahui. Catat secara eksplisit bahwa anchor v1 hanya hash keseluruhan manifest (lihat §0).
- **Berhenti** bila ada perbedaan, segmen hilang, atau nomor segmen tidak berurutan 1..N.
- Verifikasi ini **wajib selesai sebelum** §5 (re-seal). Re-seal menulis ulang `sealed_at`, sehingga `manifest_sha256` baru tidak lagi bisa dibandingkan dengan arsip; yang harus cocok adalah `sha256` **isi tiap segmen**.
- Periksa aktif tidak berakhir dengan baris robek:
  `tail -c 1 native_pattern_lane_watch_receipts.jsonl | od -An -c` → harus `\n`.

### 2a. Aturan wajib bila backup LEBIH PENDEK dari anchor `[SANDBOX-TESTED — lihat §12 L5]`

Bandingkan `segment_count` backup dengan `segment_count` anchor aktif
(`/mnt/spot/research/ops_audit_receipts/native-ledger-manifest-anchor.json`).

- Jika `segment_count(backup) < segment_count(anchor)`:
  1. **BERHENTI.** Jangan staging, jangan tukar, jangan advance.
  2. Arsipkan anchor lama lebih dulu (salin, jangan timpa):
     `cp -a <anchor> <anchor>.pre-restore-<ts>`.
  3. Minta **pengakuan tertulis operator** di receipt Class C: jumlah record dan rentang waktu yang hilang (hitung dari manifest backup vs anchor: `sealed_record_count`/`record_count`), serta alasan restore.
  4. Baru lanjut; kehilangan tidak boleh dilegitimasi diam-diam.
- **Temuan terukur (L5):** `--advance-anchor` v1 **menerima diam-diam** ledger yang lebih pendek (tidak ada pembanding magnitude, hanya `ANCHOR_MISMATCH`). Scrub Tahap 1 menggantinya dengan `ADVANCE_REFUSED_LEDGER_SHORTER` kecuali diberi `--acknowledge-loss` + `--loss-reason`. Aturan di atas tetap wajib sebagai kontrol operator, bukan pengganti guard.

### 2b. Gerbang sha256 sebelum `--acknowledge-loss` `[SANDBOX-TESTED logika]`

`--acknowledge-loss` hanya boleh dipakai setelah **tiga** pembandingan ini dicatat di receipt,
berurutan, sebelum re-seal dan sebelum swap:

1. **Backup vs manifest backup.** `sha256` tiap berkas segmen backup = entri `sha256` di
   `native_ledger_meta/segment_manifest.json` milik backup (bukan hanya `sha256sum` lokal).
2. **Backup vs manifest arsip terakhir.** Bandingkan `sha256` segmen yang beririsan dengan
   salinan manifest arsip (`$A/manual-advance-*-segment_manifest.json`, atau salinan manifest
   di receipt advance/restore sebelumnya). Anchor v1 di `anchors/*.json` **hanya** menyimpan
   `manifest_sha256` agregat + `last_segment_sha256`; ia **tidak** menyimpan `sha256`
   per-segmen. Bila tidak ada salinan manifest arsip, verifikasi yang bisa diklaim hanya:
   `last_segment_sha256` segmen terakhir yang beririsan + `record_count`/`sealed_record_count`.
   Tulis batas ini secara eksplisit; jangan mengklaim verifikasi per-segmen dari anchor v1.
3. **Rekonstruksi loss.** Hitung `N_backup`, `k_anchor`, jumlah segmen hilang (`k-N`), dan
   `sealed_record_count` yang hilang. Angka ini yang masuk `--loss-reason`.

Bila salah satu pembandingan gagal: **BERHENTI**; itu bukan kehilangan yang disahkan, melainkan
korupsi/salah backup, dan `--acknowledge-loss` tidak boleh menutupinya.

## 3. Restore ke staging (berkas native saja) `[SANDBOX-TESTED]`

```bash
PARENT=/var/lib/bottrade-spot-s8/bs/research
STAGE="$PARENT/.restore-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -m 0750 "$STAGE" "$STAGE/native_ledger_meta"
rsync -a --no-links <backup-dir>/native_pattern_lane_watch_receipts.part-*.jsonl "$STAGE"/
rsync -a --no-links <backup-dir>/native_pattern_lane_watch_receipts.jsonl "$STAGE"/
chown spotv4bs:spotv4bs "$STAGE" "$STAGE"/*.jsonl
chmod 0750 "$STAGE"
chmod 0600 "$STAGE"/*.jsonl
```

- `--no-links` mencegah hardlink silang dari backup `--link-dest`.
- **Jangan** menyalin `native_ledger_meta/` dari backup sebagai state; manifest/indeks dibuat ulang (§5). Simpan manifest backup hanya sebagai bukti pembanding.
- Staging harus berada di filesystem yang sama dengan ledger (§0).

## 4. Verifikasi isi staging `[SANDBOX-TESTED]`

```bash
cd "$STAGE"
sha256sum -c /tmp/restore-backup.sha256     # sesuaikan path bila perlu
```

- Semua segmen harus `OK`.
- Pastikan tidak ada berkas dengan nama di luar pola native.
- Bandingkan jumlah record staging (setelah §5) dengan manifest backup; selisih harus 0.

## 5. Re-seal manifest (di staging) — memakai salinan RILIS BERJALAN `[SANDBOX-TESTED]`

Gunakan **salinan rilis yang sedang berjalan**, bukan HEAD repo:

```bash
REL=/opt/bottrade-spot/releases/eb93c4885e8cd2b136fc2916d23448a85446ea60   # verifikasi dulu
PYTHONPATH="$REL/app" "$REL/venv/bin/python" \
  "$REL/app/scripts/ops/spot_v4_native_ledger_scrub_v1.py" \
  --root "$STAGE" --init-manifest
```

- Prasyarat: §2b sudah lulus. `--init-manifest` **hanya** menulis manifest; jalankan **tanpa** `--anchor-dir` (anchor root path staging berbeda; anchor baru dibuat setelah swap).
- Harus `status=PASS`, `manifest_initialized=true`.
- Catat `segment_count`, `record_count`, durasi.
- Samakan kepemilikan/mode:
  ```bash
  chown -R spotv4bs:spotv4bs "$STAGE/native_ledger_meta"
  chmod 0700 "$STAGE/native_ledger_meta"
  chmod 0600 "$STAGE/native_ledger_meta"/*
  ```
- Bandingkan `sha256` tiap segmen yang tercatat di manifest staging dengan manifest backup; harus identik. `inode`/`mtime_ns` **akan berbeda** (salinan) dan itu wajar — jangan menyalin stat dari manifest lama.

## 6. Scrub pembanding penuh di staging `[SANDBOX-TESTED]`

```bash
PYTHONPATH="$REL/app" "$REL/venv/bin/python" \
  "$REL/app/scripts/ops/spot_v4_native_ledger_scrub_v1.py" --root "$STAGE"
```

- Harus `PASS`, `problems=[]`.
- Jika `INVALID`, **berhenti**; jangan tukar berkas.
- Perbandingan dengan anchor produksi dilakukan setelah swap (§8), karena anchor v1 memaku `ledger_root`.

## 7. Tukar HANYA berkas native (per-berkas, filesystem sama) `[SANDBOX-TESTED]`

**Jangan** menukar seluruh direktori. Direktori, ACL, owner, dan state non-native (`events.jsonl`, `latest.json`, `latest_summary.json`, `rank_changes.jsonl`, `stage_provenance_*`, `.stage_provenance.lock`) tidak boleh berubah.

```bash
LIVE=/var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_opportunity_v1
BACKUP_NATIVE="$PARENT/.restore-native-old-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -m 0750 "$BACKUP_NATIVE" "$BACKUP_NATIVE/meta"

# 1) simpan berkas native lama (rename, inode tetap)
for f in "$LIVE"/native_pattern_lane_watch_receipts.part-*.jsonl "$LIVE"/native_pattern_lane_watch_receipts.jsonl; do
  [ -e "$f" ] || continue
  mv "$f" "$BACKUP_NATIVE"/
done
mv "$LIVE/native_ledger_meta/segment_manifest.json" "$BACKUP_NATIVE/meta"/ 2>/dev/null || true
mv "$LIVE/native_ledger_meta/receipt_index.sqlite3" "$BACKUP_NATIVE/meta"/ 2>/dev/null || true

# 2) pasang berkas native hasil restore (rename, inode & mtime manifest tetap valid)
for f in "$STAGE"/native_pattern_lane_watch_receipts.part-*.jsonl "$STAGE"/native_pattern_lane_watch_receipts.jsonl; do
  mv "$f" "$LIVE"/
done
mv "$STAGE/native_ledger_meta/segment_manifest.json" "$LIVE/native_ledger_meta"/
mv "$STAGE/native_ledger_meta/receipt_index.sqlite3" "$LIVE/native_ledger_meta"/

# 3) pastikan ownership/mode final (chmod/chown tidak mengubah mtime)
chown spotv4bs:spotv4bs "$LIVE"/native_pattern_lane_watch_receipts*.jsonl
chmod 0600 "$LIVE"/native_pattern_lane_watch_receipts*.jsonl
chown spotv4bs:spotv4bs "$LIVE/native_ledger_meta"/*.json "$LIVE/native_ledger_meta"/*.sqlite3
chmod 0600 "$LIVE/native_ledger_meta"/*.json "$LIVE/native_ledger_meta"/*.sqlite3
```

- `$BACKUP_NATIVE` adalah titik rollback satu langkah (§10); jangan hapus sampai §9 selesai.
- Jika ada langkah gagal di tengah, jalankan urutan kebalikan dari `$BACKUP_NATIVE` sebelum melakukan hal lain.
- `receipt_index.sqlite3` adalah cache; boleh tidak ada dan akan dibuat ulang saat writer/append berikutnya.

### 7a. ACL segmen: keputusan penyeragaman ke `0600` `[SANDBOX-TESTED 2026-12-09]`

Temuan `getfacl` produksi 9 Des 2026:

| Berkas | Mode | ACL |
|---|---|---|
| `part-000001…000004` | `640` | `user:sentinelx:r--`, `mask::r--` |
| `part-000065` | **`600`** | **tidak ada ACL** (laporan sebelumnya menyebut 65 ber-ACL; kondisi sekarang `600`) |
| `part-000005…000082` | `600` | tidak ada ACL |
| `.stage_provenance.lock` | `640` | `user:sentinelx:r--` |

**Siapa pemilik ACL:** pemilik berkas `spotv4bs:spotv4bs`; ACL memberi `sentinelx` baca saja.
Grup efektif tetap `---`; `stat` menampilkan `640` karena mask, bukan karena grup.

**Apakah ada pembaca yang bergantung?** Pencarian read-only pada unit/skrip yang sudah
terlihat:

- Unit yang menyebut path ledger native hanya `spot-v4-native-ledger-scrub-v1.service`
  (`User=root`) dan `spot-v4-dev-sonar-fresh.service` (hanya membaca `latest.json`, bukan segmen).
- Tidak ada unit/cron yang berjalan sebagai `sentinelx` dan mereferensikan
  `native_pattern_lane_watch_receipts.part-*` atau direktori ledger.
- Skrip snapshot native (`spot_v4_l0_s8_native_watch_locked_snapshot_v1.py`) berjalan
  sebagai operator/root, bukan `sentinelx`.

**Keputusan:** penyeragaman hasil restore ke `0600` (tanpa ACL) **disengaja**:
writer menerima `0600` (`_regular_sized`), dokumentasi/`L3` drill sudah memakai `0600`, dan
`part-000065` serta 5–82 sudah `0600` di produksi.

**Status bukti pembaca: `BELUM DIKONFIRMASI OPERATOR` (2026-12-09, A5).** Inspeksi read-only:

- `sentinelx` adalah akun layanan nyata: `uid=994`, home `/opt/sentinelx-cloud-core`,
  shell `/bin/false`; proses aktif `sentinelx-cloud-core` (MCP client) dan 14 unit
  `spot-v4-*` berjalan sebagai `User=sentinelx`.
- `sentinelx` adalah anggota grup `bottrade-data` (gid 1001). Ini menjelaskan mengapa ACL
  baca pada segmen 1–4 sebelumnya diberikan.
- **Tidak ada** unit yang berjalan sebagai `sentinelx` dan menyebut path ledger native
  (`spot_v4_unified_opportunity_v1` / `native_pattern_lane_watch_receipts`). Satu-satunya
  unit yang menyebut path itu adalah scrub (`User=root`) dan dev-sonar (`User=root`, hanya
  `latest.json`).
- `lsof -u sentinelx` dan fd proses `sentinelx-cloud-core` **tidak** menunjukkan berkas
  native ledger yang terbuka.
- `atime` segmen-000001 = 2026-12-09 02:55 CET dan lock = 2026-12-06 08:10 CET; `atime`
  bisa berasal dari scrub/backup/`find`, **bukan bukti** pembacaan oleh `sentinelx`.

**Kesimpulan sementara:** tidak ada bukti `sentinelx` membaca segmen native atau lock,
tetapi kepemilikan ACL + keanggotaan grup berarti akses baca **mungkin** dan belum
dikonfirmasi oleh operator. Karena itu:

- Klaim lama "tidak ditemukan pembaca `sentinelx` yang bergantung" **diturunkan** menjadi
  **`BELUM DIKONFIRMASI OPERATOR`**.
- **Minta operator memutuskan** apakah `sentinelx` memang perlu membaca segmen native.
  Bila ya, tambahkan ACL eksplisit **setelah** restore; bila tidak, `0600` tanpa ACL adalah
  keadaan yang benar dan ACL lama sebaiknya tidak dibuat ulang.
- Jangan mengubah ACL produksi dari sesi ini (read-only).

**Konsekuensi:** langkah §7 `chmod 0600` menghapus ACL baca `sentinelx` pada berkas hasil
restore. Ini dicatat di receipt §11. `.stage_provenance.lock` **tidak** disentuh (§7 tidak
menukarnya), sehingga ACL lock tetap seperti semula.

> **Label uji:** keputusan ACL berdasarkan inspeksi produksi read-only + drill L3 sandbox
> (owner/mode `0600` terverifikasi). `[BELUM-DIUJI-PRODUKSI]` untuk restore nyata.

## 8. Anchor setelah restore `[SANDBOX-TESTED dengan scrub Tahap 1]`

Re-seal mengubah `manifest_sha256` (inode/`sealed_at` baru), jadi anchor lama akan
`ANCHOR_MISMATCH`. Ini **diharapkan**, bukan tamper. Urutannya tetap: **sha256 §2b dulu**,
re-seal §5, swap §7, lalu baru anchor.

```bash
# 1) compare-only
PYTHONPATH="$REL/app" "$REL/venv/bin/python" \
  "$REL/app/scripts/ops/spot_v4_native_ledger_scrub_v1.py" --root "$LIVE" \
  --anchor-dir /mnt/spot/research/ops_audit_receipts
# 2) advance (mengarsipkan anchor lama lebih dulu)
PYTHONPATH="$REL/app" "$REL/venv/bin/python" \
  "$REL/app/scripts/ops/spot_v4_native_ledger_scrub_v1.py" --root "$LIVE" \
  --anchor-dir /mnt/spot/research/ops_audit_receipts --advance-anchor
# 3) compare-only: harus PASS
PYTHONPATH="$REL/app" "$REL/venv/bin/python" \
  "$REL/app/scripts/ops/spot_v4_native_ledger_scrub_v1.py" --root "$LIVE" \
  --anchor-dir /mnt/spot/research/ops_audit_receipts
```

- Jika (1) menunjukkan `ALERT_PREFIX_TAMPERED`/`ALERT_PREFIX_MISSING_OR_GAP`/problem data
  selain `ANCHOR_MISMATCH`, **berhenti**. Itu bukan efek re-seal.
- **Jika `segment_count` restore < `segment_count` anchor (L5):** scrub Tahap 1 menolak (2)
  dengan `ADVANCE_REFUSED_LEDGER_SHORTER:<N>/<k>` dan **tidak menulis**. Ulangi hanya setelah
  §2a + §2b selesai dan pengakuan operator tertulis ada. Contoh (satu baris):
  ```bash
  PYTHONPATH="$REL/app" "$REL/venv/bin/python" \
    "$REL/app/scripts/ops/spot_v4_native_ledger_scrub_v1.py" --root "$LIVE" \
    --anchor-dir /mnt/spot/research/ops_audit_receipts --advance-anchor \
    --acknowledge-loss \
    --loss-reason "restore 2026-12-10: backup seg-80 < anchor seg-82; 2 segmen/58 record hilang 2026-12-09T00:00Z..12:00Z; disetujui operator <tiket>"
  ```
  `--loss-reason` wajib memuat: tanggal restore, `N` vs `k`, jumlah segmen/record hilang,
  rentang waktu, dan rujukan persetujuan. Tanpa `--acknowledge-loss`, guard menolak.
- Jika 2 segmen yang sama isinya tapi urutan/`segment_id` berubah, advance juga ditolak
  `ADVANCE_REFUSED_PREFIX_CHANGED`; jangan diberi `--acknowledge-loss` — itu bukan kehilangan,
  melainkan prefix yang berubah (tamper/salah restore).
- `--advance-anchor` harus melaporkan `anchor_advanced=true` dan
  `anchor_previous_archived=<path>`, serta menulis baris `advance-receipts.jsonl`.
- **Bila rilis berjalan masih scrub v1 (Tahap 1 belum terpasang):** (2) tetap menerima ledger
  lebih pendek secara diam-diam. Jangan jalankan (2) pada kondisi itu; selesaikan deploy scrub
  Tahap 1 lebih dulu atau hentikan di §2a.

## 9. Nyalakan writer dan observasi `[TIDAK-DIUJI — butuh jendela operator]`

1. Start unit yang tadi dihentikan, lalu kembalikan timer ke keadaan §1:
   ```bash
   systemctl start spot-v4-unified-bs-v1.service
   systemctl start spot-v4-native-ledger-scrub-v1.timer spot-v4-unified-bs-v1.timer
   systemctl is-enabled spot-v4-unified-bs-v1.timer spot-v4-native-ledger-scrub-v1.timer
   systemctl is-active  spot-v4-unified-bs-v1.timer spot-v4-native-ledger-scrub-v1.timer
   ```
   Bandingkan dengan catatan §1; harus sama persis. Jika timer sebelumnya `disabled`, jangan enable — cukup start service satu kali sesuai prosedur operator.
2. Tunggu satu siklus natural; cek `stage_provenance_cycle_diagnostics.json`:
   `status=PASS_RESEARCH_STAGE_RECEIPT_CYCLE`, `native_watch_appended` > 0 bila ada receipt baru, `native_watch_segment_count` sesuai.
   - **Siklus pertama pasca-restore bisa ±8 detik** (bukan ±5 detik) karena indeks
     `receipt_index.sqlite3` dibangun ulang dari ledger hasil restore. Ini **perilaku normal**,
     bukan kegagalan; siklus berikutnya kembali normal. Jangan menghentikan writer atau
     mengulang restore hanya karena durasi ini. `[SANDBOX-TESTED: L3 append 7,802 s termasuk startup]`
3. Jalankan scrub compare-only sekali lagi → `PASS`.

## 10. Rollback satu langkah `[SANDBOX-TESTED]`

Bila §9 gagal (dengan writer berhenti):

```bash
systemctl stop spot-v4-unified-bs-v1.timer spot-v4-unified-bs-v1.service

# 1) keluarkan berkas hasil restore (rename, jangan hapus)
mkdir -m 0750 "$PARENT/.restore-failed-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -m 0700 "$PARENT/.restore-failed-$(date -u +%Y%m%dT%H%M%SZ)/meta"
for f in "$LIVE"/native_pattern_lane_watch_receipts.part-*.jsonl "$LIVE"/native_pattern_lane_watch_receipts.jsonl; do
  [ -e "$f" ] || continue
  mv "$f" "$PARENT/.restore-failed-$(date -u +%Y%m%dT%H%M%SZ)"/
done
for f in segment_manifest.json receipt_index.sqlite3; do
  [ -e "$LIVE/native_ledger_meta/$f" ] && mv "$LIVE/native_ledger_meta/$f" "$PARENT/.restore-failed-$(date -u +%Y%m%dT%H%M%SZ)/meta/
done

# 2) kembalikan berkas native lama
mv "$BACKUP_NATIVE"/native_pattern_lane_watch_receipts*.jsonl "$LIVE"/
mv "$BACKUP_NATIVE"/meta/segment_manifest.json "$LIVE/native_ledger_meta"/ 2>/dev/null || true
mv "$BACKUP_NATIVE"/meta/receipt_index.sqlite3 "$LIVE/native_ledger_meta"/ 2>/dev/null || true
```

- Anchor: **jangan** advance saat rollback. Anchor lama masih menunjuk data lama; jalankan compare-only untuk memastikan `PASS`.
- Rollback per-berkas mengembalikan inode & mtime lama, sehingga manifest lama kembali valid; ini yang diuji L4 (sha256 seluruh direktori kembali identik).

## 11. Bukti yang harus disimpan `[SANDBOX-TESTED format]`

Receipt Class C di `/mnt/spot/research/ops_audit_receipts/YYYY-MM-DD_M##_C.md` berisi:
- path backup + `sha256` manifest backup + `segment_count`/`record_count` anchor dan backup
- keluaran persis §1 (is-enabled/is-active + `fuser`), §2, §4, §5, §6, §8, §9 (JSON)
- durasi tiap langkah
- jumlah segmen/record sebelum dan sesudah
- nama `$BACKUP_NATIVE` (rollback point), `$STAGE`, `$REL`, dan keputusan operator (termasuk pengakuan §2a bila berlaku)
- Jangan menyalin isi receipt (data pelanggan/rahasia) ke tempat publik.

## 12. Bukti uji sandbox (9 Des 2026) `[SANDBOX-TESTED]`

Uji penuh ada di `test-runs/restore-drill-20261209.json` dan laporan Fase 2–3 v2. Ringkas:

| Uji | Sumber | Hasil |
|---|---|---|
| T5 lama (v1): salin 82 segmen, re-seal, scrub | `/var/tmp/ledger_maint_20261209/t5_full` | 82/82 sha cocok; re-seal **15,413 s**; scrub **9,438 s** PASS |
| L1–L4 (v2): replika direktori, rusak, restore per-berkas, rollback | `/var/tmp/ledger_drill_<ts>` | lihat laporan §5 |
| L5 (v2): ledger 80 segmen vs anchor 82 | sandbox | `--advance-anchor` **menerima** (temuan) |

Jumlah record pada salinan adalah isi saat diambil; ledger live terus bertambah.

## 13. Catatan penting

- **Jangan** restore `segment_manifest.json` atau `receipt_index.sqlite3` sebagai kebenaran; keduanya diturunkan dari data.
- **Jangan** menjalankan `--advance-anchor` sebelum scrub compare-only bersih; kode menolak, tetapi jangan dipaksa.
- **Jangan** mengubah permission menjadi lebih longgar dari `0600`/`0700`; writer gagal `NATIVE_LEDGER_PRIVATE_MODE_REQUIRED`.
- Jika backup berisi >512 segmen, writer menolak `NATIVE_LEDGER_ARCHIVE_SEGMENT_LIMIT`; perlu keputusan operator.
- Anchor v1 tidak bisa membuktikan prefix per segmen. Setelah restore, bukti integritas = sha256 per segmen dari manifest backup + scrub penuh; jangan mengklaim lebih dari itu.

## 14. Diff ringkas v1 → v2

| Butir | v1 | v2 |
|---|---|---|
| Tukar data | `mv` seluruh direktori | rename **per berkas native**; direktori/ACL/state non-native tetap |
| Quiesce | hanya service writer | semua timer pemicu + service + timer scrub; catat is-enabled/is-active; cek flock `.stage_provenance.lock` |
| Scrub | path HEAD repo | **salinan rilis berjalan** (`$REL/app/scripts/ops/...`) |
| Backup < anchor | tidak dibahas | **wajib berhenti** + sha256 §2b + `--acknowledge-loss --loss-reason` + arsip anchor |
| Advance lebih pendek | diterima diam-diam | guard Tahap 1 menolak `ADVANCE_REFUSED_LEDGER_SHORTER` sampai diakui |
| Verifikasi backup | sha256 vs manifest backup | juga vs manifest/anchor produksi terakhir; batas anchor v1 dinyatakan |
| Label uji | tidak ada | `[SANDBOX-TESTED]` / `[BELUM-DIUJI-PRODUKSI]` / `[TIDAK-DIUJI]` per bagian |
| Prasyarat | disk ×2 | disk ≥3×, staging same-fs, estimasi durasi + proyeksi 512 |
| Rollback | `mv` direktori | rename per-berkas simetris, inode/mtime lama kembali |
