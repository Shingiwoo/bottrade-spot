# Native ledger restore runbook v3 — restore dari remote

Model: `NATIVE_LEDGER_RESTORE_RUNBOOK_V3`
Tanggal: 2026-12-11
Menggantikan: v2 (2026-12-09) untuk jalur restore dari remote.
Prinsip: semua langkah dijalankan pada **salinan**; produksi hanya dibaca
sampai langkah tukar berkas native, dan tukar itu hanya dengan persetujuan
operator.

## 0. Kapan dipakai

- Disk VPS utama hilang/rusak dan snapshot lokal tidak bisa dipercaya.
- Drill kuartalan: restore penuh dari remote (wajib, bukan opsional).

## 1. Siapkan workspace (tidak menyentuh produksi)

```bash
W=/var/tmp/remote_restore_$(date -u +%Y%m%dT%H%M%SZ)
mkdir -p "$W"/{remote,sealed,stage,logs}
READ_KEY=/root/.ssh/bottrade_backup_r
HOST=bottrade-backup@217.216.109.127
REMOTE=/srv/bottrade-backup
```

Semua perintah di bawah memakai `-o IdentitiesOnly=yes -o
StrictHostKeyChecking=yes`; kunci baca **tidak** boleh dipakai untuk menulis.

## 2. Tarik manifest, anchor, dan daftar sha

```bash
rsync -a --no-links -e "ssh -i $READ_KEY -o IdentitiesOnly=yes" \
  "$HOST:$REMOTE/meta/" "$W/remote/meta/"
rsync -a --no-links -e "ssh -i $READ_KEY -o IdentitiesOnly=yes" \
  "$HOST:$REMOTE/sealed/*.sha256" "$W/remote/sha/"
```

## 3. Tarik dan verifikasi SEMUA segmen sealed

```bash
rsync -a --no-links --ignore-existing \
  -e "ssh -i $READ_KEY -o IdentitiesOnly=yes" \
  "$HOST:$REMOTE/sealed/" "$W/remote/sealed/"

# setiap .sha256 memuat sha file asli + sha file .zst
cd "$W/remote/sealed"
for f in *.zst; do
  sha256sum -c <(grep "  $f\$" "${f%.zst}.sha256") || exit 1
done
```

## 4. Rekonstruksi + re-seal di staging

```bash
for f in "$W/remote/sealed"/*.zst; do
  zstd -d --stdout "$f" > "$W/sealed/$(basename "${f%.zst}")"
done
cp "$W/remote/meta/anchor-$(date -u +%a | tr 'A-Z' 'a-z').jsonl.zst" /dev/null 2>/dev/null || true
# manifest & anchor lokal untuk perbandingan
zstd -d --stdout "$W/remote/meta/meta-$(date -u +%a | tr 'A-Z' 'a-z').jsonl.zst" \
  > "$W/logs/remote-manifest-at-fetch.json" || true

# staging tanpa manifest produksi; re-seal eksplisit
rm -f "$W/sealed/native_ledger_meta/segment_manifest.json" \
      "$W/sealed/native_ledger_meta/receipt_index.sqlite3"
PYTHONPATH=/opt/bottrade-spot/releases/<release>/app \
  /opt/bottrade-spot/releases/<release>/venv/bin/python \
  /opt/bottrade-spot/releases/<release>/app/scripts/ops/spot_v4_native_ledger_scrub_v1.py \
  --root "$W/sealed" --init-manifest
```

Alasan: manifest yang ikut tersalin mem-pin `inode`/`mtime_ns` remote sehingga
selalu `SEGMENT_STAT_MISMATCH`; re-seal mengubah prefix anchor, jadi langkah
advance di §7 memakai `--acknowledge-loss` dengan alasan yang benar.

## 5. Scrub staging (wajib PASS sebelum lanjut)

```bash
.../spot_v4_native_ledger_scrub_v1.py --root "$W/sealed" \
  --anchor-dir "$W/anchor-copy"
# harus PASS / PASS_GROWTH, problems=[]
```

## 6. Tukar berkas native (hanya setelah persetujuan operator)

Yang ditukar hanya: `native_pattern_lane_watch_receipts.*.jsonl`,
`native_pattern_lane_watch_receipts.jsonl`, `native_ledger_meta/`.
Backup berkas lama lebih dulu, lalu bandingkan daftar direktori
(`dir_equal`) dan jumlah segmen.

## 7. Advance anchor (hanya pada salinan / setelah tukar)

```bash
.../spot_v4_native_ledger_scrub_v1.py --root "$W/sealed" \
  --anchor-dir "$W/anchor-copy" --advance-anchor \
  --acknowledge-loss \
  --loss-reason "restore dari remote <tanggal>: anchor <N> vs ledger <k>; <segitiga>; disetujui operator <tiket>"
.../spot_v4_native_ledger_scrub_v1.py --root "$W/sealed" \
  --anchor-dir "$W/anchor-copy"     # harus PASS sesudahnya
```

`--acknowledge-loss` di sini sah karena prefix berubah akibat re-seal salinan;
alasan wajib menyebut tanggal, N vs k, dan tiket persetujuan. Pada data
produksi nyata, prefix yang berubah tanpa bukti kehilangan **tidak** boleh
di-acknowledge.

## 8. Bukti yang harus disimpan

`drill-result.json` dengan: `source=remote`, jumlah segmen, 0 sha mismatch,
`stage_scrub.status=PASS`, `production_touched`, hasil advance, dan sha256
semua artefak. Salin ke `test-runs/` sebelum workspace dihapus.

## 9. Status implementasi

- Prosedur ini **sudah diuji** untuk varian salinan lokal + salinan anchor
  (A3, `test-runs/a3-anchor-drill-20261211/`).

### 9.1 Opsi resmi skrip drill

Skrip drill versi repo sekarang menerima `--from-remote`:

```bash
scripts/ops/native_ledger_restore_drill_v3.sh \
  --source /var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_opportunity_v1 \
  --release /opt/bottrade-spot/releases/<release> \
  --from-remote --work /var/tmp/ledger_drill_remote_<ts>
```

Alurnya: `spot_v4_restore_from_remote_v1.py` menarik `meta/` + `sealed/`
dengan **kunci baca**, memverifikasi setiap `.sha256`, mendekompresi ke
staging, menghapus manifest/index salinan, `--init-manifest`, lalu scrub
compare. Drill berhenti dengan exit 3 bila fetch/verify/scrub gagal, dan baru
melanjutkan ke tahap restore setelah staging `READY_FOR_OPERATOR_SWAP`.
Tidak ada `--delete`, tidak ada tulisan remote, tidak ada akses tulis ke
produksi. Tanpa `--from-remote`, drill tetap memakai snapshot lokal seperti v2.

Jika rilis belum memuat `spot_v4_restore_from_remote_v1.py`, drill menolak
dengan exit 64 alih-alih melonggarkan guard.

**Sudah diuji live (2026-12-11):** `178` berkas ditarik dengan kunci baca,
`88/88` `.sha256` cocok, staging di-re-seal, scrub `PASS` (88 segmen,
22.963 record), status `READY_FOR_OPERATOR_SWAP`, rc 0. Bukti:
`test-runs/n3-remote-restore-20261211/remote-restore-result.json`
sha256 `a7899df0…e8a6a`. Tukar berkas native dan advance tetap hanya lewat
persetujuan operator.
