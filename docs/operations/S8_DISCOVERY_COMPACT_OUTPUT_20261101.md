# S8 preventive discovery output reduction — 1 November 2026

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
