# A2 post-apply evidence — 2026-10-08

Status: **A2 memory/restart configuration APPLIED by owner; successful subsequent refresh NOT YET OBSERVED**.
Research/data evidence only. No DQ1B implementation work and no trading/production mutation in this documentation PR.

## Verified runtime

At 2026-10-08T10:34–10:36Z, SentinelX read-only inspection observed:

| Field | Observed |
|---|---|
| A2 service | inactive/dead between timer cycles |
| Result | success (systemd state after owner reset) |
| ExecMainStatus | 9, old failed invocation; **not proof of a new successful cycle** |
| MemoryMax | 536870912 B = 512 MiB |
| MemoryHigh | 469762048 B = 448 MiB |
| CPUQuotaPerSecUSec | 200ms (20%), unchanged |
| Restart | on-failure |
| RestartUSec | 5min |
| RestartPreventExitStatus | 2 |
| StartLimitBurst | 2 |
| StartLimitIntervalUSec | 1h |
| NRestarts | 0 |
| A2 timer | active |
| Next scheduled A2 cycle | 2026-10-08 13:18:32 CEST = **18:18:32 WIB** |
| Unified BS timer | active |

Root operator's `--apply --ack-a2-memory-512m` reported
`FINAL_STATUS=PASS_A2_MEMORY_HEADROOM_AND_BOUNDED_OOM_RETRY_APPLIED` and exit 0.
This was subsequently independently verified through read-only
`systemctl show` and effective systemd drop-in content.

## Actual dataset/data impact

- `dataset.jsonl`: **2,296 rows, 2,296 unique signal IDs**, last modified 2026-10-07T02:22:45Z.
- Latest successful `last_refresh_attempt.json`: **PASS** with `finished_at=2026-10-07T02:22:45.602958Z`, `CHUNKED_NONFINAL`, 300 existing refreshed and 1 new anchor, 728 preserved complete 7d rows.
- Dataset raw SHA-256 = `84cfd93f53559780dfbdb4b63700ea6c46df43e0b5ae3aaa0cd1d5dde7eb8478`, **matches** `manifest.json.dataset_file_sha256` and `latest_summary.json.dataset_file_sha256`. Semantic dataset digest `e83d218b7dd7bcced0dcb68d2b1178dccf7245cd6a4eb093f470aa5e311ad0cb` matches manifest and summary separately (these hashes are for different representations and MUST NOT be compared directly).
- A2 cursor `incremental_refresh_cursor.json` is readable, with 300 selected existing nonfinal rows in last PASS. Updated_at 2026-10-07T02:19:49Z.
- Canonical BS READY feed at 2026-10-08T10:35:51Z has 2,497 raw signals. Applying the **existing A2 extractor** yields **2,343 eligible**, 154 excluded as `LANE_INVALID` under its own semantics.
- **47** eligible current signals are not yet present in the persisted A2 dataset; 0 old A2 IDs missing from latest eligible feed. Thus *A2 freshness is behind BS READY*, even though data integrity checks pass. Do not call the 154 excluded rows losses or untracked trades without further analysis.
- No evidence yet that the **new 512MiB limit** has enabled successful A2 processing. Check the next natural A2 timer cycle; do not force restart or claim resolved prematurely.

## One-session decision

No additional DQ1B resource guard/preview/recovery PR. The old transient DQ1B job failed `exit 128` on GitHub HTTPS credentials **before any archive producer run**. Its fixed local-mirror operator is source-merged but not used for a new root recovery. Keep DQ1B as **PENDING**, stop repeated implementation churn.

Operational priorities: (1) verify A2 next natural cycle after 18:18 WIB (Result, ExecMainStatus, MemoryPeak, NRestarts, timer active, updated dataset & manifest hash, cursor and 47-ID gap); (2) if A2 still OOMs, investigate data-size and memory profile/chunking instead of lifting memory ceilings indefinitely; (3) then evaluate causal BS signal quality using **fresh** A2 and strategy/profile buckets. No LIVE/READY/PAPER/Telegram/BE changes.

Read-only owner check (no `set -e` or `set -o pipefail`):

```bash
systemctl show spot-v4-a2-incremental-refresh-v1.service -p ActiveState -p Result -p ExecMainStatus -p MemoryMax -p MemoryPeak -p NRestarts --no-pager
systemctl show spot-v4-a2-incremental-refresh-v1.timer -p ActiveState -p LastTriggerUSec -p NextElapseUSecRealtime --no-pager
cat /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_multi_horizon_outcome_dataset_v1/last_refresh_attempt.json
```

Rollback: none (docs-only PR). The prior runtime A2 memory drop-in was applied by owner and must not be reverted solely as a consequence of these documentation changes.

## Follow-up read-only checkpoint — 2026-10-08T10:55Z (~17:55 WIB)

This follow-up is a **new observational snapshot**, not a second memory fix, A2 run, or deployment. Before creating any change, the existing A2 post-apply documentation and canonical architecture boundary were read.

