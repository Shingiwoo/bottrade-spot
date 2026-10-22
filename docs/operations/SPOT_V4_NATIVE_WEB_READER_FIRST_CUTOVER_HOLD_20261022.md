# Native WATCH Web reader-first cutover — actual staged/rollback receipt (22 October 2026)

Status: Git repair PR #1462 MERGED / source tests 80 PASS / reader candidate staged / Web cutover ROLLED BACK / active Native WATCH writer remains OFF.

## Audit and repair
Original served Web code: /home/coin_screener_v4_0_0_rc1_1/presentation/current, target macro-etf-resilience-8aee3951-20261021. Reader source SHA256 84c4b9d0d097120f73edcaafe58c8c07d20f89839f6917ad9f836c852283d1c8 (only 1.0); adapter SHA256 39294db2a2e3b32bf3b5ce738777253108705a08c1ff7223c21b8afe7f8cf81f. Active Unified BS source builds signed 1.1 native WATCH and its state is under /var/lib/bottrade-spot-s8/bs/research, UID979 private 0700.
PR #1462: preserve both 1.0/1.1 signed checks, handle 1.1 causal-rejected FAST frame with extra signed fast_15m hash, maintain original four-way exact source join, admit only UID979 private parent or root-owned trusted parent, and opt-in the fixed S8 source for Native WATCH alone (other Web sources unchanged). 80 related tests PASS, Documentation Sync PASS, Canonical Governance PASS.

## Deploy attempt and actual failure
Source-only reader candidate was prepared from the exact served Web release, changing only spot_v4_web/native_watch_read_model.py and spot_v4_web/adapter.py. Candidate path: /home/coin_screener_v4_0_0_rc1_1/presentation/releases/native-watch-s8-reader-127a46b7-20261022. Reader SHA256 be85dcf495682c7bd3a9b4b7be70f98ae347cb692c895b9132b6678ff6e2e164; adapter SHA256 c72444b0678325403eaf4964475a4643fd29134a71a38df5a83c22c2116588e5. Candidate imported with production trusted Web venv, scoped S8 ledger absent => empty reader output without unsafe fallback.
During controlled current symlink switch plus a Web-only READ_ONLY environment drop-in, Web process started and logged Uvicorn startup complete, but HTTP GET /health did not reach expected 200. The scripted rollback restored the original current symlink, deleted the new Web opt-in drop-in and restarted the original Web release. That rollback script initially reported health_restored=false.
Subsequent independent inspection proved old Web service active/running, original symlink restored, root UI GET / HTTP 200, no S8 read flag, but /health HTTP 503 with detail SOURCE_STALE and ui.status UNAVAILABLE. This is freshness failure of the underlying canonical research snapshot, **not** an observed Python import exception in the candidate. Do not assume API 503 means broken reader or that a 200 root page means health is PASS. The original source feed was not changed.

## Gate / next targeted action
Reader-first live cutover remains HOLD until /health baseline and source freshness are reestablished and independently recorded, then retry the candidate switch with same exact checks and rollback. Determine which canonical presentation source became stale; do not repoint all legacy Web/READY roots to S8 blindly. Native WATCH emitter in Unified BS remains explicitly OFF, and BS/PAPER/Macro timers and trading policy were not modified by this Web attempt. Next release can continue as soon as **this scoped gate** passes; full roadmap completion is not needed.

Rollback manifest: /opt/bottrade-spot/rollback/web-native-reader-s8-127a46b7-20261022/rollback_manifest.json (root-private). Candidate Web source stays inert in releases; original served release stays active.

Verdict: AUDIT PASS; SOURCE REPAIR PASS; TEST 80 PASS; STAGED CANDIDATE PASS; WEB LIVE VERIFY FAIL (SOURCE_STALE); ROLLBACK OF WEB CODE+OPTIN PASS; UNDERLYING WEB /health STILL 503; NATIVE WATCH WRITER HOLD.
