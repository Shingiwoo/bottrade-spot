# Backup Remote Native Ledger — Desain Baru V1

**Model:** `SPOT_V4_NATIVE_LEDGER_BACKUP_REMOTE_V1`
**Tanggal:** 2026-12-11
**Status:** kode + sandbox selesai. **Timer TIDAK aktif** (menunggu operator).

## 1. Ukuran nyata dan proyeksi

Diukur pada 5 segmen produksi terakhir (2026-12-11):

| Segmen | Asli (B) | zstd-3 (B) | zstd-9 (B) |
|---|---:|---:|---:|
| part-000084 | 7.983.414 | 208.829 | 144.685 |
| part-000085 | 7.984.049 | 196.654 | 138.987 |
| part-000086 | 7.988.354 | 204.062 | 140.153 |
| part-000087 | 7.988.292 | 207.550 | 145.900 |
| part-000088 | 7.986.073 | 199.070 | 140.592 |
| **rata-rata** | **7.986.436** | **203.233** | **142.063** |

Rasio ≈ **39×** (zstd-3) dan **56×** (zstd-9). Proyeksi (zstd-3):

| Segmen | Asli | zstd-3 | zstd-9 |
|---|---:|---:|---:|
| 85 | 678,8 MB | **17,3 MB** | 12,1 MB |
| 512 | 4,09 GB | **104,1 MB** | 72,7 MB |
| 2048 | 16,36 GB | **416,2 MB** | 291,0 MB |

Karena itu default kuota 10 GB dan anggaran 8 GB (80%) sangat longgar; yang
membatasi adalah jumlah berkas slot tetap, bukan byte.

## 2. Tata letak remote (satu salinan unik, tanpa penghapusan)

```
sealed/native_pattern_lane_watch_receipts.part-NNNNNN.jsonl.zst
sealed/native_pattern_lane_watch_receipts.part-NNNNNN.jsonl.zst.sha256
active/active-HH.jsonl.zst            # 24 slot jam, ditimpa
active/active-daily-NN.jsonl.zst      # 14 slot hari, ditimpa
meta/meta-<dow>.jsonl.zst             # 7 slot hari-dalam-minggu
meta/anchor-<dow>.jsonl.zst           # 7 slot hari-dalam-minggu
.healthcheck/1kb
```

- `.sha256` berisi dua baris: SHA-256 isi **asli** dan SHA-256 berkas `.zst`.
- Segmen sealed memakai `--ignore-existing`: tidak pernah dikirim ulang.
- Slot aktif/meta **ditimpa** pada nama yang sama → ukuran terbatas tanpa
  penghapusan.
- **Tidak ada** logika retensi/penghapusan remote di skrip.

## 3. Aturan rsync

Tanpa `--delete*`, `--inplace`, `--remove-source-files`. Selalu memakai
`--partial-dir=.partial`, `--timeout`, opsional `--bwlimit`, dan ssh dengan
`StrictHostKeyChecking=yes` + `IdentitiesOnly=yes`.

Dua kunci: tulis untuk push, baca untuk `verify`/`--list-only`/uji pulihkan.
Agen **tidak membuat atau membaca** materi kunci.

## 4. Anggaran

`REMOTE_BUDGET_BYTES` default `80% × REMOTE_QUOTA_BYTES` (8 GB bila kuota
10 GB). Pelanggaran → `exit 11`, **tanpa menghapus data unik**. Alarm 80% dan
proyeksi tanggal 80%/100% dihitung dari laju segmen 7 hari.

## 5. Sandbox (lulus)

`tests/ops/test_spot_v4_native_ledger_backup_remote_v1.py` → **8 passed**:
pelanggaran anggaran, byte berubah terdeteksi saat verify/restore, slot
bergulir tidak tumbuh, kegagalan jaringan tidak mengubah ledger lokal,
healthcheck 1 KB, dan restore penuh byte-identik. Sandbox memakai direktori
lokal sebagai shim `rrsync`; jalur kunci asli tidak diuji karena tidak ada
kunci.

## 6. Blok A–C untuk VPS kedua (operator)

### Blok A — siapkan host
1. Volume/quota khusus ≥ kuota yang dipilih (default 10 GB).
2. `mkdir -p /srv/bottrade-ledger/{sealed,active,meta}`; owner root, `0750`.
3. Pasang `rrsync` (dari paket rsync) di PATH akun backup.

### Blok B — kunci terbatas (operator yang membuat)
1. Buat dua kunci (tulis/baca) — **jangan** berikan ke agen.
2. `authorized_keys`:
   - tulis: `command="rrsync -wo /srv/bottrade-ledger",no-pty,no-port-forwarding,no-agent-forwarding,no-X11-forwarding <write-pub>`
   - baca: `command="rrsync -ro /srv/bottrade-ledger",no-pty,no-port-forwarding,no-agent-forwarding,no-X11-forwarding <read-pub>`
3. Di VPS ini simpan kunci di `/etc/bottrade-spot/keys/` (`0600`).

### Blok C — aktivasi (tombol)
1. Isi `/etc/bottrade-spot/ledger-backup-remote.env` dari template.
2. Jalankan healthcheck 1 KB:
   `spot-v4-native-ledger-backup-remote-v1.py healthcheck` → `status=PASS`.
3. Jalankan `push --dry-run` → `status=DRY_RUN`, proyeksi di bawah anggaran.
4. Operator menyatakan **siap**.
5. Baru kemudian: `systemctl enable --now spot-v4-native-ledger-backup-remote-v1.timer`.

Sebelum langkah 5, timer tetap **disabled** dan unit menolak jalan karena
`ConditionPathExists` config belum ada.
