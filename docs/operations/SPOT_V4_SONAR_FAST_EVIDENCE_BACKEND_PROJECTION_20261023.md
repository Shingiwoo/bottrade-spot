# Attention Sonar — Backend-owned FAST evidence presentation (2026-10-23)

## Intent and access boundary

Web password/session controls **viewer access to private Research**, not the BS producer or the server-side artifact reader. Browser clients must not pass Web passwords to producer processes, impersonate private sessions, or call private Research simply to render the public Attention Sonar panel.

- GET /api/v2/research/evidence remains **private**, using the existing web_access.PRIVATE_API_PREFIXES authentication gate.
- GET /api/v2/sonar keeps its public read-only contract and includes fast_evidence, a strictly whitelisted **FAST-only metadata** projection from the cached server-side evidence registry.
- Permitted FAST fields: evidence_id, label, purpose, technical_health, maturity, sample_count, decisive_count, mature_count, review_ready, promotion_ready, next_action. Private source_path, raw details, provenance, credentials, and non-FAST records are excluded.
- Producer artifacts are read server-locally. This is not an HTTP request with a session cookie, password, or API key. Review/maturity decisions stay owned by the existing registry.
- Evidence missing/unreadable returns fast_evidence.status=UNAVAILABLE without blanking the Sonar summary/queue. STALE stays stale; no fabricated freshness or producer run.
- Browser sends only GET /api/v2/sonar, refreshing every 30 seconds when visible; no browser request to private /api/v2/research/evidence.

## Separate producer incident and exclusions

This change does **not** restore S8 Unified Attention Sonar production. At 2026-10-23 06:00 WIB, legacy source remained 2026-10-22 05:51 WIB. S8 returned SKIP_S8_MICRO_PROTECTED_STATE_UNTRUSTED, as UID979 spotv4bs cannot access the protected Micro Sonar state. This is a separate security/ACL and state-continuity repair. No new cron/service, backfill, reset, Web authentication relaxation, PAPER/READY/BE/LIVE/Telegram mutation, or historic data changes.

## Acceptance/deployment gates

1. Tests: FAST-only allowlist, no private paths/details, preserved review flags, fail-open read, private route unchanged, browserless Sonar 6 scenarios.
2. Verify GET /api/v2/sonar includes five FAST metadata rows and unauthenticated /api/v2/research/evidence still HTTP401.
3. Deploy exact reviewed Web app.py, sonar.js, sonar.html in a new immutable release, preserving rollback; verify served assets and no producer mutation.
4. Record exact commit/runtime hashes and deployment receipt. Tests passing alone do not mean deployment or live Sonar producer restored.

## Isolated test evidence before deploy

- Browserless Sonar 6/6 PASS; targeted Web/API/private navigation 30/30 PASS.
- Extended set 47 PASS and one **known baseline-incompatible legacy Home expectation**: test_spot_v4_p4p8_m1_sonar_modal_scroll_and_badge_loading_v1.py expects an old Home cache-buster absent in untouched origin/main static/index.html. That unrelated test was not rewritten.
- Real production artifact read in an isolated test process: 5 FAST items projected, all 5 STALE, 0 review-ready; no source_path/detail/credential keys. Unauthenticated production Research remains 401 and Sonar remains 200.
