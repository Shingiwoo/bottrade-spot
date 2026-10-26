# Spot V4 M11 — Adaptive Signed Current-Stage Coverage

Date: 2026-10-27
Status: PASS_M11_ADAPTIVE_CAUSAL_COVERAGE_DEPLOYED

## Root cause

M11 was healthy but Native WATCH was hard-bounded to five exact-current Opportunities per five-minute cycle. With current cohorts around 68-79 rows, separate active-Generation and other rotations could revisit a row after the one-hour causal Stage event window.

## Repair

PR #1699
Merge: 71b1c5f4f5f5d4c35106d616a27a9cec5134c208

Native WATCH now uses adaptive bounded sampling:
- minimum 5;
- maximum 8;
- target revisit 12 five-minute cycles;
- active-Generation and other exact-current cohorts are independently sized;
- spare bounded capacity goes to the longer revisit interval;
- legacy/non-native remains exactly 5.

No Stage transition logic or taxonomy changed.

## Performance decision

A fixed 12-row prototype was rejected: copy-state wall approximately 41 seconds.

Adaptive copy-state benchmark:
- checked 6;
- wall approximately 26 seconds;
- one genuine causal INITUSDT PRE_GAINER / BASE_CONFIRMED signed receipt found in the copy;
- no production state mutation.

## QA

208 PASS focused M11/M37/S11.
118 PASS owner/hotpath/runtime.
Compile and diff check PASS.

## Production acceptance

Release: /opt/bottrade-spot/releases/71b1c5f4f5f5d4c35106d616a27a9cec5134c208

Natural cycle:
- wall 194.131 seconds;
- exit 0/SUCCESS;
- M11 checked 7;
- Native WATCH checked 7;
- signed Stage receipts appended 0 because no new causal Stage event existed in the selected batch;
- M21 latency approximately 188.869 seconds;
- timer active/enabled.

Exact scheduler coverage using current rows:
- eligible 68;
- active Generation 39;
- other exact-current 29;
- batch 7;
- 68/68 seen within twelve cycles;
- latest first visit cycle index 9, about 50 minutes;
- legacy batch remains 5.

This proves observation coverage, not universal Stage existence. A coin without a verified signed transition remains explicitly UNAVAILABLE.

## Safety

M11 remains observation-only with decision authority NONE. No new scanner/service/timer, no synthetic Stage, no symbol-only Stage join, no future/outcome inference, and no M19/M21/Primary-4/Telegram/PAPER/BE/LIVE changes.

Receipt:
/mnt/spot/research/ops_audit_receipts/root/m11_stage_hourly_coverage_session_20261027.json

SHA256:
a79d86d3839accb4e10005168f982b7f35f9800a82a70537f4cc6d1173d98ef3

## Next primary work

M10 1W structural coverage for SWING. Conditional closed-1m FAST micro-trigger follows after that.
