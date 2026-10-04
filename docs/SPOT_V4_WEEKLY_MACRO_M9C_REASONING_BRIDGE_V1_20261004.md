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
