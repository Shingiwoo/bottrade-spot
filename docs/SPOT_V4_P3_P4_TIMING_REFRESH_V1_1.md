# Spot V4 — P3 → P4 Timing Refresh V1.1

Status: **DEPLOYED / CONTROLLED PASS / AUTONOMOUS PASS** on shadow/research only. LIVE remains hard-blocked.

V1.1 is a compatibility wrapper over `SPOT_V4_P3_P4_TIMING_REFRESH_V1` that preserves lane ownership explicitly:

```text
FAST / MEDIUM
  → exact P3-bound native timing refresh
  → pinned 15M owner + 5M refinement + 1H non-blocking policy

SWING
  → no FAST/MEDIUM timing builder
  → existing SPOT_V4_SWING_TIMING_ADAPTER_V1
```

A P4-eligible SWING route is therefore recorded as `TIMING_REFRESH_DELEGATED_SWING_ADAPTER` and is not treated as a timing-refresh integrity failure. P4 continues to validate SWING through its pre-existing `--swing-timing-latest` input.

The V1 safety, exact-identity, provenance, runtime dependency pin and no-mutation contracts are unchanged. No READY, PAPER execution, Telegram or LIVE authority is added.

## Deployment acceptance — 2026-09-16

Source merge SHA:

```text
cc186ce0e5bc66236d0ed787cc4d4a471345bfc4
```

Active scheduler wrapper:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_p3_p4_shadow_intake_v1/run_v1_3.sh
```

Runtime exact-parity checks passed for:

```text
base Git blob     4f2dc928844261ec2d669de7d60764a1b78b7752
wrapper Git blob  6c3e0c2e5b48913fff40becc082859f73c1edfd5
run V1.3 Git blob 2e3ecb12cd20ab350ce182badf3dc87c2d9ae28e
```

The first controlled attempt aborted before cron cutover because the base source was initially staged under the wrong runtime filename. The active cron remained V1.2. The base was then installed under the filename expected by the wrapper, exact Git parity was revalidated, and the second controlled attempt passed.

Autonomous FAST/MEDIUM evidence after cutover:

```text
SPOT_V4_P3_P4_TIMING_REFRESH_V1_1
integrity = PASS
route_count = 10
TIMING_REFRESH_ENTRY_WINDOW_OPEN = 1
UPSTREAM_BLOCKED = 9
```

No SWING route was present in that forward cycle, so `delegated_swing_count=0`; SWING delegation itself remains covered by the V1.1 regression contract and was not replaced with FAST/MEDIUM timing semantics.

Final chain remained fail-closed:

```text
canonical_ready_paper_count = 0
LIVE execution = HARD_BLOCKED
BE authority = NO_CHANGE
READY/PAPER/Telegram/LIVE mutation = false
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_p3_p4_shadow_intake_v1/deploy.receipt.timing-refresh-v1.latest.txt
SHA256 4102c3b2f79f336960b9878d720a57b589383d5c2f95f3b30fd40ce6ca2fcc05
```
