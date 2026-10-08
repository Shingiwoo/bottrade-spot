# SPOT V4 Manual Custom Signal Link V1 — Deployment Handoff

Date: 8 October 2026 (WIB). Project: BOTTRADE-SPOT.
Repository: Shingiwoo/bottrade-spot.
PR: https://github.com/Shingiwoo/bottrade-spot/pull/1020

## START HERE — jangan deploy PR yang belum di-merge

**Masalah 8 Oktober 2026:** `origin/main=92bc6ae12c15f45356d89ab1ad3ab2aebdd79d06` belum memiliki `ops/spot_v4_custom_focused_web_release_v1.sh`. Karena itu `git show "$SHA:ops/..."` gagal dengan `fatal: path ... does not exist`. Ini bukan masalah root, bukan masalah website, dan bukan alasan untuk mengulang `git fetch main`.

**Gate:** PR #1020 harus lebih dahulu di-merge melalui alur governance. Jangan menjalankan skrip dari commit PR yang belum masuk main. GitHub Actions saat audit terakhir menunjukkan status failure tanpa langkah yang bisa diperiksa; pemeriksaan Governance + Documentation Sync di VPS PASS, tetapi ini tidak otomatis membuat CI hijau.

**Peringatan SSH (8 Oktober 2026):** Perintah yang ditempel langsung ke shell SSH interaktif **dilarang memakai `set -e`, `set -euo pipefail`, `exit`, `logout`, atau `exec`**. Ketika `git cat-file` gagal, `set -e` pada shell interaktif dapat memutus sesi SSH. Skrip deployment mandiri yang dieksekusi sebagai proses anak memiliki penanganan error sendiri; ini berbeda dari menempel `set -e` ke shell login.

**Saat PR belum merge, cukup cek status (aman bagi koneksi SSH):**

```bash
REPO=/home/bottrade-spot-sync
sudo git -c safe.directory="$REPO" -C "$REPO" fetch --no-tags origin main

if sudo git -c safe.directory="$REPO" -C "$REPO" cat-file -e \
"refs/remotes/origin/main:ops/spot_v4_custom_focused_web_release_v1.sh" 2>/dev/null; then
  echo "SCRIPT_SUDAH_ADA_DI_MAIN"
else
  echo "STOP_BELUM_MERGE_PR_1020"
fi
```

Tidak ada `set -e`, `exit`, ataupun deployment dalam pemeriksaan di atas. Jika muncul `STOP_BELUM_MERGE_PR_1020`, **jangan lanjut**.

**Quickstart setelah PR #1020 benar-benar merged (setiap tahap tetap menjaga shell SSH):**

```bash
REPO=/home/bottrade-spot-sync
SCRIPT=ops/spot_v4_custom_focused_web_release_v1.sh
SHA=$(sudo git -c safe.directory="$REPO" -C "$REPO" rev-parse refs/remotes/origin/main)

if sudo git -c safe.directory="$REPO" -C "$REPO" cat-file -e "$SHA:$SCRIPT" 2>/dev/null; then
  echo "MERGED_SCRIPT_CONFIRMED_SHA=$SHA"
  sudo git -c safe.directory="$REPO" -C "$REPO" show "$SHA:$SCRIPT" |
    sudo tee /root/spot-v4-custom-focused-web-release-v1.sh >/dev/null
  sudo chmod 0700 /root/spot-v4-custom-focused-web-release-v1.sh

  if sudo test -s /root/spot-v4-custom-focused-web-release-v1.sh &&
     sudo bash -n /root/spot-v4-custom-focused-web-release-v1.sh; then
    sudo /root/spot-v4-custom-focused-web-release-v1.sh preflight "$SHA"
  else
    echo "STOP_SCRIPT_MISSING_OR_INVALID"
  fi
else
  echo "STOP_SCRIPT_NOT_ON_MERGED_MAIN"
fi
```

**Berhenti setelah preflight.** Hanya jika hasilnya `PREFLIGHT_PASS`, aksi operator berikutnya secara terpisah:

```bash
sudo /root/spot-v4-custom-focused-web-release-v1.sh deploy "$SHA"
```

**Rollback** (hanya untuk rilis yang sama):

```bash
sudo /root/spot-v4-custom-focused-web-release-v1.sh rollback "$SHA"
```

Skrip deploy di atas dijalankan sebagai proses terpisah dan menggunakan pemeriksaan error internal. Skrip dapat keluar dengan status gagal tetapi tidak menjalankan `exit` di shell login SSH milik operator.

Never run the old `scripts/manage_spot_v4_rc1_1_presentation_hotfix.sh` for this UI feature because it also modifies scheduler/runtime. The dedicated helper deploys presentation-only, restarts one web service, checks health, and provides rollback. A short web interruption is possible; trading schedulers, BE and Binance orders remain outside scope.

## Implemented in isolated Git branch

