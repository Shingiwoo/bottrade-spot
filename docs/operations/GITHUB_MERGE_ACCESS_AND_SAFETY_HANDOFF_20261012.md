# GitHub Merge Access & Safe Handoff — BOTTRADE-SPOT

Date: 2026-10-12  
Change ID: `BOTTRADE_SPOT_GITHUB_MERGE_ACCESS_SAFE_HANDOFF_V1`  
Status: **Repository-wide operational guidance; documentation only; no automatic merge authorization.**

## 1. Access is available, but permission and authorization are separate

- The linked ChatGPT GitHub connector is an available GitHub read/write workflow for this repository. On 2026-10-12, the linked account was `Shingiwoo`, and the repository permission response included `admin=true` and `push=true`.
- The VPS already has Git and GitHub CLI installed. On 2026-10-12, `gh auth status` returned success under the SentinelX session user. The owner also reports an authenticated Git SSH workflow on the VPS. Recheck the **actual operator identity** and repository/remote before each change; authentication in one Unix account does not imply access in every account.
- **Do not mark a PR `MERGE_BLOCKED_NO_GITHUB_ACCESS` by assumption** while either approved channel can demonstrably read GitHub. Check which exact action failed and why.
- These connections do **not** waive a platform safety refusal, branch protection, required reviews, policy checks, repository permissions for a specific action, or owner release approval. A documentation policy cannot override any of those constraints.

## 2. Distinguish five failure classes

| Status | Meaning | Required next action |
| --- | --- | --- |
| `GITHUB_CONNECTOR_TRANSIENT_ERROR` | Transport timeout, 5xx, rate limit or provider outage; **no explicit security denial** | Confirm exact PR/head and authorized local GitHub CLI session; use an otherwise-permitted standard PR operation if the tool failure is purely technical. |
| `TOOL_SECURITY_DENIED` | ChatGPT connector or platform explicitly refuses a write/merge for safety | **Do not retry the same prohibited action using VPS Git CLI, SSH, another token, raw API, direct `main` push or a different agent.** Stop that agent action; hand off to independent authorized human review in the normal GitHub PR interface. |
| `GITHUB_REPO_RULE_BLOCKED` | GitHub requires review/checks, has merge conflicts, denies permission or applies rulesets | Honor the concrete GitHub requirement; request the needed review, correct the branch/conflict or report the actual rule. Do not override it with `--admin`, `--force` or fabricated checks. |
| `SOURCE_QA_FAILED` | Relevant real tests, source/hash provenance, governance or documentation sync fail | Fix the affected source or report one factual defect. Do not merge a failing executable release just because `mergeable=clean`. |
| `REVIEWED_MERGE_ELIGIBLE` | GitHub accepts merge, required checks/reviews (if any) are satisfied, exact head/source tests and scope are recorded, and the action is authorized | Use the normal reviewed PR merge flow. Independently confirm GitHub's resulting merged SHA. This is **Git source only**, never an S8/PAPER/LIVE deployment. |

A PR with `mergeable=CLEAN` and zero GitHub Actions results is **not** automatically blocked or automatically approved. Confirm whether any checks are actually **required** by effective branch rules. The repository's no-paid-GitHub-Actions policy still requires local exact-SHA pytest, governance and documentation-sync receipts, not paid hosted runners.

## 3. Standard read-only preflight

Choose the already authorized channel; do not expose credentials, tokens, SSH keys, environment secrets or full `gh auth status` output in a report.

```bash
REPO=Shingiwoo/bottrade-spot
PR=1160   # Example only: always substitute the current PR number
gh auth status >/dev/null 2>&1 && echo GH_AUTH_OK
gh repo view "$REPO" --json nameWithOwner,defaultBranchRef
gh pr view "$PR" -R "$REPO" \
  --json number,state,isDraft,mergeable,headRefOid,baseRefOid,reviewDecision,statusCheckRollup,url
```

Then cross-check exact `main`, PR head SHA, PR changed-file scope, source-only versus production impact, applicable GitHub review/rulesets, local exact-SHA QA receipt and required trading/OS safety gates. Avoid re-running unchanged regression suites or restarting active Spot/Futures services merely to classify a Git merge.

## 4. Approved execution paths

1. **Default:** use the connected GitHub workflow to fetch, branch, commit, open/review and merge a PR, if that specific action succeeds and is authorized.
2. **Purely technical connector outage only:** the already-authenticated VPS `gh`/SSH account may be used for an otherwise authorized normal PR action **only if there was no explicit platform safety denial and GitHub rules are satisfied**. Verify the account/remote and exact PR head. No direct `main` mutation, force push, rule bypass, new credentials, or privileged runtime command.
3. **Explicit platform safety denial:** provide the PR URL, exact head SHA, verified local QA and denial class to the human repository owner. The owner can independently review and act through GitHub's normal PR UI, subject to actual GitHub rules. The agent **must not instruct use of CLI/API as a way around its own denied action**.
4. **Actual GitHub rule:** resolve/review/approve through supported GitHub mechanisms. If a required action remains unavailable, report that concrete rule; do not mislabel it as missing GitHub connectivity.

For all routes, confirm `merged=true` and the actual merge SHA from GitHub afterward. A successful PR merge **does not** start or authorize a BS, PAPER, Telegram, BE or LIVE deployment.

## 5. Minimal handoff receipt (one real blocker only)

```text
REPO=Shingiwoo/bottrade-spot
PR_NUMBER=; PR_URL=
BASE_MAIN_SHA=; PR_HEAD_SHA=
GITHUB_AUTH=CONNECTED|UNAVAILABLE|NOT_VERIFIED
VPS_GH_AUTH=CONNECTED|UNAVAILABLE|NOT_VERIFIED
MERGEABILITY=CLEAN|CONFLICTING|UNKNOWN
REQUIRED_REVIEWS_CHECKS=SATISFIED|MISSING|NONE_REQUIRED|UNKNOWN
EXACT_SHA_LOCAL_QA=PASS|FAIL|NOT_RUN
MERGE_ACTION_STATUS=MERGED|NOT_ATTEMPTED|FAILED
FAILURE_CLASS=NONE|GITHUB_CONNECTOR_TRANSIENT_ERROR|TOOL_SECURITY_DENIED|GITHUB_REPO_RULE_BLOCKED|SOURCE_QA_FAILED
ONE_NEXT_ACTION=
MERGED_SHA=NONE|<actual GitHub returned SHA>
RUNTIME_DEPLOYMENT=NO unless separately approved and actually performed
```

If an agent's tool denied the merge, report `TOOL_SECURITY_DENIED` with an owner handoff; do not say that GitHub/Git CLI is disconnected or that the PR cannot be merged by its owner. Do not promise that future safety denials are impossible.

## 6. Existing policies remain binding

- [README Goal Lock and 20-minute sessions](../../README.md)
- [Canonical Change Control and zero-paid-GitHub-CI](../canonical/CHANGE_CONTROL.md)
- [Fast deployment R0/R1/R2](SPOT_V4_FAST_DEPLOYMENT_PATH_RUNBOOK_20261012.md)
- [PAPER epoch versus real-money LIVE](../canonical/DEPLOYMENT_POLICY_PAPER_EPOCH_AND_LIVE_V1_20261012.md)

This document updates **Git merge failure classification only**. It grants no new principal, release authority, direct `main` write, S8 security exception, trading strategy promotion or production cutover. Git documentation is updated as required for this operational clarification.