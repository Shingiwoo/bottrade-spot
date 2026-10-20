# M9A/M9E Macro Readiness Audit V1 — 21 October 2026

Status: SAFE / READ-ONLY / no trading authority. Per SOP Weekly Macro BTC v1.4, do not promote a headline, unofficial estimate, or unsupported source into verified official actual.

## Real M9A scheduler: resolved

The previously disabled "webanalisa-macro-automation.timer" is NOT the current Macro producer for BOTTRADE-SPOT. Read-only systemd and Python inspection of production shows:

```
spot-v4-unified-bs-v1.timer (active/enabled, every 5 minutes)
  -> spot-v4-unified-bs-v1.service
  -> app/scripts/spot_v4_strategy_matrix_shadow_v1.py
  -> _run_macro_automation_sidecar(app_root)
  -> screener_v33.spot_v4.macro_automation_v1.automation_tick()
  -> research/spot_v4_weekly_macro_context_v1
```

The Unified sidecar is fail-open so a healthy BS process alone does not mean M9A passed; verify fresh M9A run JSON and error status. Configuration plus active timer is NOT a per-run process ancestry audit. Never enable the disabled extra timer while this pipeline is active.

## Audit

```bash
python3 scripts/spot_v4_macro_m9a_readiness_audit_v1.py \
  --state-root /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1 \
  --inspect-production-launcher
```

The script reads the frozen baseline pointer, M9A latest run/state, two read-only unit files, and the launcher code, and issues only `systemctl is-active/is-enabled` inspections. It neither restarts/enables timers nor changes research files, events, M1/M3/M7, READY, PAPER, BE, LIVE, or trading orders. Exit 0 = recent healthy M9A run record; exit 2 = missing/stale/error/flags/weekly mismatch. Launcher status appears separately and must not be confused with per-run proof.

## S&P Global US Flash PMI, 23 October

Two W43 events remain `UNSUPPORTED` in M9E: US Manufacturing Flash PMI and US Services Flash PMI. Frozen M1 source schedule is TD Economics rather than S&P official actual. On 21 October 2026 direct HTTPS from VPS to several known S&P Global press/research pages returned 403. S&P official October economic outlook says flash PMI is scheduled for 23 October, but those webpages do not include the unreleased official actual.

Do not bypass controls or guess URLs/figures. Future official M2 adapter requires sanctioned publisher access with date, release period October 2026, exact US component/metric identity and independent Manufacturing/Services values. Fail closed to WAIT_OFFICIAL until verified; do not substitute Composite for Services, September for October or external calendar values for the official figure.

## Validation

```bash
python -m pytest -q -p no:cacheprovider tests/test_spot_v4_macro_m9a_readiness_audit_v1.py
```

13 dedicated tests cover latest-run validation, source mutation protection, active canonical timer, disabled canonical timer, incorrect path, and duplicate timer warning. This is a monitoring/audit tool, not the PMI actual adapter.
