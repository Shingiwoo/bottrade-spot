# Prosedur Advance Anchor Manual — Native WATCH Ledger (v1.1)

**Tanggal:** 2026-12-09
**Status:** `OPERATIONS / MANUAL / OPERATOR-ONLY / NOT EXECUTED BY AGENT`
**Ruang lingkup:** menaikkan (`--advance-anchor`) anchor manifest native secara manual setelah rotasi sah.
**Tidak termasuk:** mengubah kode, unit, timer, rilis, atau isi ledger.

> Prosedur ini **untuk operator**, bukan agen. Semua perintah yang menulis
> (`--advance-anchor`, `--init-manifest`) dilarang dijalankan agen pada root produksi.
> Jangan pernah menjalankan `--advance-anchor` pada root produksi dari sesi otomatis.

---

## 0. Prasyarat

- [ ] Otorisasi operator tertulis (tiket/receipt Class C) untuk advance.
- [ ] Ledger writer sedang tidak memegang flock saat pemeriksaan manual; bila writer
      sedang append, berhenti dan ulangi pemeriksaan pada jeda berikutnya.
- [ ] `REL=/opt/bottrade-spot/releases/<rilis-berjalan>` terverifikasi
      (`readlink -f /opt/bottrade-spot/current` atau path `SPOT_V4_RELEASE_ROOT`).
- [ ] `L=/var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_opportunity_v1`
- [ ] `A=/mnt/spot/research/ops_audit_receipts`
- [ ] Catat waktu, host, `sha256` manifest + anchor, dan `segment_count` sebelum mulai.

## 1. Pemeriksaan wajib SEBELUM advance

Semua harus lulus. Bila salah satu gagal: **BERHENTI**, jangan advance.

### 1a. Scrub compare-only bersih

```bash
PYTHONPATH="$REL/app" "$REL/venv/bin/python" \
  "$REL/app/scripts/ops/spot_v4_native_ledger_scrub_v1.py" --root "$L" \
  --anchor-dir "$A"
```

- Harus `status=PASS`, `problems=[]`.
- `INVALID` dengan **hanya** `ANCHOR_MISMATCH` boleh dilanjutkan **hanya bila**
  penyebabnya pertumbuhan sah yang lolos §1b dan §1c.
- `INVALID` dengan problem lain (`SHA256_MISMATCH`, `RECEIPT_INVALID`,
  `CHAIN_BROKEN`, `..._MISMATCH`) → **BERHENTI**, itu indikasi kerusakan/tamper.

### 1b. Prefix check lulus

```bash
"$REL/venv/bin/python" /root/ops_scratch_20261125/native_ledger_prefix_check.py \
  --root "$L" --anchor-dir "$A"
```

- Harus `all_match=true` dan `problems=[]`.
- Exit non-zero atau `match=false` pada anchor mana pun → **BERHENTI**.

### 1c. Ledger tidak lebih pendek dari anchor

```bash
python3 - <<'PY'
import json
a=json.load(open('/mnt/spot/research/ops_audit_receipts/native-ledger-manifest-anchor.json'))
m=json.load(open('/var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_opportunity_v1/native_ledger_meta/segment_manifest.json'))
print('anchor',a['segment_count'],'ledger',len(m['segments']))
PY
```

- `ledger_segment_count >= anchor_segment_count` **wajib**.
- Bila ledger **lebih pendek**: **BERHENTI**. Ini temuan L5 — `--advance-anchor` v1
  menerima ledger lebih pendek secara diam-diam. Terapkan runbook restore §2a:
  arsipkan anchor, minta pengakuan tertulis operator, jangan advance.

### 1d. Snapshot arsip (bukti)

```bash
TS=$(date -u +%Y%m%dT%H%M%SZ)
cp -a "$L/native_ledger_meta/segment_manifest.json" \
      "$A/manual-advance-$TS-segment_manifest.json"
cp -a "$A/native-ledger-manifest-anchor.json" \
      "$A/manual-advance-$TS-anchor-before.json"
```

