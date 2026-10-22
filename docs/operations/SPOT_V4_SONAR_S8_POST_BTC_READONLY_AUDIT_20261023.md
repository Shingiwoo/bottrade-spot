# Attention Sonar — post-BTC Web release and S8 upstream audit (read-only)

**Date:** 2026-10-23, 06:22–06:25 WIB.
**Git baseline:** f5d084e6d44913265654dad388a4eeb795309c47, after Web BTC live price PR #1492 and deployment documentation PR #1493.
**Change type:** audit/documentation only; no production code, timer, ACL, root-protected state, signal, order or credential changes.

## What was verified

- Active presentation: /home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-sonar-btc-rolling-reference-84b96c1b-20261023; /sonar HTTP200, /health HTTP200, /api/v2/sonar HTTP200 and unauthenticated private /api/v2/research/evidence HTTP401.
- Production /api/v2/sonar: 100 stored rows, 27 WATCH, 12 BUILDING, 11 pulse-qualified; snapshot source_evaluated_at=2026-10-21T22:51:38.070430Z (2026-10-22 05:51:38 WIB), stale by approximately 24.5 hours. API ui.status=FRESH is currently hardcoded and **does not attest source freshness**.
- FAST Evidence is read by Web backend from persisted files and returned as a FAST-only safe projection inside /api/v2/sonar; 5 FAST items STALE, 0 review-ready. Password is not needed for internal producer; private Research remains private.
- Git diff between Sonar Web merged PR #1490 and latest Git main changes spot_v4_web/app.py for BTC integration only; spot_v4_web/static/sonar.js and sonar.html are byte-identical (SHA256 3c69cd87d3834fe05c083c9c9c9abbb7020855ea630f5f2ab55eef88812401e3 and 94495f72bf5faf71da55160008b5e979d9029adacd1f1c66d8ee80adabfbeb4b).
- S8 Unified Opportunity producer still runs: state /var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_opportunity_v1/latest.json evaluated around 2026-10-23 06:22 WIB.
- S8 Attention Sonar latest.json has **not been created** under /var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_attention_sonar_v1/. Original legacy Sonar latest.json remains unchanged since Oct 22 05:51 WIB. Historical event and forward ledgers were not rewritten.

## Precise producer blockers, not Web authentication

1. S8 PAPER unit runs as User=spotv4paper (not UID0). Its Micro producer code intentionally requires UID0 parent to launch its reviewed UID980 spotv4micro writer via a privilege drop. Production log around Oct 23 06:23 WIB: MICRO_SONAR_MINUTE_SIDECAR status SKIP_S8_MICRO_PARENT_NOT_ROOT, cascading to FAST Strength / Sonar qualification and observational entry-decision sidecars.
2. Protected Micro root /opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1 is root-controlled and grants a named ACL to UID980. UID979 spotv4bs cannot stat latest.json due DAC. S8 Unified BS checks the protected path and returns SKIP_S8_MICRO_PROTECTED_STATE_UNTRUSTED. The status **does not prove file tampering or corruption**.
3. Protected Micro latest.json is stale since 2026-10-11 10:41 WIB; legacy Micro latest.json is stale since 2026-10-22 06:05 WIB. Read permission alone would not restore a fresh producer.
4. Unified BS timer is every five minutes, but orchestrator activity does not establish Sonar PASS. The previous 15-second timeout was expanded to 45 seconds and briefly yielded 3 PASS outcomes around Oct 22 05:45–05:52 WIB, before S8 trust failure.

## Controlled future repair gates — NO changes carried out

- Preserve root-governed UID980 Micro provenance. Review a privilege-drop execution design compatible with the existing PAPER owner, without running the whole PAPER pipeline as root or opening the protected state broadly.
- Implement only an attested, read-only Micro-to-BS handoff for UID979, preserving exact G3 source identity and fail-closed untrusted-state behavior. Do not pass Web passwords or route through private browser credentials.
- First prove protected Micro natural-cycle PASS and fresh timestamp, then FAST consumption/qualification PASS.
- Before any S8 Sonar write, establish the one canonical writer, preserve large legacy Sonar state/event/forward v1-v2 history, IDs, activation watermark and forward cohort, and obtain rollback-backed state migration rehearsal; **do not start Sonar from empty state**.
- Observe multiple natural five-minute Sonar cycles PASS with advancing output and forward evidence; then explicitly reconcile canonical Sonar root read by Web. Fix the stale API FRESH label separately without fabricating freshness.
- Do not touch USDT.D external egress, BTC WebSocket, G1B brokers, private password gate, READY/PAPER/BE/LIVE or Telegram.

**Verdict:** WEB_SONAR_DISPLAY_PASS / PRIVATE_AUTH_SEPARATION_PASS / UNIFIED_OPPORTUNITY_FRESH / MICRO_PRODUCER_HOLD / S8_SONAR_PRODUCER_HOLD / NO_PRODUCTION_MUTATION.