- `spot-v4-a2-incremental-refresh-v1.service`: effective 512 MiB max / 448 MiB high, restart on failure after 300s, 2 starts per hour, exit 2 excluded from restart, 20% CPU. `Result=success` coexists with historical `ExecMainStatus=9`; this **does not** establish a successful 512 MiB cycle. Last natural start visible: 2026-10-08 10:18:03 UTC / 17:18:03 WIB, exit 10:22:04 UTC; service idle when observed. A2 timer remains enabled, next 2026-10-08 11:18:32 UTC / **18:18:32 WIB**.
- Latest published A2 `last_refresh_attempt.json` is still `PASS` at 2026-10-07T02:22:45.602958Z, with 2,296 rows, 300 existing non-final refreshed, one new anchor, 728 completed 7d preserved, 1,567 non-final candidates and cursor at 2026-10-05T11:59:08.748593Z. Cursor and dataset publication **have not advanced** during this checkpoint. The previously audited 47 missing eligible signals is a **17:36 WIB point-in-time baseline**, not a fresh recount; do not silently carry it as the new live gap.
- Canonical Unified BS is running normally by natural timer; last observed `spot-v4-unified-bs-v1.service` result `success`, exit 0. At 2026-10-08T10:51:09Z, READY owner summary reported 69 opportunities, **2 current `CANONICAL_READY`**, **67 `WAIT_TARGET_EXIT_PLAN`**, registry total 2,498. Research final qualification separately reported 1 `QUALIFIED_RESEARCH_CANDIDATE`, 67 `WAIT_ENTRY_POLICY`, 1 `WAIT_LANE_EVIDENCE`. **These different sector statuses/denominators are not interchangeable and do not prove a regression.**
- Unified Market Context processed 69/69 opportunities without context-incomplete errors at 10:50Z; provider status indicated a `COINGECKO` `FALLBACK` after `GLOBAL_HTTP_403` for USDT.D. Treat the global provider response as degraded-source telemetry, not as proof that the inferred market context is externally independently verified.
- **Causal boundary:** A2 has `decision_authority=NONE`, `research_only=true`, `ready_mutation=false`. Therefore recovering A2 outcome freshness improves evaluation but **cannot by itself be attributed to** the 67 `WAIT_TARGET_EXIT_PLAN` decisions or guarantee higher trading profit. Follow up on READY/Target-Exit only as a separate evidence-backed issue, not as an A2 resource patch.

### One-session decision and next safe step

**Verdict:** `WAIT_NEXT_NATURAL_A2_CYCLE`. No manual A2 start, DQ1B retry, runtime mutation, order, Telegram or READY logic change. Existing 512MiB bounded policy is kept unchanged.

At or after 18:25 WIB, read only the **new** `systemctl show` effective status, `last_refresh_attempt.finished_at/status`, `manifest` raw dataset digest, `latest_summary`, row/unique identity count, and cursor. Recalculate new A2 eligibility gap from the **new** READY feed, not the prior 47-count snapshot. Accept `RECOVERED` only if the natural cycle actually finishes and advances appropriate receipts/data without integrity drift. If `ExecMainStatus=9` recurs at 512MiB, use a bounded forensic session to profile memory and the 300-row chunk; do not raise limits blindly.

**Git policy:** this checkpoint records additional read-only evidence. DQ1B/D1/7D source recovery and S8R/PR #988 remain separate pending work. The BS→BE execution boundary is unchanged.

## Second A2 session — 2026-10-08 18:04–18:22 WIB (rolling checkpoint)

Scope: one bounded read-only A2 recovery/quality session. This checkpoint is **not** a claim of completed natural refresh while the oneshot service remains active.

- At 18:00–18:09 WIB, the exact deployed A2 `BASE.extract_anchor` yielded current READY feed 2,498 entries, 2,344 A2-eligible, 154 `LANE_INVALID`; A2 had 2,296 unique IDs; **48 new eligible IDs** absent from A2, no old A2 ID absent from current eligible feed. Latest dataset+summary+manifest raw SHA agreement PASS and uniqueness PASS.
- Missing ages (from that feed): 11 over 24h, 26 between 6h and 24h, 10 between 1h and 6h, 1 under 1h. This is a historical snapshot, not an immutable final backlog count.
- Frozen A2 `MATURE_COMPLETE` by horizon: 24h = 2,099 (FAST 1,974; MEDIUM 99; SWING 26); 72h = 1,655 (1,556/75/24); 7d = 728 (666/45/17). These are descriptive market-path outcome samples, **not** trade WR/PnL.
- Natural timer **did fire at 18:18:34 WIB** with effective `MemoryMax=512MiB`, `MemoryHigh=448MiB`, bounded `Restart=on-failure`; no manual launch. At 18:22:00 WIB the oneshot was still `activating/start`, observed `MemoryPeak=402,620,416 B`, `NRestarts=0`. **No post-512MiB PASS receipt, dataset publish or cursor advance had yet been verified at this checkpoint.** `Result=success` while active does not establish completion.
- Read current official Binance Spot market data documentation for `GET /api/v3/klines` (1m interval, request weight 2, max limit 1000); API request semantics were NOT modified. No DQ1B work, READY/Telegram/BE/PAPER/LIVE mutation, restart or new producer/guard.
- If timebox ends while natural A2 still runs: record `WAIT_NATURAL_A2_COMPLETION`; let the timer-managed job finish; in next bounded session inspect `ExecMainStatus`, `Result`, new `last_refresh_attempt`, cursor, raw checksum parity and **recompute new feed-to-dataset identity gap**. Do not count mere service startup or old status PASS as recovery.