- Salinan manifest **wajib** disimpan pada tiap advance manual. Inilah yang membuat
  pembandingan entri[:N] per-field mungkin di masa depan bila ada anomali; agregat
  `manifest_sha256` saja tidak menyimpan isi entri.
- Simpan juga keluaran §1a–§1c di receipt.

## 2. Advance

```bash
PYTHONPATH="$REL/app" "$REL/venv/bin/python" \
  "$REL/app/scripts/ops/spot_v4_native_ledger_scrub_v1.py" --root "$L" \
  --anchor-dir "$A" --advance-anchor
```

- Harus melaporkan `anchor_advanced=true` dan `anchor_previous_archived=<path>`.
- Bila `anchor_advanced=false` dan tidak ada error: anchor sudah sama (tidak ada rotasi baru).
- Bila `ANCHOR_NOT_ADVANCED_*`: **BERHENTI**, jangan paksa; periksa keluaran.

## 3. Verifikasi setelah advance

```bash
PYTHONPATH="$REL/app" "$REL/venv/bin/python" \
  "$REL/app/scripts/ops/spot_v4_native_ledger_scrub_v1.py" --root "$L" --anchor-dir "$A"
"$REL/venv/bin/python" /root/ops_scratch_20261125/native_ledger_prefix_check.py \
  --root "$L" --anchor-dir "$A"
```

- Scrub compare-only harus `PASS`.
- Prefix check harus `all_match=true` untuk anchor aktif **dan** seluruh arsip.
- Catat `sha256` anchor baru + `segment_count` di receipt.

## 4. Larangan eksplisit

- **Jangan** `--advance-anchor` bila ledger lebih pendek dari anchor (L5).
- **Jangan** `--advance-anchor` untuk menutupi `SHA256_MISMATCH`/`RECEIPT_INVALID`/`CHAIN_BROKEN`.
- **Jangan** `--init-manifest` pada root produksi sebagai bagian dari advance; advance
  bukan re-seal.
- **Jangan** menghapus arsip anchor atau salinan manifest manual.
- **Jangan** merge/ubah unit/timer/rilis dalam prosedur ini.

## 5. Kapan pembandingan entri[:N] per-field baru bermakna

- Sekarang (9 Des 2026) semua anchor arsip seg-64, 65, 67, 71, 72, 76 dan aktif seg-82
  **cocok** dengan `sha256` kanonik `manifest[:k]` hari ini (lihat
  `test-runs/prefix-check-20261209/result.json`). Artinya entri prefix belum berubah
  sejak masing-masing anchor dibuat (inode/mtime/`sealed_at` tidak drift; `sealed_at`
  65 segmen pertama sudah ditulis ulang saat bootstrap 3 Des 02:34, sebelum anchor
  seg-64 dibuat 02:35).
- Pembandingan per-field entri[:N] baru bisa dilakukan untuk advance **setelah** salinan
  manifest §1d mulai diarsipkan. Untuk anchor lama, bukti yang tersedia hanyalah
  `manifest_sha256` agregat + `last_segment_sha256`.
- Bila kelak `manifest[:k]` tidak cocok dengan anchor, bandingkan salinan manifest
  terarsip terakhir vs manifest sekarang per field (`inode`, `mtime_ns`, `size_bytes`,
  `sha256`, `sealed_at`) untuk menentukan apakah penyebabnya stat drift (mis. restore
  ulang) atau perubahan isi.

## 6. Hubungan dengan desain anchor v2

Prosedur ini adalah kontrol manual sampai GUARD ADVANCE di implementasikan
(lihat `BOTTRADE_SPOT_NATIVE_LEDGER_ANCHOR_PREFIX_DESIGN_20261209.md` §TAHAP 1):
v2 wajib menolak advance bila `segment_count < anchor` atau prefix berubah tanpa
`--acknowledge-loss`. Setelah v2 terpasang, §1b–§1c tetap dijalankan sebagai
verifikasi independen, bukan pengganti guard.
