# P1.1 Stage V2 — New immutable release preparation (unexecuted)

**Date:** 2026-10-13 WIB. **Status:** SOURCE_PREVIEW_ONLY / NO_ROOT_STAGE / NO_CUTOVER.
**Stack:** main `aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6` → #1153 `2748d767650b23ac066686e9d56daba4580c8bf1` → #1184 `b7232c6c508ae55e51405fde3916734958539af4`. Standalone V2 #1183 `1e6323eb48b57711967f5dfa0cbf3c462de96f0e` is unmerged. Neither draft PR has independent APPROVED review.
**Old P1 candidate:** 45 paths / 2930 Git blobs (still frozen); **new preparation:** 57 exact changed paths / 2942 Git blobs against main after adding this runbook, one new stager and its test; prior immutable `0e90dfb0889684d185f97d5e8097c054d04e7258` = 2888 blobs.
**NEW SOURCE OPERATOR (not executed):** `scripts/ops/spot_v4_s8_p1_v2_immutable_stage_inert_20261013.py`.

## Immutable design
- Strict full changed-file equality (57 paths), exact 2942 Git files, verified Git SHA-1 blobs from git tree, five wire code/test blob pins matching #1184, 10 immutable S8 sensitive blob pins matching `0e90df`, five Social Radar pins matching main; any altered pin fails closed.
- Root-only, private trusted operator, `git HEAD == origin/main == GitHub remote main == --source-sha`; clean exact merged main checkout only, not PR/draft SHA. Frozen original S8 venv + previous-release bytes, pointers, five disabled candidate units, three existing active timers, PAPER cutover absent; never accept unapproved delta drift.
- If separately approved in a **future** session, it would copy only a new source/venv immutable candidate to its own new path with `--help` smoke, no activation, no market scanner, no cron/service restart, no PAPER/Telegram/BE/LIVE/READY and no root approval marker. Rollback confined to its own newly staged output, prior releases unchanged.
- The original 45-path P1 stager is NOT edited or used. Historical once-only Phase78 operators remain CONSUMED and must NOT be called. Existing BS Stage child does **not** pass the optional V2 exact release argument; even staging inert will not activate Stage V2.
- Deployment is NOT authorized until exact final merged-main SHA, independent APPROVED reviews of #1153 / #1183 / #1184 and this new operator, SHA256-verified operator bytes, new separate root staging authorization, rollback check, and genuine natural BS-only owner acceptance. Do not run staged operator with this candidate SHA.

## Verification
- Source-only tests: `tests/ops/test_spot_v4_s8_p1_v2_new_immutable_preview_20261013.py` plus exact P1/V2/S8 QA and canonical governance/docs sync. Historical P1 `27 PASS` belonged to 45-path old SHA and is NOT a release gate for 57-path new SHA.
- S8 public-market UDS 55-second Stage deadline requires **actual** protected subprocess measurement during separately approved natural acceptance. Static `timeout=55` and synthetic fixture are not an observed SLA.
- Release receipt, root staging and natural T0/T1/T2 are UNOBSERVED. The only three-stage persistence proof is synthetic.
- Next: independent review → re-pin reviewed merged main SHA/tree after merge → root inert staging with new unique receipt → natural BS-only acceptance → P2 API/P3 UI.

`P0_PASS / P1.1_WIRE_SOURCE_QA_PASS / NEW_IMMUTABLE_PREVIEW_PENDING_QA / P1_RUNTIME_HOLD / NO_CUTOVER`.

## Exact candidate source QA closure — 2026-10-13

- **Source-tested candidate SHA** `9045f6b584dfd5c65e5d71ca1b080ac36a86b2f9` (post-commit docs-only checkpoint may change HEAD, never the tested script/test bytes). 57 changed paths, 2942 Git blobs exactly; 45-path original P1 inert operator remains byte-identical to PR #1153.
- **QA actual:** `539 passed in 6.52s` for 26 NEW immutable preview tests plus 513 targeted owner/P1/V2/S8 market-UDS/credential/rollback source tests. Full repository suite not asserted. New preview suite standalone: `26 passed`.
- **Policies:** `DOCUMENTATION_SYNC=PASS`, `CANONICAL_GOVERNANCE=PASS`, base main `aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6`.
- **READ-ONLY VPS:** original immutable `0e90df...` app and venv root-owned directories with mode 0755; S8 candidate services all five inactive/disabled; three legacy timers active/enabled; `/etc/bottrade-spot-s8/APPROVED_STAGE_V2_WRITER.json` absent. Effective S8 unit source pointers match pin set: BS `1dfe2c311d9a24af351d9370028224529be1340f`, PAPER `51f13dc2d670b1c47974a1bd7d33e6bdf897aa46`, market/Telegram brokers `3b433d6758c152d1a01166e0ae2fd08971e51303`. Operator NOT executed.
- **Review / release stop:** three underlying PRs not approved/merged, current `main` remains old source. Recheck GitHub SHA/reviews before any future release action. No exact merged-SHA root staging, no natural T0/T1/T2 and no real 55s UDS latency proof. NO_CUTOVER.