### Natural A2 completion — 2026-10-08T11:22:46Z (18:22:46 WIB)

The previously in-progress timer-managed service **completed successfully** at 18:22:46 WIB: `Result=success`, `ExecMainStatus=0`, `NRestarts=0`, `MemoryPeak=468,434,944 bytes` below effective `MemoryMax=536,870,912 bytes` (512 MiB). No manual restart, DQ1B work or trading mutation.

Fresh `last_refresh_attempt.status=PASS` finished at `2026-10-08T11:22:45.819070Z`; dataset grew 2,296 → **2,344** rows with **2,344 unique signal_id**, **48 new anchors + 300 existing non-final refreshed**. The new raw dataset SHA matches **both** `manifest.dataset_file_sha256` and `latest_summary.dataset_file_sha256`. Cursor was republished with `updated_at=2026-10-08T11:18:34.910017Z` and `after_key=[2026-09-30T01:25:53.046749Z, BSP-5af1de85695472568de6976b]`; `cursor_wrapped` must be interpreted from its state because a wrap can move the lexicographic key backward. 7D outcomes now 758 complete, 41 incomplete, 1,545 partial. This is **PASS_NATURAL_A2_512M_RECOVERY_AND_INTEGRITY**. No claim that current-ready gap is zero without comparing post-cycle READY feed. A2 remains research-only, not proof of signal trading edge.

## A2 post-recovery outcome quality — 2026-10-08 ~18:46–18:52 WIB

**Session scope:** bounded, read-only forensic audit. No code patch, new shadow/producer, service restart, exchange order or DQ1B recovery. This section supersedes older live gap and A2 recovery-pending statements; older checkpoints remain historical evidence.

### Exact READY-to-A2 coverage

At READY feed evaluated_at 2026-10-08T11:46:12.960327Z:
- Raw READY registry **2,499**; using exact deployed BASE.extract_anchor: **2,345 eligible**, **154 excluded LANE_INVALID**.
- Published A2 **2,344 rows / 2,344 unique signal IDs**; exactly **1** eligible ID missing, **0** older A2 IDs absent from current eligible set.
- The pending ID BSP-9882c3fb99a73e22bffdf081 has ready_at 2026-10-08T11:29:17.208292Z, **after** the last successful A2 natural publication (11:22:45Z). This is an expected post-cycle arrival, not an unexplained historical loss.
- Last receipt PASS, **48 new + 300 existing refreshed**, identity drift zero, persistent cursor wrapped=true. A2 raw file SHA-256 matches manifest and latest_summary.
- Last natural service: exit=0, Result=success, NRestarts=0, peak **468,434,944 B**; MemoryHigh **469,762,048 B** and MemoryMax **536,870,912 B**. Peak is only **1,327,104 B below MemoryHigh**. One successful cycle does not guarantee sustained future memory headroom.

### Causal market-path maturity, not trading win rate

| Horizon | MATURE_COMPLETE | MATURE_INCOMPLETE | PARTIAL | Overdue PARTIAL (age > horizon+1h) |
|---|---:|---:|---:|---:|
| 24h | 2,222 | 85 | 37 | 0 |
| 72h | 1,655 | 44 | 645 | 357 |
| 7d | 758 | 41 | 1,545 | 337 |

Overdue counts were checked around 18:52 WIB on the same 2,344-row dataset. The historical 300-existing-per-cycle limit can cause temporarily overdue PARTIAL outcomes following outage. It does NOT itself establish Binance candle corruption or a trading loss. Of 7d MATURE_INCOMPLETE rows, median candle coverage ratio is about 0.9937; do not override completeness flags. Do not change scheduler from one observed successful 512MiB cycle.

A2 lane/side distribution: **FAST 2,210 / MEDIUM 106 / SWING 28; LONG 2,344**. All **2,344 strategy and profile fields are null**; A2 alone cannot measure strategy or profile edge. Of 2,222 fully complete 24h market paths, **1,114 had MFE>=4%**, while **917 had MAE<=-4%**. Neither aggregate carries intrabar first-hit ordering or trade PnL.

### Frozen A4 exact-lineage outcome comparison

The A4 v2 research overlay was last evaluated on **2026-10-02** (NOT an updated forward sample). All **25/25** rows matched A2 on exact signal_id, generation_id, opportunity_id, and plan_hash (0 identity/hash mismatches). A4 first-edge labels: **5 TP1_FIRST, 18 STOP_FIRST, 2 WAIT_MATURITY**.

