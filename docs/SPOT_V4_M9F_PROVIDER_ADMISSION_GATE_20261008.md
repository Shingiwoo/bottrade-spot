# M9F Provider Admission Gate — research-only

**Date:** 8 October 2026
**Source authority:** Weekly Macro BTC V1.3 + SOP Crypto V2.1
**Activation:** Not deployed to trading runtime. `SPOT_V4_MACRO_REACTION_AUTO=0`.

## Purpose

M9F must not turn a formatted JSON quote into a trusted cross-market
economic reaction. The existing source normalizer checks the instrument,
unit, timestamp and freshness; it does not by itself establish that the
provider has legally permitted automated use or direct US Treasury yield
coverage. This phase adds an independent provider authorization gate.

## Required operator-reviewed records per series

For **each** of US2Y, US10Y, DXY, WTI:

- explicit source provider ID matching the live observation
- exact instrument identity and numeric unit
- `license_record_id` and `approved_by`
- `approval_status=ACTIVE`, date of approval and future expiry
- `authorized_use=AUTOMATED_INTRADAY_INTERNAL`
- `live_market_data=true` and documented provider delay <=120 seconds
- causal timestamps: observed <= retrieved <= checkpoint cutoff

Missing/unapproved/expired sources return `WAIT_PROVIDER_APPROVAL` with
per-instrument reasons. Sample fixtures and Yahoo/chart unknown sources
cannot be treated as approved; this check is not a license grant.

The optional source registry is a **hypothetical research document until
operator-verified**. Merely filling `license_record_id` or
`approved_by` strings in a JSON file does not prove permission or
provide a signed entitlement. Real provider approval must be separately
reviewed before the system could be deployed to production.

## Driver and CLI

- `macro_m9f_provider_approval_v1.py`: pure source policy audit and
  `evaluate_m9f_authorized_checkpoint_dryrun()`, calls existing
  checkpoint dry-run only when four source profiles pass.
- Approved controlled dry-runs include `provider_registry_sha256` for
  deterministic review and never write M3 snapshots.
- `scripts/spot_v4_macro_m9f_provider_approval_probe_v1.py`:
  read-only, default missing-policy probe; no HTTP, no files created.

Example:

```bash
PYTHONPATH=. python3 scripts/spot_v4_macro_m9f_provider_approval_probe_v1.py \
  --as-of 2026-10-08T12:30:00+00:00
# WAIT_PROVIDER_APPROVAL / approved_count=0
```

## Provider research findings and cost guardrail

Trading Economics documents bond-yield and intraday market API
capabilities but requires a subscribed API key. Its paid plans are not
an approved expense, and **none was purchased** in this phase.

Earlier research calls showed no verified US2Y 5-minute direct yield
feed from the sources tested. The available public US10Y, DXY and oil
quotes were incomplete, delayed, or not licensed/validated for M9F
production automation.

No paid source is configured, no credential is stored or fetched, and
there is no decision/READY/Paper/Telegram/BE/LIVE authority.

## Gate sequence for eventual live reaction

```text
Verified immutable M2 actual
  -> active licensed providers for all 4 instruments
  -> source and timestamp audit
  -> fresh 5-minute BTC evidence
  -> T0 / +5m / +15m / +1h / +4h due and unexpired
  -> build M3 snapshot (dry-run)
  -> archive canary
  -> natural full event validation
  -> ONLY THEN assess independent operational deployment.
```

**Current acceptance:** provider verification and automatic M9F
activation remain BLOCKED. Controlled fixtures prove logic, not data
source availability or trading profitability.