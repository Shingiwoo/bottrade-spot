# Capital Rotation P0 — Trusted D1 producer Python environment preflight

Date 2026-10-21 WIB. Change ID `SPOT_V4_CR_P0_D1_TRUSTED_PRODUCER_PYTHON_20261021`. Existing Data & Intelligence / Capital Rotation owner only, same manual 1–4 UTC-closed-day one-shot D1 operator.

**Gate:** Audit → Repair → Test → Deploy → Verify. Source-only shipping can PASS while production D1 write is HOLD.

## Finding
The original guarded D1 operator (trusted source root-only staged under /opt) invokes the existing downloader using `sys.executable`. A manual root operator launched with `/usr/bin/python3 -S` can pass the pure-stdlib preview/root trust gate, but the child downloader `scripts/spot_v4_capital_rotation_backfill_v1.py` imports `screener_v33.spot_v4.capital_rotation_history_v1`, which requires `pandas`. System /usr/bin/python3 3.14.4 has neither pandas nor numpy. The existing application root-owned venv at `/home/coin_screener_v4_0_0_rc1_1/.venv` has pandas, numpy and requests.

This **latent prewrite failure** had not triggered because resource gates correctly rejected every requested D1 writer attempt. It should be corrected now rather than discovering a dependency error after a D1 backup or partially written archive.

## Repair
- Explicitly require `TRUSTED_PRODUCER_PYTHON` from existing root-owned application venv, verify root euid, root-owned/non-group-writable parent chain and all venv files/directories, and restrict symlinks to within venv or /usr/bin.
- Before backup or any download, use isolated Python `-I` with the exact root-protected reviewed Git source, probe `pandas`, `requests` and original `capital_rotation_history_v1.backfill_symbol_interval` import.
- Child downloader uses that validated Python `-I` with a sanitized environment (fixed PATH, HOME, LANG, disables bytecode writes). No new packages installed and no runtime service source changed.
- Still require exact Git SHA from protected release, original per-batch D1 continuity, disk >=120GiB, load1<=1.5, RAM >=3GiB, backup of every touched month with manifest, and byte/mode/UID/GID rollback. No change to thresholds, Binance source, order authority, timer, Web 8877 or PAPER.

## QA / forward gate
- Original VPS root-only import probe PASS using root-owned venv. 65 tests +3 subtests PASS for operator, historical reader, chunk planner, DQ1B and capacity, including nonroot/untrusted interpreter negatives.
- SOURCE and PROTECTED staging must be re-verified at exact merged Git SHA. Actual historical BTC/ETH normalized D1 archive remains unchanged.
- Archive cleanup: groups 1–5 have losslessly verified archives, original QA trees retired; group 6 archive passed integrity and tar exact comparison but original tree remains because deletion was blocked. Groups 7–8 pending. Last observed available disk 118.15GiB (<120), load1 1.81 (>1.5). Do not attempt unsafe removal or force backfill.
- No new daemon, collector, scheduler, paid API or external requests. Operations remain on-demand and never mutate READY/PAPER/Telegram/BE/LIVE.