| A4 strategy cell | TP1_FIRST | STOP_FIRST | WAIT_MATURITY |
|---|---:|---:|---:|
| FAST_BREAKOUT | 2 | 1 | 0 |
| FAST_PULLBACK | 2 | 15 | 2 |
| MEDIUM_BREAKOUT | 0 | 1 | 0 |
| MEDIUM_PULLBACK | 1 | 1 | 0 |

This is a small selected frozen cohort, not proof of profitability of the entire A2 dataset. A3.2 calibration snapshot is dated **2026-09-26**, A4 overlay **2026-10-02**; neither is a live Oct 8 global model recalibration. No automatic promotion or canonical READY/entry/exit change.

### Verdict and next measured gate

**PASS_A2_NATURAL_RECOVERY_AND_READY_COVERAGE; WAIT_LONG_HORIZON_MATURITY_CATCHUP; NO_STRATEGY_PROMOTION.**

1. Observe **two more natural A2 hourly cycles**: exit, memory peak/restarts, 72h/7d overdue-partial counts, eligible post-cycle READY gap. Differentiate newly created READY from genuinely old missing anchors.
2. If overdue cohorts persist after successful catch-up cycles, propose one bounded change to the **existing** chunk policy, with fairness/cursor tests and memory budget before deploy. Do NOT create a new producer or increase RAM blindly.
3. Profitability work should follow the existing exact-lineage R4/A4 research cohort, especially FAST_PULLBACK stop-first cases; expand independent unseen samples before promotion. A2 raw MFE is not TP-first win rate.
4. DQ1B/D1/7D recovery remains **PAUSED**, S8R/PR #988 separate. No LIVE/BE/Telegram/PAPER/READY mutation.

**Validation:** read-only runtime checks passed uniqueness, current exact ID gap, dataset SHA parity, 25/25 exact A4 identity+plan hash linkage. No source code changed, no source regression suite run and no VPS deployment.

## Follow-up A2 selection fairness — 2026-10-08 ~19:01–19:05 WIB

**Nature of work:** bounded read-only verification against the actual running A2 selector; documentation correction only, **no new service/guard, scheduler or trading code change, no force start/restart, no DQ1B work**.

- Last natural A2 512MiB run remains PASS (start 18:18:34, exit 18:22:46 WIB, exit 0, peak 468434944 B, NRestarts=0) as of 19:04 WIB. The next natural timer trigger is about **19:18:17 WIB** and has **not** run as of this checkpoint.
- Exact deployed `_select_existing_chunk` was imported **without running the A2 CLI** and applied read-only to the published 2344-row dataset and its real cursor. Candidate set contains **1586 nonfinal rows**, existing-row budget **300/cycle**, so a **stable, unchanged** candidate set needs ceil(1586/300)=**6 successful selection windows** for every candidate to appear at least once. A wrapped cursor does **not** mean an infinite loop or permanent starvation.
- Static future-window selection simulation (NOT actual forward refresh or a forecast of resulting completeness): window 1 selects 300 overdue 7d + 0 overdue 72h; window 2 selects 41 overdue 7d + 0 overdue 72h; window 3 selects 0 for both; window 4 selects 300 overdue 72h; window 5 selects 58 overdue 72h; window 6 wraps and revisits 214 overdue 7d candidates already covered. Candidate membership, aging, new READY anchors, and refresh results may change actual windows.
- Time-aligned overdue review at **last A2 run start** (2026-10-08T11:18:34.910009Z), applying a horizon+1h buffer: **350 PARTIAL overdue 72h** and **337 PARTIAL overdue 7d**. **All 687 of these overdue records were last evaluated before their respective horizons matured.** By about 19:04 WIB, 8 additional 72h and 4 additional 7d had crossed the overdue buffer, a normal moving-clock difference (358 and 341 respectively). 24h overdue remains 0.
- **Diagnosis:** publication-lag due to bounded cursor and previous service downtime is supported by row-level timestamps; **candle/API corruption, wrong horizon math, or scheduler starvation have NOT been demonstrated**. The missing current READY anchor observed in the preceding checkpoint was created after the last successful A2 publish. No case for memory escalation or immediate scheduler priority reordering.
- Previous 'observe 2 natural cycles, then judge persistent 72h overdue backlog' guidance is too short: under the current static selector, overdue 72h rows are not even selected within those first two windows. **Replace gate** with: review after **up to 6 successful hourly cycles** (or sooner if direct newer measurements establish completion), compare time-aligned eligible gap and overdue maturity by signal identity, and watch service peak memory/exit/cursor fairness. If new arrivals change the pool, measure actual progress instead of assuming 6 cycles is guaranteed.
- **Verdict:** `PASS_A2_SELECTOR_BOUNDED_FAIRNESS_STATIC; WAIT_FOLLOWING_NATURAL_CYCLES; NO_RUNTIME_PATCH`. No claim of a second successful 512MiB run yet. This is not a strategy or paper-trade promotion.

## 2026-10-08 19:23–19:25 WIB — second natural A2 512MiB cycle, maturity catch-up

