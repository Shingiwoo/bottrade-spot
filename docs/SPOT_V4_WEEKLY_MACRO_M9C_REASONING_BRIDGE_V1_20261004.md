## ChatGPT operator automation schedule and provenance audit — 29 Oct 2026

The existing weekly ChatGPT task was updated and re-read successfully: Sunday **19:00 Asia/Jakarta**, weekly from 1 Nov 2026. It now requires M9B packet verification BEFORE generating an M9C provider result, exact source hash/cutoff binding, explicit macro NAIK/TURUN/STABIL + numeric range, BTC BASE/BULL/BEAR, and M9D authorization before any M1 publication. `SPOT_V4_MACRO_AUTO_PUBLISH=0` remains mandatory. This is **not** proof that W45 completed; no additional service or timer was created.

Forensic correction: the previous task **did run** Sunday 25 Oct at 17:00 WIB and produced an immutable W44 **operator PARTIAL** forecast at 17:52 WIB with genuine evidence and receipts, but **not canonical M1**. The original W44 M9B packet was created later, with source cutoff 25 Oct 20:41 UTC, while the operator cutoff was 10:50 UTC. The operator output has a different schema from M9C reasoning results; its receipt has M9C called=false, M9D activated=false, M1 published=false. No existing M9C reasoning result was found. Never import this older independent operator forecast as though it had been produced from the newer M9B packet, or rewrite frozen W44.

At audit time, W45 M9B packet/results are absent and `WEEKLY_AUTO=false`; W45 end-to-end production status remains **BLOCKED / NOT VERIFIED**. Sunday execution and exact M9B→M9C→M9D artifacts must be verified separately. Rollback only through editing the existing ChatGPT task; do not change VPS flags, historical state, or trading.

---

## Production repair — Forecast-first candidate acceptance (29 October 2026)

**Owner/user rule:** Library `SOP-Weekly-Macro-BTC-v1.4.md` addendum 29 Oct and `AGENTS.md`: predicted macro actual MUST contain both a directional claim **NAIK/TURUN/STABIL vs prior period** and numeric low–high range with confidence, plus separate BTC BASE direction and BULL/BEAR scenarios. Calendar-only M1 is not successful weekly prediction.

**One verified issue:** Original existing `macro_reasoning_bridge_v1.py::extract_weekly_baseline_candidate` accepted provider baseline with `forecast_actual_ranges=[]` and no BTC directional field so M9C `m1_validation=PASS` could be misread as a complete pre-release forecast. W44 real M1 `MW-2026-W44-OPERATOR-PARTIAL-v1`, published 26 Oct 03:43 WIB, has 0 forecast rows; M9E official actual continued even though no W44 reasoning result exists. **Frozen historic W44 stays immutable.**

**Repair / Git:** Code PR <https://github.com/Shingiwoo/bottrade-spot/pull/1760>, source commit `fa2dbcd3f586f3f8f3df5ce1634a48874e4ff5e1`, merged main `f8ed7f6e42c04627f76e53998057d41b7effda18`. One existing M9C module and existing M9C tests only, no schema/collector/provider/service/timer added and no writer authority. New deterministic acceptance gate requires:

- nonempty `forecast_actual_ranges`, with one row for every **HIGH** impact event in M9B calendar; matching IDs, no duplicates/unknown events;
- explicit `expected_direction=UP/DOWN/FLAT` consistent with finite `point_forecast` compared to sourced `previous_original` or `previous_revised`, plus finite `low<=point<=high`, unit, confidence, method and evidence rationale;
- `previous` and `public_calendar_consensus` match the M9B source packet, with verified `source_consensus` and `consensus_as_of`; missing evidence fails closed rather than inventing consensus;
- `forecast_created_at_utc` between source cutoff and provider completed_at and strictly earlier than official event T0; baseline generated strictly before target week's `valid_from`;
- existing BTC path `base_direction=UP/DOWN/SIDEWAYS`, and nonempty BASE/BULL/BEAR scenario paths.

**Tests:** 37/37 existing M9C tests (including new positive/negative direction/range/timestamps/cross-source tests) PASS via exact VPS application Python environment; `pytest` not installed there, so ran functions against a small in-process `pytest.raises` compatibility shim and real temporary directories, **not** a claim of official pytest test runner. Existing CLI request/import/immutable candidate tests also PASS. Python compile PASS; current source worktree clean.

