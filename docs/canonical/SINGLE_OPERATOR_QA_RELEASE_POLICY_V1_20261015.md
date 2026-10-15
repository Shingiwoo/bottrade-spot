# BOTTRADE-SPOT — Single-Operator QA-to-Release Policy V1

Effective: 2026-10-15 (Asia/Jakarta). Change ID: `SPOT_SINGLE_OPERATOR_QA_TO_RELEASE_20261015`.
Owner directive: one repository owner/operator; delivery must not be indefinitely held for a second human reviewer, a named GitHub reviewer, a Chat B/C sign-off, or a repeated manual "approval" after the owner has already ordered the scoped work.

**Authority and precedence:** This policy is an explicit owner-approved replacement for *administrative* secondary review/approval clauses across `docs/canonical/CHANGE_CONTROL.md`, prior runbooks and PR boilerplate, for the release classes defined below. It changes no trading model, source-of-truth ownership, actual GitHub branch protection, user consent to LIVE trading, or safety invariants. Conflicts about requiring a *second reviewer* or a *separate exact-SHA human approval* are resolved in favor of this policy. Real failed local tests, service health, Git platform rules and runtime-safety checks are not overridden.

## Mandatory outcome: tests determine release, not additional reviewers

**R0 — isolated/offline:** When exact Git SHA, affected tests, governance and docs sync PASS, close as SOURCE/ISOLATED PASS; never call it production deployment.

**R1 — WEB_OBSERVATION_ONLY:** Standing owner release authorization is granted for the **existing Web service**, including PR #1202 and later narrow, genuine read-only fixes. **No independent reviewer, extra GitHub collaborator, manual second person, or repeat exact-SHA authorization required.** Release *automatically in the same active engineering session* when the release receipt shows:
1. Source and built Web package exactly match pinned Git SHA; changed files and **transitive imports** do not modify BS/Stage/READY/PAPER/Telegram/BE/LIVE writers, secret access, trading orders or authority.
2. Relevant local pytest, negative identity/no-fake-READY checks, `node --check`, governance and documentation sync PASS. A missing optional test dependency is addressed in an isolated environment where practical; no fabricated green status. For UI layout changes, browser checks at 390/768/1200/1440 when an actual browser is available, otherwise apply deterministic DOM/CSS contract + HTTP/API tests and explicitly record `BROWSER_VISUAL_UNVERIFIED` without treating that **alone** as a release blocker when layout assets are unchanged.
3. Root-trusted release files are not writable by the application user or other nonroot accounts. Confirm exact active source, baseline backup, a runnable rollback (restore previous symlink and service), and a health baseline.
4. Controlled atomic Web switch/restart only; smoke `/`, `/candidate`, `/api/v3/live-root`, at least one relevant history/API route, and verify unchanged trading authority; source hashes and service health after release. Automatic rollback on failed health/parity/safety checks.
5. Write actual deployment SHA, timestamp, HTTP checks, rollback target and PASS/FAIL to Git documentation. Close only as `DONE_DEPLOYED_AND_VERIFIED` when the serving process actually uses it. If the host/runtime blocks a required operation, report the specific tool/OS barrier and provide the minimum safe operator action; do not invent another QA stage.

**R2 — shared Unified BS/PAPER writer:** Still no second human/reviewer or re-approval just because of a release ceremony. However, keep mandatory tests for S7-sensitive changes, original ledger and exact identity/Generation causality, affected-writer quiescence, consistent mutable-state backup and independently exercised restore, root trust, idempotency, dedup, rollback and natural acceptance. Never silently expand R1 into R2. Existing authorization to improve Web presentation **does not** authorize enabling PAPER/BE, placing orders, manipulating funds, or enabling LIVE.

**BE/LIVE real-money actions:** Remain disabled unless explicitly separately requested by the user with exact scope; do not bypass exchange safeguards or open secrets. Passing pytest alone is never evidence that a live exchange action is safe. No API keys, tokens, private keys, `.env`, Telegram credentials or secret values may be opened or copied for QA or deploy.

## What is NOT a valid blocker

- GitHub collaborator count = 1; no reviewer handle; no independent human available.
- Chat B/C/special agent owner-signoff, meetings, a review calendar, an "approve yourself" ritual.
- Running extra G2.x/Txx research unrelated to the affected executable.
- A browser binary not installed when the static/layout package **is unchanged** and deterministic plus API checks have passed.
- An unrelated, already-known S7/PAPER failure for a **proven isolated** Web-only executable scope.
- Past source test warnings unrelated to affected code, if recorded honestly.
- No separate new written deploy consent once this standing owner-directed R1 scope and its automated PASS conditions are satisfied.

## What still blocks an actual release

One proven failure directly affecting source correctness, execution safety, runtime trust, affected dependency isolation, required Git branch protection/required status checks, irrecoverable rollback, service health, or available execution privileges. Do not fake statuses, self-approve as a second identity, force-push around branch protection, relabel WATCH as READY, or claim successful deployment based on staging.

GitHub CI remains zero-paid. Run tests on the connected VPS in isolated checkout; do not request paid plans or runners. A GitHub plugin permission restriction must not be treated as proof a rule doesn't exist. Follow exact verified normal merge rules, or apply an owner-authorized ordinary deployment path with a proper provenance receipt.

## Timeboxing and delivery

The user permits a focused work block **up to 60 minutes**, structured as three independently closed <=20-minute repair sub-sessions to preserve existing per-repair discipline. Within the active conversation, work toward one PASS target; stop upon a proven blocker, not administrative dissatisfaction. No async work implied.

## Closing template

```text
GOAL=3_FUNCTIONS_WEB_UI | scoped repair
RELEASE_CLASS=R0|R1|R2
SOURCE_SHA= ; TESTS= ; NEGATIVES= ; GOVERNANCE= ; DOC_SYNC=
AFFECTED_IMPORTS= ; BASELINE_SHA= ; ROLLBACK_SHA=
DEPLOY_SHA= ; WEB_HTTP= ; API= ; SERVICE_HEALTH= ; RUNTIME_PARITY=
PAPER=UNCHANGED ; BE=UNCHANGED ; LIVE=UNCHANGED ; SECRETS=UNTOUCHED
FINAL=DONE_DEPLOYED_AND_VERIFIED | DONE_SOURCE_ONLY | BLOCKED_ONE_PROVEN_TECHNICAL_CAUSE
```
