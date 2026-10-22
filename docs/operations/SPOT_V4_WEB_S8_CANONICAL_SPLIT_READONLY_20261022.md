# Web canonical SOURCE_STALE after S8 owner cutover — targeted read-only repair (2026-10-22)

## Production audit

Original Web release macro-etf-resilience-8aee3951-20261021 remained active and GET / returned HTTP200, but Web /health returned HTTP503 SOURCE_STALE. This was not a reader import failure. Its global research root still read original /home/coin_screener_v4_0_0_rc1_1/research, whose Opportunity, canonical READY/feed, refresh, PAPER and market discovery timestamps were approximately 265–278 minutes old. The active Unified BS S8 owner produces up-to-date Opportunity, READY/feed, refresh and discovery under /var/lib/bottrade-spot-s8/bs/research (UID979); separate PAPER runs UID978 and has current status, activation and signal files under /var/lib/bottrade-spot-s8/paper. Ledger histories in original /home state remain intact and must not be silently rewritten or backfilled.

## Scoped repair

Existing Web canonical snapshot path only gains BS_PRESENTATION_S8_CANONICAL_READ_ONLY=READ_ONLY opt-in. When enabled, the snapshot's **primary producer root** becomes /var/lib/bottrade-spot-s8/bs/research, PAPER root becomes /var/lib/bottrade-spot-s8/paper, and internal discovery path becomes BS S8 refresh/fresh_rotation_top10_latest.json to satisfy exact source provenance. The cache fingerprint uses these SAME paths so it cannot inadvertently serve a stale Web projection after switching.

All other Web routes continue to use the existing RESEARCH root. Native WATCH evidence has a **separate**, already-tested SPOT_V4_WEB_NATIVE_S8_READ_ONLY=READ_ONLY opt-in that picks fixed S8 root and exact four-way current owner identity. No write path, signal owner, READY trade admission, PAPER consumer, Telegram or BE/LIVE configuration is changed. An unknown opt-in fails closed; unset preserves legacy. The historical ready feed is not misrepresented as current. Old state files are retained unchanged for potential historical views; the current canonical Web presents only the new S8 owner cohort.

## Admission

1. AUDIT: Original /health=503 SOURCE_STALE with healthy Web process; source timestamp/UID and exact owner roots verified; PAPER status contains zero current paper signals, BS READY feed has two signals; snapshot contract must check the two separate owners and reject invalid joins.
2. REPAIR: only spot_v4_web/adapter.py (opt-in current producer root) and spot_v4_web/app.py (fingerprint tracks exact same root); previous signed native 1.0/1.1 reader repair from PR #1462 retained.
3. TEST: synthetic legacy-default, S8 explicit split, invalid setting fail-closed, no mixed-owner reads; actual in-memory Web snapshot using live S8 BS + PAPER returned ui.status=FRESH without mutating state. Expanded Web regression tests and docs/governance checks required before merge.
4. DEPLOY: immutable Web presentation release from currently active Web root, exact Git-reviewed source modules, preserve all unrelated UI files, original symlink and Web unit as rollback. Enable BOTH read-only flags and restart **Web only**. Web /health must become 200 and / must remain 200; no fake timestamp, cache bypass, legacy history rewrite, S8 writer restart or new cron.
5. VERIFY: only then activate existing BS Stage-owner WATCH_ONLY and observe natural Native WATCH cycle receipt+ledger and matching current-generation Web read. On failure restore Web symlink/drop-in and keep writer OFF.

This repair addresses actual deployed state-root mismatch, not research strategy logic or any requirement to finish the full roadmap.
