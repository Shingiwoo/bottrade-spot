# Attention Sonar backend FAST evidence — controlled Web deploy closeout

**Date:** 2026-10-23 WIB
**Scope:** Only Web presentation. **Source:** PR #1490, merged SHA aef0a8dbaa05a5824ac920b344f247e52addb9ee.

## Verified immutable release

- Previous active Web release: /home/coin_screener_v4_0_0_rc1_1/presentation/releases/s8-web-sender-telemetry-9780af5b-20261022
- New active Web release: /home/coin_screener_v4_0_0_rc1_1/presentation/releases/sonar-backend-fast-aef0a8db-20261023
- Atomic presentation/current symlink replacement, followed by restart of **fresh-rotation-web.service only**; systemd service active after cutover.
- Differences relative to previous release: **only** spot_v4_web/app.py, spot_v4_web/static/sonar.js and spot_v4_web/static/sonar.html. Source SHA256 compared successfully with merged Git commit before installation:
  - app.py: ef9797b7a5663f64a20fdcdd8c1fd47fef991945f524a43811784de08452152e
  - sonar.js: 3c69cd87d3834fe05c083c9c9c9abbb7020855ea630f5f2ab55eef88812401e3
  - sonar.html: 94495f72bf5faf71da55160008b5e979d9029adacd1f1c66d8ee80adabfbeb4b
- Root-owned rollback manifest: /opt/bottrade-spot/rollback/web-sonar-fast-evidence-aef0a8db-20261023/rollback_manifest.json. Previous immutable release retained, rollback path documented by manifest.

## Live acceptance

- Before switch: GET /health HTTP200.
- After switch: GET /health HTTP200, /sonar HTTP200, /api/v2/sonar HTTP200, versioned /static/sonar.js HTTP200.
- GET /api/v2/research/evidence without private Web session **remains HTTP401**.
- Server-side FAST projection: AVAILABLE, 5 items, 5 STALE, 0 review-ready. No source_path, detail, or password fields sent through public Sonar.
- Browser no longer fetches the private Research endpoint from Attention Sonar; internal server-side evidence registry directly reads stored artifacts without Web password.
- All Sonar production counts and historical snapshot timestamps remain unchanged. Source evaluated_at is 2026-10-21T22:51:38.070430Z, or 2026-10-22 05:51:38 WIB. It must **not** be called live.
- Targeted tests 30 PASS; browserless Sonar 6 PASS; expanded Web suite 47 PASS + one pre-existing, unrelated Home cache-buster assertion failing on unchanged origin/main.
- No manipulation of PAPER/READY, BE, live orders, Telegram, timers, root-protected research state or Web private verifier.

## Remaining blocker — separate domain

As of 2026-10-23 05:52 WIB, S8 Unified BS continues to report SKIP_S8_MICRO_PROTECTED_STATE_UNTRUSTED. The UID979 Sonar child cannot inspect root-protected UID980 Micro state; S8 new Sonar snapshot has not been produced. Security/ACL handoff and continuity of ~900 MB legacy Sonar state are distinct, **HOLD**, not resolved by this Web release.

**Final verdict:** PASS_WEB_ONLY_DEPLOY; **S8_SONAR_PRODUCER_RECOVERY=HOLD**.
