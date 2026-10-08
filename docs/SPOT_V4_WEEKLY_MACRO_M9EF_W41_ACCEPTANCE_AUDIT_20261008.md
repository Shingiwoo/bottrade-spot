# Weekly Macro M9E/M9F — Acceptance Audit (8 Oct 2026)

## Git-first receipts

- Repo: `Shingiwoo/bottrade-spot`
- Calendar overlay code: PR [#980](https://github.com/Shingiwoo/bottrade-spot/pull/980), merged SHA `b3f9e2be1236ae6854ce36ca0386e41392d7011e`.
- Verified event schedule review-only input: PR [#984](https://github.com/Shingiwoo/bottrade-spot/pull/984), merged SHA `0f0b6f565815d9f62a33a469aef66dfad06f0daa`.
- Exact SHA `0f0b6f56...` checked out in SentinelX isolated worktree `/mnt/spot/ext/repos/weekly-macro-m9ef-20261008`.
- 62/62 tests PASS (M4/M7/M9E/M3/M9A), Python compile PASS, JSON syntax PASS, Git diff check PASS.
- This is **source/test acceptance only**. It is NOT a production deployment receipt.

## Verified runtime observations (SentinelX `control-plane`, 02:20 UTC)

- Frozen baseline ID `MW-2026-W41-CANARY-v1`, content hash `35cf04628bf43ac18c8ea481945fdc329146a9fe4cdfbe8346e47d98b256f7ea` matched.
- Active revision `MW-2026-W41-R1-POST-FOMC` remains unchanged.
- Loopback `/api/v3/live-root`: HTTP 200; macro AVAILABLE; path `PULLBACK_NEAR_REBASE`, `MINOR_REVISE`; `source_complete=true`, `degraded_sources=[]`.
- **NEXT EVENT remains null** (calendar review fixture is NOT an activated immutable overlay).
- `decision_authority=NONE`, `ready_effect=NONE`, `execution_effect=NONE`. No READY/Paper/Telegram/BE/LIVE changes performed by this work.
- Automation state `automation/latest_automation_state.json` was absent, and M9E dispatcher module absent from deployed app at audit time.

## Verified blockers — do not claim PASS

1. **Privileged cutover:** `deploy/weekly_macro_m9e/cutover.sh` explicitly demands EUID root, but SentinelX user `sentinelx` (UID 994) has sudo denied (`sudo: I'm sorry sentinelx. I'm afraid I can't do that`). Runtime `/etc/bottrade-spot/spot-v4-unified-bs.env` not readable for this user. Obtain explicit authorized root-run facility, do not bypass restriction.
2. **Calendar operational publishing:** Existing immutable R1 has no Oct 8/9 additional events; #980 introduces M7 revision event merge, but review-only #984 fixture is not live. Implement/publish separate immutable calendar overlay or a properly reviewed new M7 revision, preserving original R1 and frozen baseline as required. Revalidate active revision identity requirement before changing pointer.
3. **M9E event provider gap:** `macro_event_dispatcher_v1.py` schedules jobs only from frozen baseline. Its official adapters support BEA trade and FOMC minutes, **not** DOL initial claims / UMich sentiment. Must extend causal event identity/adapters and bound retry. Do not infer actual or pretend old manual M2 is automatic.
4. **M9F automatic M3 missing:** Existing `macro_reaction_snapshot_v1.py` is a builder/publisher, NOT verified automatic checkpoint dispatcher. Implement scheduler, live BTC and DXY/US2Y/US10Y/oil/flow evidence, T0/T+5M/T+15M/T+1H/T+4H causal snapshots, missing-source fail closed, and regression/canary. Keep `SPOT_V4_MACRO_REACTION_AUTO=0` until proven.
5. **Activation:** After Git implementation, tests, PR merge, root-authorized exact SHA cutover, parity, natural cycle, verify M2 OFFICIAL_ACTUAL and M3 automatic snapshots, current context NEXT EVENT and UI. Record root deployment receipt; maintain WEEKLY/REFORECAST/POSTWEEK/AUTO_PUBLISH OFF.

## Official schedule review inputs (not actuals)

- Initial Jobless Claims: Thu 8 Oct 2026, 12:30 UTC / 19:30 WIB; official DOL newsroom `https://www.dol.gov/newsroom/releases`.
- University of Michigan Consumer Sentiment October preliminary: Fri 9 Oct 2026, 14:00 UTC / 21:00 WIB; primary release `https://www.sca.isr.umich.edu/`.
- Consensus, previous and actual remain NULL in the reviewed input; require dated provider verification and actual verified publication.

**Overall acceptance: NOT PASS.** Never mark M9E/M9F production enabled from test success or an HTTP 200 alone.