Scope: **read-only observation and documentation**, no code/runtime changes, no force-start, no DQ1B work. Historical prior checkpoints above are preserved; use this section for current status.

- Second natural A2 timer fired at **19:18:19 WIB**, finished **19:23:23 WIB**: `Result=success`, `ExecMainStatus=0`, `NRestarts=0`, `MemoryPeak=420335616 B`, `MemoryHigh=469762048 B` (448 MiB), `MemoryMax=536870912 B` (512 MiB). Resource pressure improved versus 18:22 cycle peak 468434944 B, but two successes do not prove unlimited future headroom.
- Fresh receipt `status=PASS`, finished `2026-10-08T12:23:23.193408Z`, selected **300** existing non-final rows and **1** new READY anchor; dataset **2344 -> 2345** unique IDs; `identity_drift_count=0`. Cursor advanced from 2026-09-30T01:25:53Z to `[2026-10-01T06:41:08.670585Z, BSP-facce91933e65625622120a1]`, `wrapped=false`. Semantic digest matches receipt/summary/manifest; raw dataset SHA-256 matches summary and manifest; all row counts agree.
- Against READY feed snapshot `evaluated_at=2026-10-08T12:20:55.295029Z` from original A2 extractor: **2499 raw**, **2345 eligible**, **154 LANE_INVALID**, **0 eligible IDs missing from A2**, **0 old A2 IDs absent**. This is *snapshot parity*, not guaranteed zero gap after subsequent READY creation.
- Horizon summary **24h: 2222 complete / 85 incomplete / 38 partial**, **72h: 1655 / 44 / 646**, **7d: 1014 / 85 / 1246**. Since previous published 18:22 cycle, 7d completes increased **+256**, incompletes **+44**, partial decreased **-299** (one new partial anchor added). 7d `PARTIAL` older than horizon+1h fell **337 -> ~46**, depending on observation clock; **72h overdue PARTIAL remained ~361** because this cursor window did not select that group. 24h overdue remains zero.
- New 7d `MATURE_INCOMPLETE` rows must **remain excluded** from complete cohorts: 44 are associated with the most recent A2 run (FAST lane). Across all 85 incomplete 7d rows, candle coverage ranges **0.7088 to 0.999702**, median **0.990475**. Do not reclassify incomplete as complete or treat as stopped trades. Missing market bars need source-level assessment in a separate evidence-backed work item only if persistent.
- The earlier 6-cycle number was a **static coverage bound** on 1586 candidates at 300 per window, not a guarantee that maturity is fully corrected at the sixth cycle; membership and market age evolve. Confirm actual refreshed IDs and horizon states each cycle. In the static ordering, overdue 72h positions are expected in later windows (~4–5), not the first two.

**Verdict:** `PASS_A2_SECOND_NATURAL_512M_CYCLE_AND_SNAPSHOT_COVERAGE; PASS_7D_MATURITY_CATCHUP; WAIT_72H_LATER_CURSOR_WINDOWS`.

Decision: **no scheduler patch, no memory increase, no force-run, no strategy promotion or BE/READY/Telegram changes**. Continue the existing hourly A2 owner for remaining cursor windows, monitor memory peak and incomplete coverage; DQ1B remains paused. A2 market-path MFE and these counts do not establish trade win rate or realized profit.

## Research-only A2 internal candle gap recovery — 2026-10-08 20:34–20:44 WIB

**Change status:** SOURCE PATCH TESTED; **NOT DEPLOYED TO A2 PRODUCTION RUNTIME**. Existing business/trading contract unchanged.

### Root cause and verified source

Current `cached_binance_1m_provider` only requests missing left/right tails; a hole between two otherwise current cache bars stays absent indefinitely. The 7D `MATURE_INCOMPLETE` cohort (85 A2 rows at preceding snapshot) included 31 symbols examined; **28** symbols had a single contiguous internal 1m hole and **3** had multiple internal holes. Example cache holes: ONEUSDT 41 minutes, ALGOUSDT 46, PROMUSDT 12, NMRUSDT 271. Read-only Binance Spot public `GET /api/v3/klines` queries returned the sampled missing minutes for these four symbols. This demonstrates recoverable internal omissions for sampled intervals, not that every historical missing candle is available.

Official Binance Spot REST Kline documentation (https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md): interval 1m, max 1000 candles per request, request weight 2, timestamps UTC. No API change.

### Proposed patch and fixed operational ceilings