**Production deploy:** Installed the exact M9C existing file by SHA256-guarded atomic one-file overlay, no process restart, without changing active W44 baseline, M9E/BS/PAPER services/timers, M2 data or authority. Previous runtime file SHA256 `462577edf087869d9a282a4b721054a0f6f7e368564fb5d382adb8438ee2dbb4`; new SHA256 `b206f2812e3eea7427139e781bef833a5fa3856e272447f86c48c0acefd42306`. Real runtime Python import from deployed app verified the **synthetic fixture-only** test forecast `DOWN 2.7–2.9` accepted and empty W44-style forecast rejected with `FORECAST_FIRST_REQUIRED`. Real W44 frozen M1, supplied to validator read-only, also fails this gate, as intended. Web `/api/v3/macro-roadmap` HTTP200, authority/effects NONE; original W44 data remains untouched.

**Receipt/rollback:** `/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_MACRO_M9C_FORECAST_FIRST_fa2dbcd3_20261029/deploy.verify.receipt.txt` SHA256 `3e6661eb1999ce7d626b42a9077e14b537d94a0807eba22cd804b373fb3283f4`; original file backup `backup/screener_v33/spot_v4/macro_reasoning_bridge_v1.py`. Rollback only this M9C file to original hash, re-run runtime smoke; do not delete historical M1 or M2.

**Known blocker, NOT repaired by this scoped change:** M9C is a restricted external provider bridge and **does not itself run a language model**. Production has zero `reasoning_results`, no W45 packet as of 29 Oct 14:xx WIB, and M9A `SPOT_V4_MACRO_WEEKLY_AUTO=false`, `SPOT_V4_MACRO_AUTO_PUBLISH=false`. This patch prevents false success only, **does not produce W45 predictions** and must not be represented as the complete restoration of Sunday forecast publication. A separate one-issue audit must verify the original M9B→M9C external provider interface and flags; hard-freeze forbids adding a new executor/service/timer or any fabricated prediction.

---

# Spot V4 Weekly Macro — M9C Reasoning Bridge V1

Status: COMPLETE / CONTROLLED-DEPLOYED / DARK
Date: 2026-10-04
Parent plan: docs/plans/SPOT_V4_WEEKLY_MACRO_M9_FULL_AUTOMATION_V1_20261004.md
Base SHA: dfa04f19be1bf9933bd1b02a262000f1fe629067

## Purpose

M9C implements the restricted bridge between M9B source evidence and a future
M1 baseline publication step.

~~~text
M9B source packet
→ immutable reasoning request
→ approved provider transport
→ imported reasoning result
→ deterministic hash/cutoff/provenance checks
→ existing M1 prepare_baseline() validation
→ immutable baseline candidate
→ NOT_PUBLISHED
~~~

M9C does not call publish_baseline() and cannot activate M1.

## Canonical contracts

~~~text
SPOT_V4_MACRO_REASONING_REQUEST_V1@1.0.0
SPOT_V4_MACRO_REASONING_RESULT_V1@1.0.0
SPOT_V4_MACRO_BASELINE_CANDIDATE_V1@1.0.0
SPOT_V4_MACRO_REASONING_PROVIDER_ENVELOPE_V1@1.0.0
~~~

Request binds:
- request_id and request type;
- creation/deadline timestamps;
- target week;
- source cutoff;
- exact M9B packet hash;
- exact source-manifest hash;
- required output schema;
- optional current baseline/revision/context identities;
- NONE authority.

Result binds:
- immutable result identity;
- request identity;
- approved provider and provider-run identity;
- start/completion times;
- source packet and source-manifest hashes;
- output schema;
- output payload hash;
- reasoning provenance;
- explicit status/error;
- NONE authority.

## Provider abstraction

Supported contract names:

~~~text
EXTERNAL_CHATGPT_AUTOMATION
APPROVED_OPENAI_API_PROVIDER
OPERATOR_FALLBACK
~~~

M9C itself performs zero provider network calls.

EXTERNAL_CHATGPT_AUTOMATION and OPERATOR_FALLBACK use a restricted file bridge.
The API-native provider name is only an executor contract and requires:
- explicit api_native_approved=true;
- an explicit model;
- separate secret/config/security review;
- execution outside this M9C module.

No API key or paid API dependency is committed.

## Current OpenAI documentation review

OpenAI documentation was rechecked on 2026-10-04.

Current guidance supports the Responses API for model requests and recommends
Structured Outputs / JSON Schema when machine-validated structured results are
required. In the Responses API the structured-output definition is carried in
text.format.

M9C records structured_output_preferred=true for an approved executor, but does
not implement the OpenAI network client. A future API-native executor must be a
separate reviewed change and must preserve the same reasoning request/result
contracts.

## Binance documentation review

Binance developer documentation was also rechecked. M9C introduces no new
Binance endpoint, collector or market-data behavior. BTC evidence remains the
M9B/SOP packet responsibility and is bound by input_packet_hash.

## Source-packet gate

Default:
- READY_FOR_REASONING accepted;
- PARTIAL_READY_FOR_REASONING rejected.

