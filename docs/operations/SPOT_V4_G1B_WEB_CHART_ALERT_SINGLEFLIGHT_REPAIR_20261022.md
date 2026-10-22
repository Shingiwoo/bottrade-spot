# S8 G1B Web REST duplicate suppression — bounded Web-only milestone (2026-10-22)

Scope: repair the frozen Web presentation Spot public GET consumers. Reduce redundant concurrent requests; do not add any market endpoint, broker, scheduler, trading authority or private API.

Gate A baseline: SPOT_V4_G1B_GATE_A_WEB_THIRD_OWNER_PASSIVE_ATTRIBUTION_20261022.md (PR #1479). The Web direct REST sends remain ungoverned relative to the BS/PAPER shared-IP budget; this fix is NOT an IP-wide weight governor.

- spot_v4_web/chart_data.py: fixed 64-stripe per-key locks coalesce simultaneous GET /api/v3/klines cache misses for (symbol, interval, limit). Recheck cache under lock. Existing TTL 5s, UI response shape, validation, and zero trading authority preserved. Implicit clock TTL begins on first completed response.
- spot_v4_web/alert_data.py: independent fixed 64-stripe per-symbol locks coalesce simultaneous GET /api/v3/ticker/price cache misses. TTL 2s, stale fallback, missing/invalid input checks and zero trading authority preserved. Implicit clock TTL begins at completed response.
- Quick Radar automatically benefits from the shared existing SpotKlineCache; its extra ETHBTC fetch is not modified. Web market-stream exchangeInfo and Binance WebSocket stay unchanged. Other symbols can run simultaneously subject to bounded hash stripes.
- Do NOT deploy the entire repository Web app into the production Web runtime: effective production app.py is a separate pinned file from Git main. Copy the current trusted Web release to a fresh immutable release, patch only these two SHA-matched files, switch symlink atomically with bounded restart/rollback.

Precutover acceptance:
1. Actual Web SHA256 for chart_data.py a4c9f4394b33172b88517d5ea1e2f744799c43beabf8f9637ced481adbdcdc82, alert_data.py 303faf5f49a3d23fae7bcc0c07ec3e92f225c89647f530a30b30e28de5a4dccd.
2. Fake HTTP concurrency eight simultaneous same-key callers should produce exactly one HTTP upstream call, seven cache hits, zero extra Binance test calls. Error/failure lock, stale-price fallback, interval validation and unrelated symbols tested.
3. Existing chart, alert, radar, stream and doc-sync regression PASS. Do not deploy if unexpected failures.
4. Create immutable release by copy of CURRENT Web, replace only the two audited Python files. Pin exact new/old realpaths. Preserve Web unit sandbox, port, permissions and dependencies. Atomic symlink switch; restart existing Web service once; localhost health and critical read-only API regression checks and rollback on failure.
5. Add post-deployment Git documentation receipt with exact rollout and VPS verification after success.

Remaining Gate A: HOLD_FULL_IP_COVERAGE. The same Web direct REST origins still exist; this is duplicate suppression, not comprehensive ingress admission. Further fix must reconcile Web request sender and authoritative IP response headers across all actual tenants, plus exchangeInfo and conditional paths, before G1B Gate B.

Official Binance Spot: https://developers.binance.com/en/docs/products/spot/rest-api ; limits are per IP, HTTP 429/418 and Retry-After require backoff.

Safety flags: WATCH_ONLY=true; DECISION_AUTHORITY=NONE; READY_MUTATION=NO; PAPER_MUTATION=NO; BE_MUTATION=NO; LIVE_ORDER_CHANGE=NO; NO_NEW_BINANCE_TEST_REQUESTS=true.

Deployment state when this document is authored: pending QA. Do not claim deployed until exact runtime receipt is appended.

## Predeploy test receipt — 2026-10-22

- Exact two-file SHA256 from current effective Web release matches Git baseline (both source paths), PASS.
- Isolated application regression: **73 tests PASS, seven subtests PASS** in pinned Unified-BS test venv. Includes new six deterministic, no-network singleflight/stale/error/concurrent/unrelated-key tests and legacy chart, alert, quick-radar, market-stream tests and documentation-policy checks.
- One optional cold-exchangeInfo test collection needs FastAPI, unavailable in the pinned Unified-BS pytest venv; that selection was excluded from the 73-test run. This is **not** counted as a pass. The exact current Web production venv imported patched Web code and FastAPI application successfully and preserved **50** routes including /health, /api/latest, candidate chart and Quick Radar. Its venv has FastAPI but no pytest; no dependency modifications were made.
- App/source variance disclosed: Web production app.py differs from Git main, so an entire Git-main application replacement is **forbidden** in this milestone; the two audited module bytes only may be overlaid onto a copy of the running release.
- Gate A/Market Data single-IP quota coordination remains HOLD pending real shared-IP attribution; PASS here is strictly duplicate suppression for UI reads.

## Production deployment and independent verification — PASS (2026-10-22)

**Git source:** PR #1480 merged into main at `8fff386df3f3801eadf471efdf0a813fa1eec9b5`; tested patch parent `4ce5f564b087852952dbd7db0da5fd71b904177e`.

**Predeploy:** exact current production chart/alert baselines match Git HEAD^, standalone immutable staging release compiled and imported successfully under the production trusted Web Python/venv; all 50 FastAPI routes remained registered. No library installation or git-main `app.py` replacement.

**Scoped deployment:** atomically replaced the `/home/coin_screener_v4_0_0_rc1_1/presentation/current` symlink with new immutable release `releases/s8-web-singleflight-4ce5f564-20261022`, restarted **only** existing `fresh-rotation-web.service`. The previous immutable release `releases/sonar-public-private-separation-903a11d2-20261022` remains unchanged and is the exact rollback target (atomic symlink restore, restart Web). No systemd unit/drop-in, BS, PAPER, market broker or shared-IP governor was modified.

**Runtime receipt** (root read-only SentinelX verification at `2026-10-22T11:14:45Z`):
- Actual `fresh-rotation-web.service` active, PID `1307336`, effective process cwd exactly the new immutable release.
- SHA256 `spot_v4_web/app.py` **unchanged**: `3b96b6d9794b14a6023d85227c32c52aa2fd3a50c81c77190df28567e7967d22`.
- SHA256 deployed `spot_v4_web/chart_data.py`: `58f34ba4c5578223ef39e562e96034416c9eb3001f50d73bdfcb8dbb80120ae8`.
- SHA256 deployed `spot_v4_web/alert_data.py`: `4be848836411262c2345e2994ac6bae9fa671ea84d4f18952417874964f55021`.
- Loopback read-only verification: GET `/health` **HTTP200**, `/api/latest` **HTTP200**, `/api/v2/sonar` **HTTP200**, unauthenticated `/api/v2/research/evidence` **HTTP401** (private authentication not relaxed).
- Effective service security: `ProtectSystem=strict`, `ProtectHome=read-only`, `NoNewPrivileges=yes` unchanged. No new listener, endpoint or timeout policy.
- `spot-s8-public-market-bs.service`, `spot-s8-public-market-paper.service` and both original owner timers remained **active**. S8 natural Stage diagnostic: `PASS_RESEARCH_STAGE_RECEIPT_CYCLE`, `native_watch_appended=3`; `ready_mutation=false`, `paper_mutation=false`, `be_mutation=false`, `live_order_change=false`.
- No live Binance call was initiated by the QA probes; GET API tests on localhost were scoped to existing read-only projection/auth routes. Exact reduction in production request weight needs forward observations, **not claimed here**.

**Acceptance:** `AUDIT=PASS; REPAIR=PASS; TEST=PASS (73 + 7 subtests); DEPLOY=PASS; VERIFY=PASS` for **only the Web chart/alert duplicate-request suppression**. The separately run optional cold-exchangeInfo suite lacked FastAPI in the isolated BS pytest venv; its unexecuted cases are not included in these counts. Real same-IP G1B Gate A remains `HOLD_FULL_IP_COVERAGE`, Gate B `NOT_AUTHORIZED` because Web/other senders still have independent direct public REST paths and no cross-owner observed weight ledger. The expected no-effect boundaries are not evidence of complete quota control.