- Change **only** `scripts/spot_v4_multi_horizon_outcome_dataset_v1.py`, the existing A2 public 1m cache provider. Reuse the incremental runner, cache files, summary/manifest and published cursor without schema or decision-authority changes.
- After ordinary cold/warm fetch and missing-tail handling, inspect gaps between actual cached candle opening times; request **at most one interior gap span per symbol call**, **at most 1000 missing 1m bars per gap request**, and a **shared maximum of 8 supplemental requests per provider instance / A2 incremental cycle**. The supplemental Binance nominal request-weight ceiling is 16 per cycle (8 × weight 2), exclusive of existing tail fetching.
- Persist **only actually returned closed 1m klines** inside requested gap range; empty response does not invent candles or upgrade completeness. Failure raises to existing A2 fail-closed `FETCH_ERRORS` path, preserving published dataset/cursor.
- In-place cached-row sort avoids an unnecessary second full cache list near the 512MiB memory policy. Existing cold/warm-tail fetch still operates.
- Data schema remains `SPOT_V4_MULTI_HORIZON_OUTCOME_DATASET_V1` 1.0.0; unchanged decision authority NONE, READY/PAPER/Telegram/BE/LIVE mutations NONE. Improved history completeness may change only **research** outcome classification after a natural refresh, not prospective historical identities or trading behavior.

### Validation and deployment gate

- Git source branch `fix/a2-bounded-internal-kline-gap-recovery-20261008` at tested commit `84b911fae56b1f59f91211be49cabdc16edad4af`.
- Exact three source/test blobs obtained using authenticated GitHub API at that SHA; Git blob SHA verification **PASS**.
- The entire relevant module's **13/13** `test_*` functions **PASS** from disposable sentinelx temp directory using Python 3; including existing rotation/dataset/cursor fail-closed tests and added gap recovery, budget, no fabrication, and completeness-gating tests. No `pytest` binary was required/used, and **no full repository test suite is claimed**.
- Root A2 runtime was NOT modified: production incremental env still `F3_DEPLOY_SHA=c9fa4b224c8fd52da2a0dcc645d54afa3710afd9`; the base A2 provider on VPS is still the old SHA until separate owner-controlled exact-Git-SHA deployment.
- The A2 last natural cycle at ~20:17–20:24 WIB remained PASS: dataset 2347 rows, 2347 unique IDs, raw/semantic checksum parity PASS, 2 new anchors plus 300 old refreshed, no identity drift, 7D 1048 complete/109 incomplete/1190 partial. The latest memory peak was 457453568 B (less than MemoryHigh 469762048 B and MemoryMax 536870912 B). Do not present these existing stats as post-patch evidence.
- **Deployment remains PENDING root-owner approval** and must use exact merged Git SHA, backup of original `app/scripts/spot_v4_multi_horizon_outcome_dataset_v1.py`, atomic installation without forced A2 restart, script SHA parity, recording composite provenance (existing incremental F3 SHA + new base provider patch SHA), and rollback path. Do not overwrite F3 deployed source SHA with the base-script patch SHA.
- Next natural timer cycle after deployment must pass status/exit, memory peak/restarts, published dataset integrity, cursor, new eligible READY gap, and per-symbol internal gap reduction. If resource constraints or request errors appear, roll back the base script and let the scheduler operate under its existing bounded policy.

**Verdict:** `GIT_SOURCE_PATCH_TESTED; WAIT_ROOT_CONTROLLED_RUNTIME_DEPLOY; NO_TRADING_MUTATION; DQ1B_PAUSED`. Do not claim cache gap recovery is in production until owner apply and next natural-cycle evidence.

## 2026-10-08 21:18 WIB — Exact merged-source A2 base-provider deployment

**Deployment:** owner-permitted `sentinelx` account, single research-only base module replacement (no root, service restart, timer mutation or trading mutation); this updates/supersedes the prior 'NOT DEPLOYED' status in the research patch section. The incremental runner/source-Git-SHA remains unchanged.

- Git repository `Shingiwoo/bottrade-spot`; merged PR **#1044** exact commit `8655a7077524e5ab305bc2f12670eac40eed6e32`; source path `scripts/spot_v4_multi_horizon_outcome_dataset_v1.py`; Git blob SHA `7ef7ddbb5b1f2a5b74663055630a35d3e155a93e`. Verified with GitHub authenticated content API at **this exact commit**.
- VPS `vmi3305168` target `/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_multi_horizon_outcome_dataset_v1.py`. Previous runtime SHA256 `4886daa95fc3a2998d7c39a27e3e832ae5d42557c53066cd4a3d86d531967dda`, new SHA256 `d71af51970ca28715e71235bf503178378d154c84ed1d1957aa46f674106816c`.
- Preflight: A2 systemd oneshot `ActiveState=inactive`, expected previous byte hash, file safe/regular, target writable by owner; required merged blob and exact constants verified; Python compilation passed. Atomic same-directory `os.replace` preserved file owner/mode and post-install SHA256 parity passed.
- Backup: `/mnt/spot/ext/backups/spot-v4-a2-base-provider-20261008T141833Z-before-PR1044.py` (verified original SHA256, mode 0600). Receipt: `/mnt/spot/ext/tmp/spot-v4-a2-gap-recovery-pr1044-20261008T141833Z.deploy.receipt.json` (SHA provenance and rollback reference).
- Existing incremental env `F3_DEPLOY_SHA=c9fa4b224c8fd52da2a0dcc645d54afa3710afd9` intentionally unchanged; this is **composite code provenance**: runner F3 + base-provider patch PR#1044 SHA. Do not overwrite F3_SHA with base module commit or confuse them.
- Existing A2 `MemoryMax=512MiB`, `MemoryHigh=448MiB`, and timer remain untouched. `systemctl` shows a *natural* new oneshot start at **21:19:40 WIB** (after deployment); an **old** receipt still reported PASS while service was activating at 21:20 WIB. **Old receipt cannot prove the new run passed.** Await new finished_at, exit status and bounded memory.
- Operational rollback (only if post-deploy evidence fails): require `ActiveState=inactive`, verify current source SHA256 equals patched SHA and backup SHA256 equals expected original, atomically restore **that exact verified backup** preserving mode/owner. No restart. Record both hashes and rollback receipt. Never restore while the service is running.