- `spot_v4_web/custom_focused_handoff_v1.py` — immutable, idempotent alert-to-existing-position link; BTC macro at trigger; current BTC WATCH_ONLY observer risk; never an order.
- `spot_v4_web/app.py` — two manual API endpoints + optional link annotations in existing Focused endpoint.
- `spot_v4_web/static/app.js` — manual `↗` action for ACTIVE_MANUAL_POSITION only; requires explicit confirmation of an already purchased position. No button for BTC WATCH_ONLY.
- Tests covering no-order identity, simulated tracker OPEN not being actual Binance fill, stale market evidence, duplicate links, symbol mismatches, current BTC watch and end-to-end app boundary.

## Validated evidence

- Isolated worktree: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/worktrees/custom-alert-focused-manual-v1`
- 80 scoped pytest tests PASS as of development commit `710cd0afc9bd2c9a7091dd4d0b81089ca1561f7d`.
- Python compilation and JS `node --check` PASS for previous code commit.
- GitHub Actions `Canonical Governance` and `Documentation Sync` failed before exposing any step details. Treat CI as **NOT PASS**, despite VPS focused tests PASS.
- Broader pre-existing test `test_live_feed_contains_only_active_notifications_with_human_detail_fields` assumes tracker schema 1.1 but current tracker emits schema 1.2. This failure was observed before any changes to that tracker and is not fixed by this feature.
- No active user registry, alerts, scheduler, paper jobs or BE account state were mutated.

## Deployment blocker — do not bypass

Current presentation is `/home/coin_screener_v4_0_0_rc1_1/presentation/current`, pointing to a root-owned immutable release.
Service `fresh-rotation-web.service` is a single `uvicorn spot_v4_web.app:app` process on loopback port 8877; the systemd drop-in points at the current presentation symlink and the isolated Focused + Custom Signal data roots.
The process can write Focused root via `ReadWritePaths`; SentinelX agent cannot write the root-owned releases/current symlink or restart service via its currently exposed authorized operations.

**Do not run** the legacy `manage_spot_v4_rc1_1_presentation_hotfix.sh`: its prepare phase rebuilds the app/venv and its cutover manages scheduler/cron. This is not a presentation-only deployment.

## Next authorized release procedure

1. Resolve GitHub Actions infrastructure/quality checks and merge PR under normal governance.
2. Generate a **presentation-only immutable release** from the merged exact Git SHA; never copy the active runtime app back into Git.
3. Record previous `presentation/current` symlink, hashes, focused registry counts, Custom Signal active counts, BE status and cron snapshot.
4. Run preflight from the new release without starting a separate market collector or modifying production `focused`/custom signal ledgers.
5. Use a privileged, reviewed, **atomic presentation symlink swap + short, reversible web service cutover** (or true zero-downtime dual-listener proxy swap). Existing tooling does not currently establish a guaranteed zero-downtime mechanism.
6. Confirm GET health and current dashboard, BTC WATCH_ONLY (no P/L/TP/SL, no link action), NOM ACTIVE_MANUAL_POSITION, and the new manual `↗` link flow. Verify live Custom Signals and Active Positions untouched.
7. If anything fails, immediately roll back the presentation symlink + web service only. No BE/live order activation and no change to paper/discovery jobs.

## Scope and future work

Historical BTC-at-trigger macro snapshot + current BTC WATCH_ONLY risk are advisory, not an automatic entry approval. Full coin RS/taker/OI/room revalidation is not implemented in this V1 and remains a mandatory human decision.
BE automatic TP/SL and manual Binance fill reconciliation are **NOT** implemented or authorized. Future BE shadow/testnet stages require a separate design, testing and approval.


## Operator commands (ROOT — ONLY AFTER PR IS MERGED)

Gunakan hanya bagian **START HERE** di atas. Contoh lama yang berisiko menutup shell telah diganti dengan urutan pemeriksaan menggunakan `if`/ `else` dan tanpa `set -e` atau `exit` pada shell SSH.

The deployment touches only the root-owned presentation release directory/current symlink and restarts **fresh-rotation-web.service only**, causing a short web-only connection interruption. It does not offer zero downtime. It must not touch cron, BS pipeline, BE or Binance orders.

The manual script requires the original audited presentation app.js, app.py and Focused Store Git blobs to match before replacing them; it does not silently overwrite files if they have drifted. It also requires health (HTTP 200) for /health, /api/v2/focused-positions, /api/v2/custom-signal/feed and /static/app.js, plus an expected fail-closed 400 on the new revalidation endpoint. On cutover failure, it atomically restores the prior symlink and restarts the same web service.

### Updated scoped evidence

- 83/83 scoped tests pass in the isolated VPS worktree at commit `75e4da9f9fd01f52428acec1b05264449025a99d` (post-alert endpoint, BTC recovery non-permanent veto, root helper guards).
- JS and Python compilation, `bash -n` release script PASS.
- Existing GitHub Actions failures still block claiming CI PASS; treat deployment as pending merge and reviewed release.
