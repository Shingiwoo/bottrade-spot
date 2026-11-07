# S8 preventive discovery output reduction — 1 November 2026

## LATEST NATURAL ACCEPTANCE — 7 NOV 2026: CLOSED

Existing S8 storage opt-ins `SPOT_V4_S8_DISCOVERY_OMIT_CSV=1` and `SPOT_V4_S8_DISCOVERY_COMPACT_JSON=1` are effective in corrected live release `ea9bc7ccd95d000cc5dd79e54be3f4f28ca97251`. Three natural scanner invocations (`run_20261107T113503Z`, `run_20261107T115007Z`, `run_20261107T121007Z`) all completed with native `exit_code=0`; 22/22 present scanner result-pair JSON files byte-equal to compact reserialization, CSV=0, scan+signal JSONL 2,328/2,328 rows valid. Actual compact bytes **49,650,553** vs counterfactual equivalent pretty-print bytes **80,629,245** = **30,978,692 bytes / 38.42%** smaller within those result-pair JSONs only. Completed BS cycle Pure/Fresh/M21 sidecars PASS, PAPER timer active and completed exit0; no new READY authority or LIVE changes. This is not a 38.42% reduction of total VPS/daily storage; no JSONL compressed and no historical data removed. **Exact evidence and limitations:** `docs/operations/S8_COMPACT_FLAG_FORWARD_FIX_20261101.md`. Earlier PENDING receipts below remain historical.


## Evidence and scope
Scanner discovery creates per-run JSON/JSONL and duplicate CSV. On three actual completed S8 runs, lossless in-memory re-serialization of scanner JSON with compact separators saved 38.6–39.3% of raw JSON bytes, with identical JSON-decoded objects. The patch does not change incremental JSONL, READY data, trading logic or historical raw outputs. Source readers in continuation/PAPER/Telegram consume JSON/JSONL; no Python CSV reader of the scanner result exports was found. External/manual CSV consumers cannot be ruled out.

## Code changes
- coin_screener_v3_3.py: adds --omit-csv and --compact-json, both off by default.
- screener_v33/engine.py: write_csv and compact_json keyword options on save_outputs. Defaults retain the exact original CSV and pretty JSON output.
- scripts/spot_v4_discovery_cycle_rc1.py: forwards flags only with exact environmental opt-ins SPOT_V4_S8_DISCOVERY_OMIT_CSV=1 and SPOT_V4_S8_DISCOVERY_COMPACT_JSON=1.
- scripts/spot_v4_bs_pure_discovery_refresh_v1.py: updates scanner and discovery-cycle exact expected Git blob SHA pins to preserve the S8 source integrity gate.
- No change to canonical signal computation, M21 READY, BS/PAPER/Telegram/BE/LIVE or timeframes.

## Live deployment and acceptance gates
The source patch is inert until a reviewed exact-merge-SHA immutable S8 release is built. Stage from active trusted S8 release, changing only reviewed paths, run regression and source parity before controlled Web-independent S8 systemd override. Never patch currently live immutable release in place. Enable opt-ins only in newly verified S8 unit override and run a natural producer cycle to prove source SHA pin, produced JSON/JSONL and READY and downstream BS success. Roll back on any fault.

## Open resource risk
This mitigates only future scanner result JSON and redundant CSV. It does not compress old ~83GiB S8 discovery, and cannot eliminate the remaining JSONL growth. Full independent off-volume backup and restore plus archive-aware readers remain mandatory for deleting historical JSON/JSONL. No historical source data deleted by this patch.

## Production stage / opt-in activated, pending natural-cycle acceptance
- PR #1865 merged to main at a6c0f75b673469dd71ecab0ced73f39c8142479e.
- New immutable /opt/bottrade-spot/releases/a6c0f75b673469dd71ecab0ced73f39c8142479e/app was staged by copying original active e82dba912c4107e4db8b9bac3881c5035c913a5d application and modifying exactly four merged-source files. **3,530 original application files byte-identical**; four reviewed files match exact merged SHA source. The established venv symlink and source ABI were retained. No existing release was edited.
- S8 Pure-BS source parity PASS: three expected blobs for scanner, native discovery cycle, and unmodified launch shell exactly match source hashes.
- Scoped tests: 32 scanner/serialization regression PASS and another 29 native discovery launch, relocation and exact SHA preflight tests PASS (61 total). The new staged immutable interpreter accepts both opt-in arguments, and its no-network synthetic save_outputs call produced valid JSON without CSV. No Binance API call was needed; endpoint definitions and trading logic are unchanged.
- A final-ordered S8-only systemd drop-in /etc/systemd/system/spot-v4-unified-bs-v1.service.d/zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz-m37-s8-storage-20261101.conf sets the exact merged release path, trusted code-root/interpreter and opt-ins. Preserved UID spotv4bs, ProtectSystem=strict and existing ReadWritePaths. The unit scheduler remained active and NO force restart of current BS occurred. Armed at 2026-11-01 11:08:04 CET (17:08:04 WIB).
- Natural-cycle acceptance at document writing: **PENDING**. Do NOT claim realized saved bytes or canonical pipeline success until a genuinely completed run with matching source is observed.
- Three earlier completed run size projections for the *same two optimization mechanisms*: 135.25MiB -> ~78.52MiB (41.9% less); 131.72MiB -> ~77.87MiB (40.9% less); 84.98MiB -> ~51.30MiB (39.6% less). These are *counterfactual estimates* based on original source sizes, NOT production measurements and NOT a promise of exact daily growth.
- Rollback: remove only the M37 final S8 drop-in, then systemctl daemon-reload. No forced producer restart; verify next timer uses original e82dba release source hash, S8 owner and network sandbox. Existing source code and new release remain available for investigation. Removing the override does NOT recover already-written compact/CSV-less runs; JSON full content remains machine-readable.

### Natural BS no-native-refresh observations
- Initial Unified BS cycle started 11:10:14 CET and finished 11:13:54 CET, systemd result success. Pure Discovery and Fresh Rotation sidecars PASS; Pure's in-cycle source_parity has all three exact merged-SHA blobs PASS. Native scanner was correctly SKIP/NOT REFRESHED under TRACKER_FRESH, so no new compact output was produced in that cycle. This is not a source-patch failure.
- At 11:15:10 CET the next Pure Discovery evaluation reported tracker_age_minutes_before=11.964239 (<12-minute refresh policy); it correctly stayed TRACKER_FRESH. Therefore run-output evidence remains pending the NEXT naturally stale cycle; no manual/forced second writer was launched.
- In-memory gzip-level-1 probe of a completed historical run's signal_incremental_v3_3.jsonl and scan_incremental_v3_3.jsonl gave 14.4% and 14.3% of input bytes respectively (21.96MiB -> 3.16MiB; 19.24MiB -> 2.75MiB). This probe did not change any file. Incremental JSONL gzip with archive-aware continuation/Telegram readers needs separate reviewed end-to-end evidence; it is NOT implemented by the current compact-JSON patch.