**Provisional verdict:** `PASS_EXACT_SHA_PROVIDER_DEPLOY; WAIT_FIRST_NATURAL_POST_DEPLOY_A2_CYCLE`; no DQ1B/BE/READY/Telegram/PAPER/LIVE changes. Data completeness/reclassification must be measured after the natural refresh, not assumed from unit start.

### Final natural post-deployment A2 validation — 2026-10-08 21:25:13 WIB

**Verified:** timer-started A2 oneshot on patched base provider `sha256=d71af51970ca28715e71235bf503178378d154c84ed1d1957aa46f674106816c`; start **21:19:40 WIB**, finish **21:25:13 WIB**; `last_refresh_attempt.status=PASS`, `finished_at=2026-10-08T14:25:13.427670Z`, `Result=success`, `ExecMainStatus=0`, `NRestarts=0`; peak memory **426508288 B** (~406.8 MiB), below `MemoryHigh=469762048 B` and `MemoryMax=536870912 B`.

- Published A2 `2347 -> 2349` rows, **2349 distinct IDs**, **2 new anchors**, **300 existing non-final refreshed**; `identity_drift_count=0`, `fetch_error_symbol_count=0`. Raw dataset SHA matches summary and manifest; semantic dataset SHA matches receipt, summary and manifest. Cursor advanced lexicographically, `wrapped=false`, to `[2026-10-04T01:15:47.791981Z, BSP-45b8cecb7df4fc80cdb25a73]`; F3 source SHA remains `c9fa4b224c8fd52da2a0dcc645d54afa3710afd9`.
- READY feed snapshot `evaluated_at=2026-10-08T14:21:16.687257Z` had **2503 raw** READY, **2349 eligible** by deployed `BASE.extract_anchor`, **154 LANE_INVALID** excluded, **0 eligible missing from A2**, **0 A2 IDs absent**. Snapshot count may move after next READY cycle.
- Research horizon counts at this publication: 24h **2222 MATURE_COMPLETE / 85 MATURE_INCOMPLETE / 42 PARTIAL**; 72h **1661 / 38 / 650**; 7d **1048 / 109 / 1192**. Compared with the previous cycle, 72h complete increased **+6** while incomplete decreased **-6**; this alone does not prove exact first-hit/TP profit improvement.
- Four previously sampled missing 1m bars (ONEUSDT, ALGOUSDT, PROMUSDT, NMRUSDT) **remain absent from the corresponding cache** after this first new cycle. Healing is request-budgeted (max 8 extra gap requests total per provider instance) and dependent on selected symbol/window. **DO NOT claim all internal gaps are healed, all MATURE_INCOMPLETE cases fixed, or that these four samples were recovered.** Evaluate cache-gap counts and classification only in subsequently processed cohorts.
- Production safety gates PASS: no added service or timer, no restarts, no new Binance order API calls, no READY/Telegram/BE/PAPER/LIVE/strategy mutation. The existing base script deploy backup is intact. Do not change resource budgets or auto-promote any A2 research evidence.

**Final session verdict:** `PASS_GIT_EXACT_SHA_ATOMIC_DEPLOY_AND_FIRST_NATURAL_A2_CYCLE; GAP_RECOVERY_EFFECTIVENESS_WAIT_FORWARD_COHORT; DQ1B_PAUSED`.

Next session (max 20min): compare **actual candidate identities** refreshed since deploy, bounded internal gaps filled (if any), `MATURE_INCOMPLETE` reasons and 72h/7d overdue PARTIAL after next cycles. Avoid new scripts/shadows/guards, forced runs or unreviewed source changes. If full 512MiB cycle fails or parity drifts, use verified backup and existing rollback gate with `ActiveState=inactive`.

## 2026-10-08 21:47–21:53 WIB — Post-cutover read-only gap debt / next-cycle gate

**Scope / no mutation:** Reviewed latest exact Git main, deployed PR#1044 A2 base provider, runtime publication/cache, selector, existing Git docs, and current official Binance Spot REST Klines documentation. No service start/restart, no cache rewrite, no new daemon/script/guard, no strategy/READY/BE/PAPER/LIVE/DQ1B changes. Do **not** confuse observations from first post-cutover cycle with proof that all historical gaps are healed.

### Runtime and published state, observed 21:48–21:52 WIB

