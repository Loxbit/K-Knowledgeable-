# K Knowledge Supporting Second Reviewer R1

Rule ID: `KKS-SECOND-REVIEWER-R1`
Effective: `2026-11-28`
Scope: every merge into `main` of this repository.
Authority: review-gate supplement. It does not replace source authority, the public repository boundary, branch protection, rulesets, required checks, or stricter action-specific approval.

## The gap this rule closes

Merging into `main` requires one approving review with stale-review dismissal, plus the `validate` check and an up-to-date branch. This repository has one collaborator, that collaborator is the administrator, and that same account authors every pull request. GitHub does not allow an author to approve their own pull request, and `.coderabbit.yaml` sets `reviews.auto_approvals.allow_author_approval: false`, so CodeRabbit will not approve an author's pull request either.

The result is a gate that no pull request can satisfy. On `2026-11-28` three pull requests reached `validate: success`, `mergeable: MERGEABLE` and `unresolvedThreads: 0`, and every merge was still refused by policy until a one-off administrator bypass was authorized. That bypass is the symptom; the missing second reviewer is the cause.

## Rule

| ID | Requirement |
| --- | --- |
| R1 | Every merge into `main` requires an approving review from an identity that is **not** the pull request author. |
| R2 | A green required check is necessary and never sufficient. Checks never substitute for review. |
| R3 | The author never approves their own change and never configures a bot or second credential to approve on their behalf. |
| R4 | An administrator bypass is an exception, never the workflow. It requires all of the conditions below. |
| R5 | When no eligible reviewer exists, the correct state is `BLOCKED` or `HOLD`. It is not a bypass. |

## R4 conditions for an administrator bypass

1. Fresh, explicit user authorization for that specific merge, recorded with its timestamp.
2. The required check is green on the current head, and the branch is up to date with `main` unless the reason it is not is recorded.
3. A merge commit is used. Auto-merge is never used as a substitute for review.
4. The pull request records why the bypass was needed and the authorization reference, in the pull request body or a comment.
5. A bypass never skips a failing check, never suppresses a reviewer's change request, and never edits protection, rulesets, or required checks.

## What the approving review must actually cover

- The diff matches the stated scope, and unrelated files are absent.
- `validate` is green on the current head and the branch is up to date with `main`.
- The three commands of the required job were seen green, in CI logs or locally: `python3 scripts/validate_kks_governance.py`, `python3 -m unittest scripts/test_validate_kks_governance.py`, `python3 scripts/validate_sourcebot_integration.py`.
- The public repository boundary holds: no credentials, private endpoints, cardholder data, customer data, or unredacted logs.
- Archival or byte-exactness claims hold: for archive content, `git diff --diff-filter=MD` against the source revision is empty.
- Dependency or lockfile changes are called out explicitly with their justification, and are never incidental.
- The reviewer approves or requests changes with a stated reason. Time pressure is not a reason to approve.

## One-time owner setup

Only the repository owner can create the missing second identity. This rule does not create it, and it does not grant access.

1. Choose a second identity with access to this repository: a machine account for automation, or a second human reviewer.
2. Grant it the least access that allows review. Write access is sufficient. Administrator access is not required and not recommended.
3. Require two-factor authentication on the identity when it is a human account.
4. Verify the identity can actually review: open a trivial pull request and confirm it can submit an approving review that satisfies the gate.
5. Never store that identity's credentials in this repository. Use the identity's own authentication or the platform secret store.

Adding that identity is a permission change and needs its own authorization. It is also the only change that makes the one-approval requirement satisfiable without a bypass.

## Record: approving review

```text
Pull request:
Reviewer identity:
Reviewer is not the author: [Yes]
Head SHA reviewed:
validate run reference:
Three commands observed green: [Yes]
Up-to-date with main: [Yes | No - reason]
Public boundary checked: [Yes]
Archive byte-exactness checked: [Yes | No | Not applicable]
Dependency or lockfile change: [None | Justified - reference]
Decision: [APPROVED | CHANGES REQUESTED]
Reason:
Timestamp: UTC ISO 8601
```

## Record: bypass exception

```text
Pull request:
Merge commit SHA:
Authorization reference and timestamp:
Reason no eligible reviewer existed:
Head SHA merged:
validate run reference:
Branch up to date with main: [Yes | No - reason]
Merge method: merge commit
Auto-merge used: [No]
Protection, ruleset or check edited for this merge: [No]
Timestamp: UTC ISO 8601
```

## What this rule does not do

- It does not change branch protection, rulesets, or required checks.
- It does not grant access to anyone, and it does not create the second identity.
- It does not permit approving without reading the diff.
- It does not permit auto-merge, and it does not make an administrator bypass routine.

## Related open follow-ups

Tracked here so the surrounding weaknesses are not lost. None of them is executed by this rule.

- Close the recurring Dependabot loop on `mcp-apps/kks-source-explorer`, whose update runs have failed repeatedly on `main`.
- Delete the already-merged branches `sunmi-official-developer-archive`, `recovery/kks-infrastructure-and-knowledge-sync-r1` and `automation/sunmi-weekly` after a containment check.
- Land or retire `vercel/install-vercel-web-analytics-rtkxgi`, whose dependency change still needs its own reviewed pull request.
- Turn the archival-filename false-positive fix into a policy for archival content, so each new vendor artefact does not need a validator patch.
- Repair the security scanning surfaces: secret scanning is disabled, and code scanning reports no analysis.
- Prove the newly landed scheduled automation executes, rather than only merging.

## Publication boundary

Sanitized governance only. No credentials, tokens, private endpoints, host configuration, cardholder data, customer data, or unredacted logs.
