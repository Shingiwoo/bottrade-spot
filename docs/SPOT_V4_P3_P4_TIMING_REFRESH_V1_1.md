# Spot V4 — P3 → P4 Timing Refresh V1.1

Status: implementation candidate; shadow/research only. LIVE remains hard-blocked.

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
