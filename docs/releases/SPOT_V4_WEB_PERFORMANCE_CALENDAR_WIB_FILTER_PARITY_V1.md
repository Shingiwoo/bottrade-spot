# Spot V4 Web Performance Calendar WIB + Filter Parity V1

Status: SOURCE VALIDATED / PRODUCTION DEPLOYMENT PENDING

Date: 2026-10-01

## Problem

Audit production menemukan tiga kelas mismatch presentasi:

1. Periode 24 jam pada Signal Performance memakai rolling source_now - 24h berbasis decision_at, sehingga row tanggal sebelumnya masih masuk.
2. Summary card Signal Performance dihitung sebelum filter Status dan Lane, sehingga kartu dapat menampilkan denominator semua lane sementara tabel hanya satu lane.
3. Observation dan Predicted-vs-Actual Research memiliki pola serupa: tabel mengikuti filter, tetapi ringkasan terkait masih memakai cohort global.

Contoh produksi yang memicu audit:

- TRBUSDT canonical decision: 30 Sep 2026 06:55:34 WIB.
- TRBUSDT paper fill: 1 Okt 2026 00:41:00 WIB.
- Karena halaman ini adalah performance trading, periode terbatas menggunakan fill_at agar trade masuk pada hari entry/fill aktual.

## Contract V1

### Signal Performance

Preset UI:

- Hari ini: [00:00 WIB hari ini, 00:00 WIB besok), start-inclusive dan end-exclusive.
- 7 hari: tujuh hari kalender WIB, end-exclusive.
- 30 hari: tiga puluh hari kalender WIB, end-exclusive.

Untuk preset tersebut cohort basis adalah fill_at dan timezone adalah Asia/Jakarta.

All tetap menampilkan seluruh Signal Dev history. Integer period non-UI yang bukan 24/168/720 dipertahankan sebagai compatibility rolling-hours berbasis decision_at.

Summary card dihitung setelah seluruh filter yang membentuk history cohort: period -> status -> lane -> summary -> pagination. Dengan demikian denominator kartu dan tabel tidak boleh berbeda karena filter.

Endpoint /api/v2/performance/evidence memakai calendar-WIB/fill cohort yang sama untuk filter period, tetapi tetap menampilkan breakdown semua lane agar fungsi comparison antar-lane tidak hilang.

### Observation

Post-Exit summary sekarang memakai row yang sama setelah filter state + lane + age + counterfactual.

Observation Active tetap global karena itu population berbeda dari post-exit queue dan sekarang diberi label eksplisit (global).

False-negative summary (registered, resolved, hit 4/6/8/10 dan classification counts) dihitung ulang dari filtered row cohort yang sama dengan tabel.

### Analytical Research

Evidence overview adalah registry global dan label UI sekarang eksplisit (global).

Pada Predicted vs Actual, summary lane, case-hit, dan median primary error dihitung dari cohort setelah filter Lane + Maturity. Rows hanya membatasi jumlah row yang dirender dan tidak mengubah denominator summary.

## Safety

- Presentation / read-model only.
- BS decision change: NO.
- Canonical READY change: NO.
- Signal Dev lifecycle change: NO.
- PAPER execution change: NO.
- Telegram change: NO.
- BE change: NO.
- LIVE order change: NO.
- New Binance request: NO.

Binance Spot documentation diperiksa ulang sebelum implementasi. Patch ini tidak mengubah exchange endpoint, timestamp yang dikirim ke Binance, order parameter, market-data request, account request, atau execution path.

## Regression guard

Dedicated regression file: tests/test_spot_v4_web_filter_cohort_consistency_v1.py

Regression ini membekukan calendar WIB boundary, fill_at cohort basis, filtered Signal Performance summary, filtered Post-Exit Observation summary, filtered false-negative denominator/rates, dan filtered Research Predicted-vs-Actual summary.

## Source validation

- Focused web regression: 70/70 PASS.
- Python compile: PASS.
- performance.js / observation.js / research.js syntax: PASS.
- git diff --check: PASS.
- Live-source replay for 1 Oct 2026 calendar WIB, Lane FAST: 20 filled rows, first fill TRBUSDT at 00:41 WIB; filtered summary total=20, filled=20, TP1+=10 (50.0%).
- Post-Exit Observation filtered summary matched pagination total in live replay.
- FAST false-negative filtered summary matched pagination total and recomputed hit-rate denominator from the same filtered rows.

## Controlled production deployment helper

Dedicated exact-SHA cutover script:

deploy/performance_calendar_wib_filter_parity_v1/cutover.sh

The script is root-only, Git-first, verifies its own blob provenance against the exact merged SHA, stages the complete spot_v4_web tree from Git, verifies release parity, atomically switches presentation/current, restarts only fresh-rotation-web.service, runs HTTP acceptance for Performance/Observation/Research cohort parity, and auto-rolls back on failure.

Deployment path note:

The temporary /mnt/spot/ext/worktrees path is not a durable operator path and may be cleaned by host housekeeping. Do not use a worktree path for the root handoff.

Before root cutover, materialize the exact script from the exact current main SHA into the durable operator staging area /mnt/spot/ext/tmp, verify its Git blob hash, then execute that materialized script with the same exact SHA.

Canonical operator sequence:

```bash
SHA=<CURRENT_MAIN_SHA>
REPO=/home/bottrade-spot-sync
OUT=/mnt/spot/ext/tmp/spot_v4_performance_calendar_wib_cutover.sh

git -c safe.directory="$REPO" -C "$REPO" fetch origin main
test "$(git -c safe.directory="$REPO" -C "$REPO" rev-parse origin/main)" = "$SHA"
git -c safe.directory="$REPO" -C "$REPO" show "$SHA:deploy/performance_calendar_wib_filter_parity_v1/cutover.sh" > "$OUT"
chmod 0755 "$OUT"
test "$(git -c safe.directory="$REPO" -C "$REPO" rev-parse "$SHA:deploy/performance_calendar_wib_filter_parity_v1/cutover.sh")" = "$(git -c safe.directory="$REPO" -C "$REPO" hash-object "$OUT")"
sudo bash "$OUT" "$SHA"
```

This avoids deploying an older presentation SHA after main advances, while preserving exact-SHA provenance.

Expected safety boundary remains unchanged: Unified BS and Signal Dev timers stay active and are not restarted; BE timers remain disabled.