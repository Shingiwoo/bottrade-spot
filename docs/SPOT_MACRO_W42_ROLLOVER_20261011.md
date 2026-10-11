# W42 Macro baseline rollover: 12–18 October 2026

Scope: SOP Weekly Macro BTC V1.4 conditional forecast; baseline contract V1 accepts V1.1 and V1.4.

## Evidence and coverage
Official BLS, Census and Fed dates: CPI 14 Oct 19:30 WIB, PPI+Retail 15 Oct 19:30 WIB, import/export 16 Oct 19:30 WIB, industrial production 16 Oct 20:15 WIB.
Six events frozen. Calendar PARTIAL, unverified consensus NULL, forecast confidence LOW.
BTC ref $83,008.29 Binance spot on 11 Oct 2026; conditional levels in baseline.
Existing W41 event, revision and reaction remain immutable. W42 loader filters events and revisions by baseline ID and week.
All order/signal/READY authority remains NONE.

## Deployment
One authorized command can install exact Git-SHA root timer to activate baseline at 12 Oct 00:02 WIB:
sudo bash /mnt/spot/ext/tmp/spot-macro-w42-rollover-20261011.sh COMMIT_SHA install

Root job applies new macro parser and baseline validator atomically, freezes and activates baseline, validates W42 no W41 leak, backs up W41 pointers and two backend Python files and reverts if failed.
No web/UI release cutover, no scheduler changes, no automatic macro forecast publishing.
Post-deploy verify new macro context after next natural Unified BS cycle.

## Remaining work
Official Claims HTTP403 fallback; 2 expired PENDING job statuses; timestamped M3 reaction; M7 reforecast; postweek scoring. Do not enable broad autopublish.

## Known limitations
W42 baseline is intentionally PARTIAL for consensus and missing nonprimary sources.
M7 revision validator on production still enforces legacy version and must be
audited separately before publishing first W42 revision. Auto-reforecast remains OFF.

## Rollover dispatcher/lifecycle guard
W42 scheduler ignores W41 active revision/overlay pointer.
Unsupported M2 auto-adapters (including CPI/PPI/retail) are reported as PARTIAL_UNSUPPORTED_EVENTS, not queued for guaranteed dead-letter.
Automation expires historical PENDING/RETRY jobs after causal expiry with immutable receipt, no fabricated actual.
Root installer guards and backs up four exact production macro Python modules.
