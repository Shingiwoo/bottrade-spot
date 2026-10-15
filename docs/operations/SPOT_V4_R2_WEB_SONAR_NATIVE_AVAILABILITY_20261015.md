# Web R2 follow-up — Sonar Primary badge deadline and exact-current Native WATCH discoverability

**2026-10-15.** Frontend-only R1 presentation patch following source PR #1229. The Web remains read-only, original BS governs every candidate and READY, and BE alone executes approved plans. No canonical READY/PAPER/BE/LIVE or Binance API modification.

## Real production UI bug and reproducible failure

At 2026-10-15 16:42–16:49 UTC, original Web release `abc8856e92bb291dcf6e9de48c9742d5d2df0688` was active (service PID 4095686), `/`, `/candidate`, `/health`, and `/api/v3/live-root` HTTP 200. An **actual GET-only headless Chromium** opened the live Web at **1440px** and **390px**, waited **19 seconds**, and found all four Primary badges still displayed **`Memeriksa bukti Sonar…`** despite the existing 16-second fallback. No JS exceptions or horizontal overflow. This was a real reproducible UX bug, not a hypothetical Sonar backend issue.

The original `attachPrimarySonarBadge` starts a *new* 16-second timeout every time a Primary candidate DOM card is replaced on periodic live refresh. The underlying Sonar history request is shared per symbol via `primarySonarCache` and remains pending across repaints; each new card resets its badge deadline, allowing perpetual spinner even though one request has already exceeded 16 seconds.

## Narrow corrective change

- Anchor badge timeout to the cached **per-symbol pending request start time** (`primarySonarCache.get(symbol).at`), not to the lifetime of a replaceable card. For each render compute `remaining=max(0,16000-(Date.now()-requestStartedAt))`; immediately show `STEP DATA_UNAVAILABLE · RECHECK` when exceeded, even if the DOM card is fresh. A late **verified** Sonar response may still replace fallback only on the connected card with matching symbol; a late error remains unavailable. The 16-second threshold does not invent Sonar STEP or READY.
- Add a **read-only availability line** below the existing Watch/Recency header that lists only API rows with `native_watch_status=EXACT_CURRENT_OWNER_WATCH_ONLY` **and** a published `native_pattern_lane_watch` object, across all current reconciliation rows including symbols outside the first 16 secondary rows or outside Primary4. The text explicitly says Native **Pattern/Lane WATCH**, `NOT READY`, and `Stage current unchanged`. Zero exact-current packets means the line says zero and no fabricated symbol. Protected Primary-4 selection, Watch row sorting, BS WHY/BLOCKER/NEXT, canonical Stage/Pattern source, Entry/SL/TP, timers and trade authority remain unchanged.
- Bust the existing index `app.js` browser cache query without changing API or backend semantics.

## Browser proof and source checks

GET-only isolated Chrome QA uses the source under test for static assets and the current production **GET-only** API. It deliberately holds Sonar history requests pending indefinitely, repaints Primary every 450 ms for more than 19 seconds and checks all four badges transition to DATA_UNAVAILABLE rather than returning to Memeriksa. Real API Native WATCH symbols appear in the new line only if the exact-current source is valid; a clearly marked synthetic browser-only positive fixture verifies a non-Primary exact-current WATCH appears *without changing Primary-4 ordering*. Both 1440px and 390px show zero JavaScript exceptions, overflow or missing WHY/BLOCKER/NEXT. Actual matching symbols may change or disappear between cycles because Native evidence is causal/time-limited; do not hardcode them or reuse stale receipts.

`tests/browser/spot_v4_r2_primary_sonar_refresh_deadline_20261015.js` is GET-only. `tests/test_spot_v4_web_r2_sonar_repaint_native_watch_20261015.py` verifies source constraints; the earlier P4 Sonar, P3 Primary and PR #1229 exact invalidation test suites must remain passing. No self-scheduled Sonar server process or new R2 operator is introduced.

## Deployment and rollback criteria

Build a new Git-exact immutable Web release by retaining all unchanged bytes from active release and replacing **only** exact reviewed `spot_v4_web/static/app.js` and `index.html` from merged Git, plus verifying all preexisting active release content/metadata parity. Preserve old Web release `abc8856e92bb291dcf6e9de48c9742d5d2df0688` as rollback target, use atomic `presentation/current` pointer switch, restart only Web, validate service health, live API and served JS cache key/hash, then run live GET-only browser viewport Sonar check. No separate BS scanner, S8, READY/PAPER/BE/LIVE authority changes.

**Acceptance:** fixed >16 second Sonar badge after repeated DOM repaint; Native WATCH available outside Primary without fabricated current Stage; old three-panel MEGA WAIT_RETEST classification and WHY/BLOCKER/NEXT preserved. If deployment or Web checks fail, revert pointer to preserved previous release and restart only Web.
