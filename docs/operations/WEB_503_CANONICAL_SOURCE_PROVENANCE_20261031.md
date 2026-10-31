# HTTP 503 follow-up: canonical source provenance (31 October 2026)

Status: INVESTIGATION_CONFIRMED / NO_CODE_OR_RUNTIME_FIX / ACTION_REQUIRED.

## Direct VPS evidence
- M37 Web Python `RESEARCH` default: `/home/coin_screener_v4_0_0_rc1_1/research`.
- `_canonical_cycle_coherence_state()` reads PURE, FRESH, FAST, M08, M10, M14, M18, M19 and M21 relative to `RESEARCH` and returns `None` if any required source is missing or its timestamp cannot be parsed.
- The expected Web-side `spot_v4_bs_fresh_rotation_refresh_v1/fresh_rotation_top10_latest.json` is **missing**. `_canonical_cycle_coherence_state()` returned `None` in a direct invocation using the active Web virtual environment. Web-side M08/PURE/etc file timestamp values sampled at 2026-10-21, not current 2026-10-31.
- Actual BS producer root `/var/lib/bottrade-spot-s8/bs/research` contains FRESH and the full nine-stage series with 2026-10-31 timestamps: PURE 13:35:04Z, FRESH 13:36:12Z, FAST 13:36:13Z, M08 13:36:14Z, M10 13:36:29Z, M14 13:37:06Z, M18 13:37:33Z, M19 13:37:51Z, M21 13:37:55Z.
- This is evidence of mismatched source roots and a fail-open coherence diagnostic (`None` bypasses `isinstance(dict) ... False` guard), **not yet proof** of which source files are used inside the adapter's actual live response. The adapter may remap source roots. Verify that mapping before modifying any path.
- Prior PR #1834 only retries coherence once after 250 ms on cold cache; its staged candidate failed the HTTP canary during a BS cycle, and automatically rolled back. Current production remains the earlier release.

## Mandatory next repair gate
1. Inspect `spot_v4_web/adapter.py`, its source owner/path mapping, and all source timestamps in the returned payload; compare with `/var/lib/bottrade-spot-s8/bs/research` and authoritative `docs/canonical/DATA_CONTRACTS.md`.
2. Change coherence to use **the same validated canonical producer root as the adapter**, including FRESH, without cross-generation aggregation. Treat missing required evidence as explicit `UNKNOWN/UNAVAILABLE` rather than silently coherent. Design a bounded, verified last-completed snapshot strategy for cold starts; do not weaken 503 fail-closed.
3. Add tests for absent FRESH path, mixed roots, producer partial cycles, cache expiry, restart/cold start, and independent API responses.
4. Test with current exact release gate, deploy an immutable release with rollback, validate 503 during active cycles plus 200 for coherent completed cycles and freshness. Update operational docs with evidence.

No BE/LIVE/PAPER/Telegram changes, no root symlink changes, no production restart in this investigation.
