# Sonar otomatis — pemulihan izin baca BS dan tulis output (24 Oktober 2026)

Status: **DONE_DEPLOYED_AND_VERIFIED** — controlled run, natural BS `OnSuccess` -> Sonar, dan HTTP Web **PASS**. Klasifikasi: perubahan konfigurasi **service Sonar observasional** saja, tanpa perubahan BS / PAPER / READY / LIVE.

## Goal lock dan penyebab terbukti

**Masalah:** `spot-v4-dev-sonar-fresh.service` sering `Result=exec-condition` / `DEV_SONAR_SOURCE_FRESHNESS_HOLD`, sementara sumber BS valid dan `/api/v2/sonar` menunjukkan output lama.

**Akar masalah:** unit systemd menggunakan `User=root` tetapi `CapabilityBoundingSet=` kosong. Sumber `/var/lib/bottrade-spot-s8/bs/research` milik `spotv4bs`, parent direktori `0700`, dan rotasi JSON `0600`. Preflight yang sama **PASS** saat root normal, **HOLD** saat root tanpa capabilities. Mengubah batas usia/stage-gap preflight **bukan** solusinya.

**Uji negatif pertama:** dengan hanya `CAP_DAC_READ_SEARCH`, ExecCondition PASS tetapi writer gagal `PermissionError` pada `.latest.json.*.tmp` di state Sonar. Override percobaan tersebut di-rollback. Jadi diperlukan kemampuan menulis output yang memang sudah diizinkan di mount sandbox.

## Perbaikan terpasang pada VPS

File `/etc/systemd/system/spot-v4-dev-sonar-fresh.service.d/98-sonar-observation-dac-with-writepath-20261024.conf`:

```ini
[Service]
# Permit source read and existing Sonar output writes under explicit ReadWritePaths only.
# Keep PrivateNetwork, ProtectSystem=strict, and restricted write paths unchanged.
CapabilityBoundingSet=CAP_DAC_OVERRIDE
```

`CAP_DAC_OVERRIDE` memungkinkan service melewati pemeriksaan izin UNIX untuk membaca BS dan menulis file Sonar. Karena capability ini **lebih luas untuk pembacaan filesystem**, sandbox yang sudah ada wajib tetap aktif: `NoNewPrivileges=yes`, `PrivateNetwork=yes`, `RestrictAddressFamilies=AF_UNIX`, `ProtectSystem=strict`, `ProtectHome=read-only` dan `ReadWritePaths` hanya untuk direktori keluaran Sonar dan rollback-lock yang sudah ada. Ini **bukan** izin mengubah folder BS, ledger, PAPER, LIVE atau jaringan. Jangan menambahkan capability lain.

**Operasi**: `systemctl daemon-reload`; pemicu otomatis tetap `OnSuccess=spot-v4-dev-sonar-fresh.service` dari `spot-v4-unified-bs-v1.service`. Tidak ada timer/job baru atau source-code change.

## Penanganan race pada OnSuccess tanpa melonggarkan filter

Pada `2026-10-24T01:25:40Z`, BS `OnSuccess` memicu Sonar bersamaan awal siklus BS berikutnya; preflight langsung mendeteksi pasangan snapshot tidak konsisten dan menolak dengan benar. Pada `01:25:56Z` preflight sama PASS ketika kedua sumber selesai ditulis. Solusi minimal: **retry terbatas pada ExecCondition**, bukan menghapus guard, menambah timer, atau menerima data stale.

File `/etc/systemd/system/spot-v4-dev-sonar-fresh.service.d/zz-sonar-preflight-race-retry-20261024.conf`:

```ini
[Service]
# Wait only for transient overlap between the current BS source producer stages.
# Each try still requires the unchanged strict source freshness predicate to PASS.
ExecCondition=
ExecCondition=/usr/bin/bash -c 'for n in 1 2 3 4 5 6; do /opt/bottrade-spot/releases/bd1edc21a35cee7f7b822aff1755f4be1895618f/venv/bin/python -m scripts.ops.spot_v4_dev_sonar_freshness_preflight_v1 && exit 0; sleep 5; done; exit 1'
```

Maksimum enam percobaan dalam kira-kira 25 detik; jika seluruh percobaan gagal, service tetap fail-closed. Tidak ada perubahan preflight Python atau kewenangan perdagangan. `systemd-analyze verify` berhasil; controlled service acceptance `2026-10-24T01:28:57Z–01:29:13Z` PASS, `latest.json` maju ke `01:29:03Z`, `Result=success`.

## Receipt real VPS — 24 Oktober 2026 UTC

- Kondisi lama: preflight root biasa `DEV_SONAR_CURRENT_BS_INPUT_ACCEPTED`; root tanpa capabilities `DEV_SONAR_SOURCE_FRESHNESS_HOLD`; `systemctl start` tanpa perbaikan menghasilkan `Result=exec-condition`.
- Uji hanya `CAP_DAC_READ_SEARCH`: preflight exit `0`, writer `PermissionError`, rollback otomatis.
- Override final `CAP_DAC_OVERRIDE`: `systemctl start spot-v4-dev-sonar-fresh.service` berhasil, `Result=success`, `ExecMainStatus=0`, preflight exit `0`.
- Writer `latest.json`: `2026-10-24T01:26:03.485892+00:00`; `evaluated_at=2026-10-24T01:25:57.639980+00:00`; `source_evaluated_at=2026-10-24T01:25:43.343348+00:00`; `audit.json` juga diperbarui.
- Web `GET http://127.0.0.1:8877/api/v2/sonar`: HTTP `200`, `source_evaluated_at=2026-10-24T01:25:57.639980+00:00`; `/api/v2/sonar/recent-strong` HTTP `200` dengan stamp identik.
- Runtime preflight dipin pada `bd1edc21a35cee7f7b822aff1755f4be1895618f`, Sonar writer existing unit pada `0af68c459f8c621e946e74bd2e69850380f6c4eb`; keduanya tidak diubah.

## Verifikasi otomatis setelah produksi

**Siklus alami PASS:** BS selesai pada `2026-10-24T01:28:37Z` dan memicu `OnSuccess=spot-v4-dev-sonar-fresh.service` tanpa pemanggilan manual. Sonar mencetak `DEV_SONAR_CURRENT_BS_INPUT_ACCEPTED`, selesai sukses pada `01:28:53Z`. Hasil berikutnya pada controlled rerun dengan override retry: `Result=success` dan timestamp output maju ke `01:29:03Z`. API Web telah diuji HTTP 200 dengan sumber baru.

Untuk operasi selanjutnya, `journalctl -u spot-v4-dev-sonar-fresh.service -n 15 --no-pager`, `systemctl show spot-v4-dev-sonar-fresh.service -p Result -p ExecMainStatus`, dan timestamp `latest.json` harus maju. Jangan mengklaim siklus otomatis PASS hanya berdasarkan start manual.

Rollback spesifik, tidak menyentuh BS/PAPER/LIVE:

```bash
sudo rm -f /etc/systemd/system/spot-v4-dev-sonar-fresh.service.d/98-sonar-observation-dac-with-writepath-20261024.conf /etc/systemd/system/spot-v4-dev-sonar-fresh.service.d/zz-sonar-preflight-race-retry-20261024.conf
sudo systemctl daemon-reload
```

Konsekuensi rollback: Sonar kembali fail-closed pada akses berizin `0700`. Tidak ada perubahan source, filter freshness, ownership state, strategi, atau wewenang trading.
