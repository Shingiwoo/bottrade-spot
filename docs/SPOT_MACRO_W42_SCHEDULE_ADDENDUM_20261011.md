# W42 safe rollover — October 11, 2026

## Failure mode
W41 calendar overlay pointer remains after W42 activation.
Previous macro parser fails closed because revision W42 is missing even though
the overlay pointer belongs to W41, causing possible W42 rollback.
New parser ignores ONLY old baseline overlay pointers; a broken pointer
belonging to W42 continues to fail closed.

## Official schedule verification
NAR Existing-Home Sales, September 2026: October 13, 14:00 UTC (21:00 WIB).
https://www.nar.realtor/press-releases/nar-statistical-news-release-schedule
Federal Reserve Beige Book: October 14, 18:00 UTC (October 15, 01:00 WIB).
https://www.federalreserve.gov/newsevents/2026-october.htm

The immutable schedule addendum contains no actual, consensus, previous,
surprise or BTC reforecast and cannot overwrite M1 frozen calendar events.
It is a schedule-only observational source without trading authority.
No new M2 job is scheduled for NAR or Beige Book without an approved adapter.

## Root operator cutover
Git tracked: deploy/spot_macro_w42/rollover_corrected.sh
Staged executable: /mnt/spot/ext/tmp/spot-macro-w42-rollover-corrected-20261011.sh

After merge:
sudo bash /mnt/spot/ext/tmp/spot-macro-w42-rollover-corrected-20261011.sh <NEW_EXACT_SHA> replace

Install mode confirms old timer has not fired, stops old 00:02 transient timer,
starts corrected 00:02 timer under distinct unit, restores original timer
if the new schedule fails. Original 00:08 official adapter timer is untouched.

At 00:02: verifies Git SHA and pinned preimage hashes; installs corrected M4
and schedule module, but pins the M1 validator, M9E event dispatcher, and M9
automation at legacy approved W42 commit 8beed3f6cedccd51413a8471a7b6b7dec52b5a57.
This is required to preserve the 00:08 adapter preimage hash guard.
Publishes W42 baseline and schedule addendum in causal order, validates
NAR as next event with no old W41 revision and no W41 reaction.
On failure, restores prior W41 pointers, backend modules and addendum pointer.
On success emits the original PASS_W42_BASELINE_ACTIVE receipt to
/mnt/spot/ext/tmp/spot-macro-w42-rollover-20261012.log for adapter timer dependency.

No trading/ranking/READY/auto-publish modifications.

## Validation
New W42 tests 10/10 PASS. Additional existing regression tests have
22 PASS, 5 pre-existing FAIL reproduced in unmodified main, 1 skipped.
Known historical test failures: M3 source_complete expected true; M9E
legacy overlay tests expected old scheduling/precedence.
Tests and Bash syntax run before publishing.
