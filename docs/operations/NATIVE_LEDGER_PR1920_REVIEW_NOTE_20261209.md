# Catatan Review PR #1920 — read-only native ledger status snapshot

**Tanggal:** 2026-12-09
**PR:** https://github.com/Shingiwoo/bottrade-spot/pull/1920 (`OPEN`, `MERGEABLE`, branch `ledger-maint-status-20261209`, base `main`)
**Keputusan:** **review note saja — tidak di-merge, tidak di-approve.**

## F1. Bukti tidak menulis

**Statis** (`scripts/ops/spot_v4_native_ledger_status_v1.py`):
- Tidak ada `open(...)` mode tulis, `.write_text`, `.write_bytes`, `mkdir`, `sqlite3.connect`, `os.open`, `unlink`, atau `rename`.
- Hanya membaca: `Path.read_text`, `Path.read_bytes`, `Path.exists`, `Path.lstat`, `Path.stat`.
- Satu-satunya kemunculan string `replace(` adalah operasi string/timestamp, bukan operasi file.
- `_manifest_summary` mengembalikan `{"present": False}` bila manifest tidak ada — tidak membuat `native_ledger_meta/`.
- Test `test_missing_manifest_is_reported_and_meta_is_not_created` menegaskan direktori meta tidak dibuat.

Perintah:
```bash
grep -nE "open\([^)]*['\"](w|a|x|r\+|w\+|a\+)|\.write_text|\.write_bytes|mkdir|sqlite3|os\.open|unlink|rename|replace\(" \
  scripts/ops/spot_v4_native_ledger_status_v1.py
# hanya .replace() pada string/timestamp
```

**Runtime** (produksi, read-only):
```bash
PYTHONPATH=$REL/app $REL/venv/bin/python scripts/ops/spot_v4_native_ledger_status_v1.py \
  --root /var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_opportunity_v1 \
  --anchor-dir /mnt/spot/research/ops_audit_receipts
```
Snapshot `path/size/mtime_ns/inode/mode/uid/gid` direktori ledger + anchor, `sha256` manifest + anchor, diambil sebelum dan sesudah run. **Diff kosong** untuk ledger, anchor, dan kedua hash. Output: `writes=false`, `state_write=false`, `anchor_write=false`, `problems=[]`.

Artefak: `test-runs/pr1920-readonly-proof-20261209/` (`ledger.before/after.json`, `anchor.before/after.json`, `hashes.before/after`, `status.json`).

**Test:** `python -m unittest -v tests.ops.test_spot_v4_native_ledger_status_v1` → **4/4 OK**.

## F2. Cara menghitung laju/proyeksi, dan perbandingan

Skrip (`_rate`):
1. Ambil `sealed_at` tiap entri manifest dalam window 7 hari.
2. Hitung jumlah segmen per **hari kalender** (`daily_counts`).
3. `segments_per_day` = total / 7 (mean, mudah terdistorsi).
4. `median_segments_per_day` = median dari **hari yang benar-benar seal**.
5. `bulk_seal_detected` = `max(daily) > 3 × median` → proyeksi memakai median, bukan mean.
6. `projection` = `(target − current) / median` hari.

Keluaran terkini (2026-12-09T06:30:26Z):
```
segment_count = 82
record_count  = 21574
sealed_rate   = {"window_days":7.0,"sealed_in_window":82,
                 "daily_counts":{"2026-12-03":66,"2026-12-04":3,"2026-12-05":2,
                                 "2026-12-06":4,"2026-12-07":3,"2026-12-08":3,
                                 "2026-12-09":1},
                 "segments_per_day":11.714286,
                 "median_segments_per_day":3,
                 "bulk_seal_detected":true,
                 "projection_basis":"median_daily_window"}
projection    = {"410":{"date_utc":"2027-03-28T14:30:26Z","days":109.333},
                 "512":{"date_utc":"2027-05-01T14:30:26Z","days":143.333}}
```

