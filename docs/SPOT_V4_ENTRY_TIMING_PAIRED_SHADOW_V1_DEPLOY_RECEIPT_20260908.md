# Spot V4 Entry Timing Paired Shadow V1 — Deploy Receipt

Date: 2026-09-08
Status: DEPLOYED / PASSIVE FORWARD SHADOW / WAIT_SAMPLE
Execution effect: NONE

## Git provenance

- Branch: `research/spot-v4-entry-timing-paired-shadow-v1`
- Code source SHA: `56f3bdff46fe5cb2fe47573b6f0119216bb090a1`
- Draft PR: #4
- Base branch: `research/spot-v4-tp1-causal-observability-v1-20260908`

## Runtime deployment

Runtime root:

`/home/coin_screener_v4_0_0_rc1_1/app`

Forward activation watermark:

`2026-09-08T18:20:25Z`

Executable files installed:

- `screener_v33/spot_v4/entry_timing_paired_shadow_v1.py`
- `scripts/spot_v4_entry_timing_paired_shadow_v1.py`

Exact Git blob parity after deployment:

- core expected/actual: `accef0dabd1c05131b31e82d3fa2cf1c7b53f9f0` — MATCH
- collector expected/actual: `38526c0a70269065cf2aee98c48d4c027c56430d` — MATCH
- executable Git-blob parity: PASS 2/2

Final runtime SHA256:

- core: `a555824f25f52647482a0387add232f6626e75fce15202dc82c32f64e175db56`
- collector: `4a633ec3ce1ab9f130b742d95d347086d49ae49a5777afb570e93866ad7ae4e4`

## Source-path finding

The active September Continuation V4 path already contained native causal provenance generation before this deployment. Runtime `scripts/spot_v4_live_rearm_shadow_v1.py` calls `build_structure_provenance` for the current generation with:

- execution TF: 5m
- setup TF: 15m
- entry trigger: `CLOSED_5M_BREAKOUT`
- secondary configured TF: 15m
- secondary type: `EMA13_15M_ACCEPTANCE`
- `waited_for_secondary_confirmation=True`

Therefore no duplicate upstream patch was applied. Older paper signals with `structure_provenance=null` are pre-causal-deployment observations and are not backfilled.

## Shadow contract

Control: `FACTUAL_PRODUCTION_ENTRY`

Alternative: `15M_STRUCTURE_OWNER__5M_EXECUTION_REFINEMENT__1H_CONTEXT_NON_BLOCKING`

Scope:

- FAST: eligible
- MEDIUM: eligible
- SWING: excluded

The alternative requires native point-in-time evidence:

1. causal 15m bullish CHoCH then BOS;
2. causal 5m refinement at/after the 15m structure event;
3. all structural timestamps at or before the pair decision timestamp;
4. 1h context is non-blocking and is never reconstructed by this collector.

## Validation

The runtime environment does not contain `pytest`; no package was installed.

All new Python files passed `py_compile`. A dependency-free contract smoke executed with the production runtime virtualenv returned:

- `CONTRACT_SMOKE=PASS`
- `FAST_MEDIUM_SCOPE=PASS`
- `SWING_EXCLUSION=PASS`
- `FUTURE_15M_BOS_REJECTION=PASS`
- `IMMUTABLE_CREATE_REUSE=PASS`
- `FAIL_CLOSED_MISSING_PROVENANCE=PASS`
- `ONE_HOUR_NON_BLOCKING=PASS`
- `SAFETY_MUTATIONS=ALL_FALSE`

No dependency was added to the host.

## First forward run

Manual first run at the activation watermark returned:

- created: 0
- reused: 0
- skipped pre-forward start: 72
- skipped missing native provenance: 0
- skipped missing explicit lane: 0
- skipped lane out of scope: 0
- skipped alternative evidence missing: 0
- errors: 0
- historical structure reconstruction: NO
- READY mutation: NO
- paper execution mutation: NO
- Telegram mutation: NO
- live order change: NO

The zero pair count is expected because there was no post-watermark signal yet. No pre-watermark signal was admitted into the forward cohort.

## Read-only proof

A second collector cycle was run while hashing production state before and after.

Unchanged hashes:

- `paper/ready_feed.json`: `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`
- multi-strategy `strategy_signal_index.json`: `151020cacea516ee6a4551ddf0bcee4b3dea6ab2b2a0b9b3c1f7545115d28a40`
- multi-strategy `latest_summary.json`: `f4c08af276b767b58825616adcbb2679aee908e7e95df5dd1f6c5713c5ae594f`

Signal count remained 72 before and after the collector cycle.

Result: production/paper source state unchanged by the paired timing collector.

## Scheduler activation

One user-crontab entry was added:

```cron
*/5 * * * * /bin/sleep 25; /usr/bin/flock -n /tmp/spot-v4-entry-timing-paired-shadow-v1.lock /home/coin_screener_v4_0_0_rc1_1/.venv/bin/python /home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_entry_timing_paired_shadow_v1.py --forward-not-before 2026-09-08T18:20:25Z >> /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_entry_timing_paired_shadow_v1/scheduler.log 2>&1 # SPOT_V4_ENTRY_TIMING_PAIRED_SHADOW_V1
```

The existing TP1 causal snapshot cron remained present. Existing Futures-related cron entries were not modified; count remained 3 in the verification scan.

The first scheduled cycle was positively observed at `2026-09-08T18:25Z`. Scheduler output:

- model: `SPOT_V4_ENTRY_TIMING_PAIRED_SHADOW_COLLECTOR_V1`
- execution effect: NONE
- created: 0
- reused: 0
- skipped missing native provenance: 0
- skipped missing explicit lane: 0
- skipped lane out of scope: 0
- skipped alternative evidence missing: 0
- error count: 0
- historical structure reconstruction: NO
- READY mutation: NO
- paper execution mutation: NO
- Telegram mutation: NO
- live order change: NO

Therefore scheduler activation is confirmed, not merely configured.

## Runtime receipt

- receipt: `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_entry_timing_paired_shadow_v1/deploy_receipt_20260908T1820Z.json`
- receipt SHA256 at initial capture: `a75a130311818d614e2ec754b167acfe71207eccb06481ed9a8b229df713cb96`
- latest alias: `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_entry_timing_paired_shadow_v1/latest_deploy_receipt.json`

## Safety invariants

- Production mutation: NO
- Strategy mutation: NO
- READY mutation: NO
- Paper execution mutation: NO
- Telegram mutation: NO
- Live order change: NO
- Historical structure reconstruction: NO
- Outcome used for selection: NO
- Futures mutation: NO
- Service restart: NO

## Decision

`PASSIVE_FORWARD_COLLECTION_ACTIVE / WAIT_SAMPLE`

Do not promote the alternative entry timing from this deployment. Promotion review requires genuine post-watermark native-provenance observations and outcome comparison against the factual production entry path.
