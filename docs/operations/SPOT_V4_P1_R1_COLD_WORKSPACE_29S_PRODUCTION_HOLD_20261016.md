# P1-R1 Final Native Workspace — cold/warm acceptance HOLD (16 October 2026 WIB)

**Decision: HOLD deployment.** This is a read-only performance investigation and immutable staging acceptance, *not* an approved release or source repair.

## Exact source and production baseline

- Git `main` was checked on the VPS at 2026-10-15 22:07 UTC: **`3ed3729457ffedf7b6e27db094da194167ffa7bc`**, containing merged PR #1234 and PR #1235. Both changed the GET-only Workspace identity projection; they did not change any BS producer or exchange trading authority.
- Active Web pointer: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/15efd4a1d46d84483fec5d1d4c0c5c3a487ab949`. Loopback `/health` returned **FRESH** with `decision_authority=NONE`. This is the preserved rollback/source of truth; prior `fc8cd6e...` staging from #1234 is **not** current `main` and must never be deployed as newest source.
- A **new inert immutable Web package** was assembled from **exact Git main `3ed3729457ffedf7b6e27db094da194167ffa7bc`** at `presentation/releases/3ed3729457ffedf7b6e27db094da194167ffa7bc`. All **55/55** Web file paths, root ownership, non-writable modes and Git blob hashes matched. The **`presentation/current` pointer was not switched**, and neither Web nor BS service was restarted by this session.
- All development is Web GET-only. No S8 service, scanner, Stage producer, Pattern builder, decision/READY threshold, PAPER, Telegram, BE or LIVE changes.

## Reproducible cold-versus-warm latency gate (exact newest code)

An **isolated fresh Python process** imported `spot_v4_web.app` from the **new immutable `3ed3729...` package** using the established Web validation environment, called the existing route via FastAPI `TestClient` against *actual current research root*, and instrumented durations. No test receipt was written into production. Observations:

| Step | Duration | HTTP | Native status |
| --- | ---: | --- | --- |
| Fresh-process Python module import | 0.189 s | n/a | n/a |
| First `/api/v2/candidate-workspace/NEARUSDT` | **29.047 s** | 200 | no current native at measurement time |
| Second NEARUSDT in same process | **0.006 s** | 200 | no current native |
| First CVXUSDT in already warmed process | **0.010 s** | 200 | original-owner Native WATCH present |
| Second CVXUSDT | **0.012 s** | 200 | same |
| `_snapshot_with_transient_retry` | 1.686 + 1.577 s | component | includes subsequent fingerprint change |
| `_snapshot_cached` | 1.692 + 1.577 s on cold reads | component | cache hot afterward |
| `_sonar_recent_cached` | 0.323 s first invocation, then 0 | component | 60-second memoization |
| `_candidate_deep_detail_payload` | 1.902 s cold, then approximately 0 | component | contains another snapshot read |

**Proven deployment blocker:** first Workspace request exceeded the prior **20-second acceptance budget**, reproducing the previously observed startup/cutover delay. The first request *eventually returned HTTP 200*, so it is **not** evidence of permanent endpoint failure. This gate failure alone is sufficient to **not deploy** `3ed3729...` today.

**Suspected but not yet quantified subcomponent:** `candidate_workspace_context` calls `MARKET_MOVER_STREAM.ensure_started` and then `symbol_status(normalized, refresh_if_empty=True)`. The code of `market_stream.py` shows that if the active Spot symbol cache is empty, `symbol_status` synchronously calls `_refresh_exchange_info()`, which calls Binance Spot `exchangeInfo` via `urlopen(..., timeout=10)`. The above instrumentation attributed only ~3.3 seconds to producer snapshot reads and ~1.9 seconds to detail composition; most first-request wall time was outside those measured spans. **Do not claim that network/DNS/exchangeInfo has been timed or proven to account for all remaining time.** A second isolated cold run should time `ensure_started`, `symbol_status`, `_refresh_exchange_info`, and any overlapping background refresh separately. Do not bypass the symbol-universe fail-closed gate, widen the read-model identity/freshness window, or merely raise the HTTP timeout.

## Source identity and negative guarantees

The exact-newest source already contains the scoped **non-Primary NEARUSDT** fallback for unique current Unified BS Opportunity+positive episode when legacy deep detail has null Opportunity (#1234), and the **CVXUSDT** guard permitting a non-null deep-detail Generation against a null broad reconciliation Generation **only if its exact-current signed original Native receipt agrees** (#1235). The previous dedicated test receipt shows **71/71 focused tests PASS**, and the isolated cold run returned a native-positive CVXUSDT result. **An isolated TestClient result is not proof of a live production browser positive.** Current Native evidence can expire/change between market-data snapshots; never backfill a previous receipt or infer a natural Stage transition.

The Web's natural `movement_stage_current` remains `UNAVAILABLE` until an original BS owner causal transition is accepted. Native `CONFIRMED` is a Pattern state, **not** canonical READY, Entry or a trade.

## Next bounded session and rollback gate

1. Confirm latest `main`, active production pointer, source hashes, service health, rollback release and original BS timer before any action.
2. Run fresh-process component timings for `_snapshot_cached`, `_candidate_deep_detail_payload`, `MARKET_MOVER_STREAM.ensure_started`, `symbol_status` and `_refresh_exchange_info`, including exchangeInfo HTTP/error timing and background concurrency. Distinguish true cold process, warm cache, failed network response, and producer snapshot invalidation.
3. Make **one evidence-based narrow latency fix only if its cause is measured**, without changing symbol eligibility/identity/freshness semantics. Run adversarial identity tests, source security, cold and warm Web acceptance before any cutover.
4. Deploy **only exact newly merged Git Web files** as a root-owned immutable 55-file release after all gates PASS; use atomic `current` switch, Web-only restart, startup/warm health check and rollback to `15efd4a1...` on any failed gate. Validate actual *then-current* NEAR/CVX identities; missing/rotated source is unavailable, not a failure to be faked.
5. Run real GET-only Chromium Candidate Workspace and Live Monitor at 390/768/1200/1440 px, verify pattern label/status/TF/candle on an actual positive source if one exists, four-way owner lineage, 0 READY promotion, and preserved Primary-4/Trade Board; document production results separately.

**Checkpoint:** `P1_NEWEST_GIT_BLOBS_55_PASS / COLD_WORKSPACE_29S_GATE_FAIL / WARM_FAST / NO_CUTOVER / WEB_ROLLBACK_ACTIVE / LIVE_NATIVE_VISUAL_ACCEPTANCE_PENDING / NATURAL_STAGE_WAIT_EVIDENCE`.

The VPS management connector experienced intermittent internal/safety-tool errors late in the session, so the last successful independently observed active Web health is the evidence above, not a claim about any unobserved later state.
