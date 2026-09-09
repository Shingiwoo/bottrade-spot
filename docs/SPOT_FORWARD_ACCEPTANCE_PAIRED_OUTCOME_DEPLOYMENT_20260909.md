# Spot V4 Forward Acceptance + Paired Outcome Deployment — 2026-09-09

Status: **research-only / scheduled / no canonical mutation**

This note records the runtime deployment of two evaluators that run alongside the active `SPOT_V4_PERSISTENT_OPPORTUNITY_ENTRY_FORWARD_SHADOW_V1_2` cohort.

## 1. Persistent Opportunity Forward Acceptance V1

Model:

`SPOT_V4_PERSISTENT_OPPORTUNITY_FORWARD_ACCEPTANCE_V1`

Runtime script:

`/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_persistent_opportunity_forward_acceptance_v1.py`

Exact code blob:

`ab4304ce67b94e4fcdc94c4cddecf6db1dbb43c3`

Runtime blob parity: **PASS**.

Code origin commit:

`e072d8b7796d13beb52499d901b33da7c009d205`

Latest gated branch head during deployment:

`65b95d1c0f34cc2adec82641e4d18bbeb650039c`

GitHub checks on that head:

- Spot Opportunity Recall V1 — **PASS**, run `34335481519`.
- Documentation Sync — **PASS**, run `34335481311`.

Scheduler:

```text
*/5 * * * * /bin/sleep 50; /usr/bin/flock -n /tmp/spot-v4-persistent-opportunity-forward-acceptance-v1.lock /home/coin_screener_v4_0_0_rc1_1/.venv/bin/python /home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_persistent_opportunity_forward_acceptance_v1.py >> /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_persistent_opportunity_forward_acceptance_v1/scheduler.log 2>&1 # SPOT_V4_PERSISTENT_OPPORTUNITY_FORWARD_ACCEPTANCE_V1
```

Autonomous cycle observed at `2026-09-09T09:35:51.741850Z`:

```text
decision        = WAIT_SAMPLE
candidate_total = 0
terminal_total  = 0
integrity       = PASS
automatic_promotion = false
```

Promotion remains human/review-gated even if the future decision becomes `PROMOTION_CANDIDATE`.

Runtime receipt:

`/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_persistent_opportunity_forward_acceptance_v1/deployment_receipt.json`

## 2. Entry Timing Paired Outcome V1

Model:

`SPOT_V4_ENTRY_TIMING_PAIRED_OUTCOME_V1`

Purpose: compare the factual production/paper fill with the immutable alternative 15M-structure + 5M-refinement entry on the same signal and market path.

The evaluator intentionally does **not** borrow the later factual structural invalidation as the earlier alternative stop. That would introduce look-ahead. This evaluator is corroborating timing evidence, not a promotion/risk gate.

Runtime script:

`/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_entry_timing_paired_outcome_v1.py`

Exact code blob after runtime/Git byte synchronization:

`dc7257c6d92ed7bda12af93bb531d4142f7cf533`

Runtime blob parity: **PASS**.

Exact Git commit containing the byte-identical evaluator:

`65b95d1c0f34cc2adec82641e4d18bbeb650039c`

Scheduler:

```text
*/5 * * * * /bin/sleep 35; /usr/bin/flock -n /tmp/spot-v4-entry-timing-paired-outcome-v1.lock /home/coin_screener_v4_0_0_rc1_1/.venv/bin/python /home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_entry_timing_paired_outcome_v1.py >> /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_entry_timing_paired_outcome_v1/scheduler.log 2>&1 # SPOT_V4_ENTRY_TIMING_PAIRED_OUTCOME_V1
```

Initial manual baseline at `2026-09-09T09:35:19.440250Z`:

```text
pair_total    = 3
pair_complete = 1
pair_pending  = 2
integrity     = PASS
status        = WAIT_SAMPLE
```

Initial pair observations:

### ATOMUSDT

- alternative entry: `1.806` at `20:09:59Z`;
- factual fill: `1.83` at `21:10:00Z`;
- timing lead: ~60 minutes;
- LONG entry improvement: +1.31%;
- both entries reached +4%;
- alternative +4 event preceded factual +4 event by **479 minutes**;
- alternative MAE was also smaller in this observed path.

### LSKUSDT

- alternative entry: `0.1045`;
- factual fill: `0.1096`;
- timing lead: ~156 minutes;
- LONG entry improvement: +4.65%;
- alternative reached +4% at `08:18:59Z`;
- factual side was still OPEN at the baseline observation.

### POWRUSDT

- alternative entry: `0.0520`;
- factual fill: `0.0506`;
- alternative was earlier but **2.77% more expensive** for LONG;
- alternative MAE was materially worse in the partial observed path;
- both sides were still OPEN.

The mixed result is important: earlier timing is not automatically better. The paired evaluator exists to measure this directly rather than assuming timing lead implies trading edge.

Runtime receipt:

`/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_entry_timing_paired_outcome_v1/deployment_receipt.json`

## 3. Active safety boundary

```text
READY_MUTATION=NO
STRATEGY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
AUTOMATIC_PROMOTION=NO
```

No service restart was required and the three existing R341 Futures cron entries were preserved unchanged.