PARTIAL may be accepted only through the explicit
allow_partial_source_packet=true request flag. The decision is recorded in the
request.

WAIT_SOURCE and FAIL_CLOSED never reach reasoning.

## Causal guards

M9C rejects:
- request cutoff after request creation;
- provider start before source cutoff;
- provider completion before start;
- provider completion after request deadline;
- input packet hash mismatch;
- source-manifest hash mismatch;
- output-payload hash mismatch;
- baseline generated before source cutoff;
- baseline generated after reasoning completion.

## No hallucinated provenance

A candidate baseline may cite only source IDs present in the bound M9B packet.

For weekly scheduled events, M9C verifies against the source packet:
- event identity;
- event name/category/importance;
- schedule source;
- UTC/WIB timestamp;
- verification status;
- previous values;
- consensus/source/as_of.

A provider cannot silently upgrade an unverified/partial calendar event to
VERIFIED.

## Deterministic M1 validation

After bridge-level causal/provenance checks, M9C calls existing:

~~~text
prepare_baseline()
~~~

from macro_baseline_v1.py.

Therefore existing M1 rules remain canonical, including:
- exact M1 schema/version;
- seven-day week;
- frozen status;
- no released official actual;
- source manifest required;
- authority NONE;
- stable content hash.

The output is wrapped as SPOT_V4_MACRO_BASELINE_CANDIDATE_V1 with:

~~~text
m1_validation = PASS
publish_status = NOT_PUBLISHED
auto_publish_enabled = false
requires_m9d_publication = true
~~~

## Retry / immutability

Reasoning requests are immutable.

Provider results are persisted by request_id/result_id so retries do not
overwrite earlier attempts.

Baseline candidates are immutable.

No active M1 pointer is created by M9C.

## Validation

~~~text
M9C targeted               = 31/31 PASS
relevant M1-M9C regression = 182/182 PASS
Python compile             = PASS
git diff --check           = PASS
~~~

Local deterministic bridge resource probe:

~~~text
iterations                 = 500
total                      = 303.167 ms
per request/result cycle   = 0.606333 ms
provider network calls     = 0
candidate publish status   = NOT_PUBLISHED
auto publish               = FALSE
max RSS                    = 85,012 KB
~~~

The max RSS includes the Python/test fixture environment; M9C itself does not
spawn a provider client or network session.

## Authority boundary

~~~text
publication_authority      = NONE
decision_authority         = NONE
ready_effect               = NONE
execution_effect           = NONE

M1_PUBLISH                 = NO
M1_ACTIVE_POINTER_MUTATION = NO
READY_MUTATION             = NO
PAPER_MUTATION             = NO
CANONICAL_TELEGRAM_MUTATION= NO
BE_MUTATION                = NO
LIVE_ORDER_CHANGE          = NO
~~~

M9D publication/activation remains out of scope.

## Final controlled-deploy closeout

M9C capability is controlled-deployed from exact Git SHA:

~~~text
DEPLOY_SHA=3de712f6803594fa384cd7bb6c34a7f7b8d31916
TARGETED_TESTS=31/31_PASS
RELEVANT_M1_M9C_REGRESSION=182/182_PASS
STAGE_PARITY=2/2_PASS
RUNTIME_PARITY=2/2_PASS
PY_COMPILE=PASS
ISOLATED_REASONING_BRIDGE=PASS
PROVIDER_NETWORK_CALLS=0
API_NATIVE_EXECUTION_IN_M9C=NO

PRODUCTION_REASONING_REQUEST_CREATED=NO
PRODUCTION_REASONING_RESULT_CREATED=NO
PRODUCTION_BASELINE_CANDIDATE_CREATED=NO
M1_ACTIVE_POINTER_CREATED=NO
AUTO_PUBLISH=NO
M9_ENV_FLAGS_SET=0

NEW_SERVICE=NO
NEW_TIMER=NO
SERVICE_RESTART=NO
M1_PUBLISH=NO
M1_M8_POINTER_MUTATION=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
CANONICAL_TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO

LEGACY_MACRO_SHADOW_ACTIVE=NO
HTTP_LIVE_ROOT=200
HTTP_CANDIDATE=200
HTTP_CUSTOM_SIGNAL_FEED=200

FINAL_STATUS=PASS_MACRO_M9C_DARK_CONTROLLED_DEPLOY
~~~

The deployed bridge was exercised only against isolated deployment-temporary
state. No real production reasoning request/result/candidate was created and no
M1 active pointer exists. API-native execution remains outside M9C.

Runtime receipt:

/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_WEEKLY_MACRO_M9C-3de712f6-20261004T031340Z/deploy.receipt.txt

M9C=COMPLETE
NEXT=M9D_WEEKLY_AUTO_PUBLISH_ACTIVATION_VERIFIER
