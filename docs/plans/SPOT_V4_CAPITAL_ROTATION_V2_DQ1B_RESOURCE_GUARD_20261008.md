# BOTTRADE Spot V4 — DQ1B resource gate before D1 recovery

Date: 2026-10-08 (WIB), single bounded session, one PR.
Git base: 24efceae6a70d03abee2c3898b5de9e28d86d15d (includes separate Macro Calendar PR #994, no DQ1B source change).

## Why this is required

Operator DQ1B dry-run at 2026-10-08T04:41:55Z proved BTCUSDT, ETHUSDT, ONEUSDT, LSKUSDT eligible on archive coverage: four symbols, last D1 October 5, two fully closed missing days to October 7, eight preceding contiguous D1 cutoffs.
However resource checks via SentinelX rose from load1=1.55 at 04:43:44Z to load1=2.16 at 04:51:26Z. At 04:51:26Z, MemAvailable=7,266,224 KiB, archive filesystem free=214,051,876,864 bytes, no detected backfill process.
The DQ1B source-only script from PR #993 had archive cutoff guards but did not enforce operational load/memory/disk constraints itself. No producer or live runtime execution has occurred.

## Additive fail-closed gate

Add a read-only resource check to scripts/spot_v4_capital_rotation_dq1b_bounded_resume_v1.py:

- load1 <= 1.5, using os.getloadavg(). Missing/non-finite data BLOCKS;
- /proc/meminfo MemAvailable >= 3 GiB. Missing data BLOCKS;
- free bytes of the canonical archive filesystem >= 120 GiB. Unavailable disk metadata BLOCKS;
- no CLI option to weaken these limits;
- preview emits resource_guard report without changing preview's archive-only eligible_to_execute flag (both resource_guard.passed and eligible_to_execute required for a safe actual run);
- `--execute` checks all original pinned SHA/clean checkout/approved root/no-write safeguards, then checks resource availability again IMMEDIATELY before producer invocation and refuses on failure;
- existing four-symbol D1-only one-worker producer, post-run cutoff and 8-bar verification remain unchanged.

Safety: This PR changes only the research preflight wrapper and its synthetic tests/docs. It does not run producer, install timer, alter Binance logic, change data freshness threshold, widen batch, or cut over E4/E5B runtime.

## Tests

Tested branch SHA before docs: 7c4268f93248f6e420cfc1d193b5dae04204184b.
SentinelX isolated /tmp exact Git checkout using stdlib unittest:
14/14 DQ1B tests PASS; 6/6 DQ1A tests PASS; Python compilation PASS. Full repo regression NOT RUN.
Synthetic coverage: load=1.5 accepted; load=2.16 rejected; disk under 120 GiB rejected; memory under 3 GiB rejected; unknown memory rejected; existing D1 cutoff and postchecks still PASS.

## Next step — NOT EXECUTED

Operator must use an exact source SHA checkout for `--execute` (not stdin-piped source), run a new preview with same four symbols, ensure resource_guard.passed=true at launch and immediately before producer. With reviewed operator consent, execute only BTC/ETH/ONE/LSK in one bounded D1 batch; inspect status, completed-cutoff post-verification, 7D consumer availability, and producer receipts. This PR does not perform any archive repair.
Current archive cohort 466 folders, 409 stale / 57 missing, plus older outliers; those require separate work. A four-symbol recovery does NOT restore T10 390 universe.

DECISION_AUTHORITY=NONE / EXECUTION_EFFECT=NONE.
READY/PAPER/TELEGRAM/BE/LIVE_MUTATION=NO.
ARCHIVE_WRITE=NO; PRODUCTION_DEPLOY=NO; SCHEDULER_CHANGE=NO.