Perhitungan A4 (independen, dari `mtime_ns` segmen — bukan `sealed_at`):
- median gap 3 hari = **6,38 jam/segmen** → 3,76 segmen/hari
- median gap 7 hari (di luar jeda 21 hari Nov 12–Des 3) = **6,93 jam** → 3,46 segmen/hari
- proyeksi: **410 ≈ 2027-03-06…03-13**, **512 ≈ 2027-04-02…04-12**

Perbedaan 410: 2027-03-28 (skrip lama) vs 2027-03-06…03-13 (A4). Sebabnya metodologi.

**KOREKSI (9 Des 2026):** pernyataan awal bahwa median bucket harian "lebih konservatif" **KELIRU**
untuk perencanaan kapasitas. 3 segmen/hari = 8 jam/segmen, lebih lambat dari laju nyata
6,38–6,93 jam/segmen, sehingga tanggal proyeksi justru **terlambat 2–4 minggu** — bukan aman.
Bulk-seal bootstrap (66 `sealed_at` identik) adalah artefak, bukan laju; memakai `sealed_at`
sebagai dasar membuat error ini permanen. Skrip sudah diperbaiki di commit `89d0dff` pada
branch PR (belum di-merge): laju dihitung dari `mtime_ns` segmen, dua window 3/7 hari,
outlier >5× median dan gap nol dikecualikan, headline = tanggal paling awal, dan `basis`
dilaporkan. Keluaran baru: **410 = 2027-03-06**, **512 = 2027-04-02** (selisih ≤3 hari dari A4).

**Caveat penting:** `sealed_at` segmen 1–65 **ditulis ulang** saat bootstrap manifest
(2026-12-03T02:34Z), sehingga bucket harian menampilkan **66** pada 3 Des dan
`sealed_in_window=82`/`segments_per_day=11,71` menyesatkan bila dibaca mentah.
**Sudah diperbaiki** di commit `89d0dff`: field mentah itu dihapus, diganti
`windows.{3d,7d}` dengan `method=median_inter_segment_gap`, `timestamp_source=segment_mtime_ns`,
`gap_count`, `zero_gaps`, `outlier_gaps_excluded`, `median_gap_hours`, `segments_per_day`,
`bulk_seal_detected`, dan `basis`. Window dengan data kurang melaporkan
`status=insufficient_data` (bukan angka).

### F3. Keluaran skrip baru pada produksi (read-only, 9 Des 2026)

Bukti: `test-runs/pr1920-projection-20261209/` (`status.new.json`, snapshot + diff kosong).

```
segment_count=82  writes=false state_write=false anchor_write=false problems=[]
sealed_rate.basis=3d  bulk_seal_detected=false
  3d: gap_count=10 median_gap_hours=6.3831 segments/day=3.759938 outliers=0
  7d: gap_count=17 median_gap_hours=6.9299 segments/day=3.463232 outliers=1
projection.410.date_utc=2027-03-06T13:08:02Z (basis 3d; 7d=2027-03-14)
projection.512.date_utc=2027-04-02T16:12:31Z (basis 3d; 7d=2027-04-12)
```

Perhitungan manual A4 (mtime_ns, median gap): 3d = 6,38 jam → 410 = 2027-03-06, 512 = 2027-04-02;
7d = 6,93 jam → 410 = 2027-03-13, 512 = 2027-04-12. **Selisih skrip vs manual: 0 hari (3d),
≤1 hari (7d)** — memenuhi kriteria ≤3 hari. Test: 8/8 `OK`
(`tests.ops.test_spot_v4_native_ledger_status_v1`).

Bukti read-only: snapshot `stat` + `sha256` manifest/anchor sebelum dan sesudah run →
`diff` **kosong** (0 baris).

## Kesimpulan review

- Perubahan **read-only terbukti** secara statis dan runtime; tidak membuat meta/anchor/state.
- **8 test lulus** setelah perbaikan proyeksi (commit `89d0dff`); proyeksi kini memakai median
  gap `mtime_ns`, dua window, mengecualikan outage/bulk seal, dan jujur saat data kurang.
- Tidak ada blocker keamanan/data.
- **PR tetap OPEN dan tidak di-merge pada sesi ini.**
