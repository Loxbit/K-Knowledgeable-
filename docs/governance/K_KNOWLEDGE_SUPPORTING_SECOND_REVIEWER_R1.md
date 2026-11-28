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

Only the repository owner can create the second identity and grant it access. This rule does not create it, does not grant it, and does not store its credentials.

### Step 1 — pick an allowed identity type

| Type | Allowed | Use when |
| --- | --- | --- |
| Machine account (a dedicated bot login) | Yes. GitHub Terms B.3 permits one machine account in addition to one free personal account, used exclusively for automated tasks. | Recommended: a reviewer login that approves on request and never pushes. |
| Second human collaborator | Yes. | A colleague who actually reads the diff. |
| A second personal account for the same person | No. Terms B.3 permits one free personal account per person; a second one for the same human breaches it. | Do not do this. |
| GitHub App installed on this repository | Yes, and its approval counts while it has write access to pull requests. | Prefer when you want no long-lived password or PAT. |
| `github-actions[bot]` using `GITHUB_TOKEN` | Its review appears, but it never satisfies a required approving review. | Do not rely on it. |
| Copilot code review approvals | Count only when an administrator explicitly enables that behaviour, and it is off by default. | Do not assume it is on. |

### Step 2 — grant the minimum

1. Grant the identity **write** access to this repository: Settings, Collaborators and teams, add with the `Write` role.
2. Do not grant `Admin`. Administrator access can bypass protection, which defeats the purpose of the second reviewer.
3. Do not add the identity to any bypass allowance in branch protection or in the `SUPER` or `SUPERBRANCH` rulesets.
4. Machine account: give it its own email address, enable two-factor authentication, and use its own credentials. Never reuse the owner's token or login.
5. GitHub App: install it on this repository only, with `Metadata: read`, `Contents: read` and `Pull requests: write`. Nothing else.
6. Never commit the token. Keep it in the platform secret store or in the identity's own session.

### Step 3 — verify it can actually approve, before depending on it

Do this once, on a throwaway pull request, and record the result with the template below.

1. Confirm the identity is visible with write access:

   ```text
   gh api repos/Loxbit/K-Knowledgeable-/collaborators --jq '.[] | "\(.login) \(.role_name)"'
   ```

   Expected: the new login with `write`. A login whose role is `read` can comment but cannot satisfy the review gate.

2. Open a throwaway pull request from a scratch branch, for example one that adds `docs/verification/second-reviewer-smoke-test.md`. Confirm it is blocked:

   ```text
   gh api repos/Loxbit/K-Knowledgeable-/pulls/<number> --jq '{mergeable, mergeable_state}'
   ```

   Expected: `mergeable: true`, `mergeable_state: blocked`.

3. Submit one approving review as the new identity. Using the machine account's own credential:

   ```text
   gh api -X POST repos/Loxbit/K-Knowledgeable-/pulls/<number>/reviews -f event=APPROVE -f body="Second-reviewer verification for KKS-SECOND-REVIEWER-R1"
   ```

4. Confirm the gate is now satisfied:

   ```text
   gh api graphql -f query='{repository(owner:"Loxbit",name:"K-Knowledgeable-"){pullRequest(number:<number>){reviewDecision mergeStateStatus reviews(last:5){nodes{state author{login}}}}}}'
   ```

   Expected: `reviewDecision: APPROVED` and `mergeStateStatus: CLEAN`, with the new login shown as the approving author. If the state is still `BLOCKED` or the decision still `REVIEW_REQUIRED`, the identity is not counting: check its role is `write`, that it is not the pull request author, and that the approval was not produced by `github-actions[bot]`.

5. Negative controls, once, so the verification is not self-congratulating:
   - An approving review from a login with `read` access must leave the pull request `BLOCKED`.
   - A `github-actions[bot]` approval from a workflow using `GITHUB_TOKEN` must leave it `BLOCKED`.
   - If either of those clears the gate, stop and fix the protection configuration before trusting the new identity.

6. Merge the throwaway pull request with no bypass. If that merge requires an administrator bypass, the second reviewer is not working.

7. Delete the scratch branch and the scratch file, and record the outcome with the "Record: approving review" template below.

### Step 4 — know how to revoke

Removing the identity from collaborators, or uninstalling the App, immediately returns the repository to the current unsatisfiable state. Record the removal with its timestamp so the gap is never silent.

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