- Latest natural successful A2 timer is still **21:19:40–21:25:13 WIB**, receipt `status=PASS`, finished `2026-10-08T14:25:13.427670Z`; effective service `Result=success`, exit 0, zero restarts, `MemoryPeak=426,508,288 B` vs `MemoryMax=536,870,912 B` (512 MiB), `MemoryHigh=469,762,048 B` (448 MiB). Next natural timer predicted ~**22:19 WIB** and had **not** fired yet.
- Deployed base-module SHA256 remains `d71af51970ca28715e71235bf503178378d154c84ed1d1957aa46f674106816c` from merged PR#1044 (`8655a7077524e5ab305bc2f12670eac40eed6e32`). Incremental runner `F3_DEPLOY_SHA=c9fa4b224c8fd52da2a0dcc645d54afa3710afd9` unchanged.
- A2 2,349 rows / unique IDs 2,349; raw dataset SHA matches both manifest and summary. READY feed evaluated at `2026-10-08T14:51:04.621199Z`: raw 2,503, A2-eligible 2,349, exclusions `LANE_INVALID=154`; eligible missing from A2 **0**, older A2 IDs absent from eligible feed **0**. These are **point-in-time** counts.
- Snapshot 24h: **2,222 mature complete / 85 mature incomplete / 42 partial**; 72h: **1,661 / 38 / 650**, 7d: **1,048 / 109 / 1,192**. At 21:52 WIB (with an age>horizon+1h buffer), **24h overdue partial=2**, **72h overdue partial=383**, **7d overdue partial=1**. Overdue counts drift with the clock between natural refresh publications; report timestamps, not just totals.

### What remains missing, and why it is not proof of failed patch

- Among the **127 symbols whose rows were evaluated during the last natural cycle** (302 selected rows), a read-only check of their current cache windows still found **27 symbols with at least one interior 1m gap**. The algorithm budgets at most **8 supplemental gap requests for the whole provider instance** per cycle. This is a **post-cycle outstanding-debt snapshot**, not a before/after comparison and does not establish how many gaps were attempted, skipped for budget, or healed.
- Missing-minute samples inside the ADXUSDT, ARKUSDT and ESPUSDT cache windows were independently returned by **public** Binance Spot `GET /api/v3/klines`; therefore **sampled candle availability** is verified. No additional archive/API fetching or manual cache repair was performed. Under the official Spot endpoint spec (weight 2, 1m interval and <=1000 per request), the gap repair cap stays a maximum nominal **16 additional IP weight units per A2 cycle**, excluding existing tail/other requests.
- Existing runner groups selected A2 anchors by symbol then processes them in sorted-symbol order. The bounded gap requests are not guaranteed to reach all symbols in one cycle. `fetch_error_symbol_count=0` means the cycle raised no fetch error; it **does not measure successful internal-hole recovery** because per-attempt gap telemetry is not currently published.
- Static projection using existing `_select_existing_chunk` and current cursor: **1,301 nonfinal candidates**, 300 projected in next window / 118 symbols, and **0 current 7d-incomplete or 72h-incomplete rows** in that projected selection. This is conditional on unchanged candidate membership; new READY arrivals, maturity changes and the cursor may change actual selection. Thus an unchanged 7d incomplete count after the next cycle is not automatically a defect or failed patch.
- Backlog reduction cannot be proven without *comparable pre/post gap sets for the same symbol/window and the selected anchor identity*. Do not extrapolate from 27 outstanding symbols to 27 failed repair requests.

### Decision and next measured gate

**Verdict:** `PASS_A2_RESEARCH_PIPELINE_AND_EXACT_READY_COVERAGE; INTERNAL_GAP_RECOVERY_PROGRESS_UNQUANTIFIED; WAIT_FOLLOWING_NATURAL_CYCLE`.

1. Observe the **22:19 WIB natural cycle** when completed (not via manual start): status/exit/MemoryPeak/restarts, new `last_refresh_attempt` and cursor, dataset SHA parity, eligible feed identity gap, horizon overdue counts and affected cache windows.
2. Compare gap presence on the **same documented 1m timestamps** (ONEUSDT, ALGOUSDT, PROMUSDT, NMRUSDT, plus ADXUSDT/ARKUSDT/ESPUSDT) and correlate with **actual selected anchors**. Recompute gaps only with actual UTC candle open times and completed-bar rules; never synthesize bars or override `MATURE_INCOMPLETE`.
3. If after sufficient selected-symbol opportunities no known recoverable gaps shrink, investigate bounded shared-budget starvation and consider **read-only telemetry in the existing A2 summary** to count attempted/successful/empty gap fetches. Only implement with independent regression tests, exact Git SHA deploy, fixed rate/memory budget, and proper rollback; do **not** spawn another producer or raise RAM preemptively.
4. No source patch justified at this checkpoint; DQ1B/D1/7D archive remains **PAUSED**. A2 evidence is not trading win-rate, entry-quality or BE performance evidence.

Official Binance documentation: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market — `GET /api/v3/klines` remains weight 2, interval 1m, limit max 1000, timestamps UTC. No Binance API semantic changes were implemented in this session.
