# Landing a stack of dependent PRs

Read when the user asks to land or merge a stack (A <- B <- C, each PR based on the branch below), a PR whose base is another open PR's branch, or several related PRs in sequence. Building and editing a stack belongs to the pr-open method's `references/stacked-prs.md`.

## Native stack support first

The official stacked-PR extension (`gh stack`) and the repository-side stack feature let the platform own ordering, retargeting, CI and merge state. Check before changing anything:

```bash
gh stack --version
```

- Every head branch must live in the same repository; a cross-fork chain cannot be a native stack.
- Work in a clean, dedicated worktree. Fetch live PR metadata and exact head SHAs instead of trusting branch names or an earlier report:

```bash
gh pr view <n> --json number,author,baseRefName,baseRefOid,headRefName,headRefOid,isCrossRepository,state,isDraft,reviewDecision,mergeStateStatus,statusCheckRollup
```

- Without native support (extension missing, feature disabled, or a cross-fork chain), stop and report. Do not reproduce stack semantics by merging PRs one by one and retargeting the rest by hand; that loses the platform's ordering and CI guarantees. The user can enable the feature or land the chain themselves.

## Verify membership from the stack object, not from bases

Query the stack object for at least one PR in each apparent chain; base-branch inference alone is not proof of membership. Paginate entries when `size` exceeds the page:

```bash
gh api graphql -F owner=OWNER -F name=REPO -F number=N -f query='
query($owner: String!, $name: String!, $number: Int!) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) {
      number author { login } baseRefName headRefName
      stackEntry { position }
      stack { number baseRefName size
        entries(first: 100) { nodes { position
          pullRequest { number author { login } baseRefName headRefName state isDraft } } } }
    }
  }
}'
```

Establish the expected bottom-to-top order from live bases: the bottom targets the trunk, each higher PR targets the head branch directly below it.

## Linking missing members

- One existing stack may contain an order-preserving subset of the chain. Several stack numbers, an unexpected entry or a conflicting order: stop and ask.
- If every `author.login` in the chain is identical, link the missing members bottom to top: `gh stack link --base <trunk> <bottom-pr> ... <top-pr>`.
- If authors differ or one is unknown, ask the user before linking.
- Re-query and require one stack number, the expected trunk, the complete PR set and the expected positions.
- Never dissolve, reorder or rebuild an existing stack automatically. Linking is additive; merged or queued entries cannot be unstacked.

## Refresh only when needed

Do not rewrite branches just because a refresh command exists. When the merge state or repository rules require an updated trunk, choose one:

- **Cascading rebase:** `gh stack checkout <pr-or-stack>` if not tracked locally, then `gh stack sync`. It may rebase and lease-protected force-push every layer. Immediately run the relevant checks for every rewritten layer; do not merge until they pass. On a conflict use `gh stack rebase`, resolve, validate, then `gh stack push`.
- **Merge-forward:** merge the trunk into the bottom affected branch, then each updated parent into its child, bottom to top, with normal pushes.

Any rewrite invalidates commit-SHA assumptions: re-fetch heads and re-audit unresolved threads, approvals, mergeability and checks. Never use raw `--force`; never overwrite a concurrently advanced remote head. Divergent local and remote stack compositions: stop and ask.

## Preflight and merge

Re-query the stack immediately before merging. Every selected PR must be open, non-draft, in order, and meet the review and check requirements on its own; a ready top layer does not prove the layers below are ready.

- "Land the stack" selects the whole stack: `gh stack merge <stack-number> --yes --<method>`.
- A partial landing needs an explicit boundary PR and includes every layer from the bottom through it: `gh stack merge <boundary-pr> --yes --<method>`.
- Use a merge method the repository allows. Do not pass a branch-deletion flag, do not retarget dependents by hand, do not fall back to per-PR `gh pr merge` for stack members, and never bypass merge requirements.
- The native merge is all-or-nothing. With a merge queue the range is queued together but may land in separate groups.

## Verify, then clean up

Wait until every selected PR reports `MERGED`; queued is not landed:

```bash
gh pr view <n> --json number,state,mergedAt,mergeCommit,baseRefName,headRefName
```

After a partial landing, re-query the stack: remaining PRs must still be linked in order and target the trunk or the layer below. Re-check their heads, reviews and CI, because the platform may have rebased them.

Delete branches only in a separate final pass, only after the PR reports `MERGED`, and only when no open PR still uses the branch as its base:

```bash
gh pr list --state open --base <branch> --json number --jq length   # must be 0
```

## Checklist

- [ ] Native stack support available and every branch in the same repository.
- [ ] Live bases and exact heads form one bottom-to-top chain; one stack object with the expected trunk, entries and order.
- [ ] Rewritten layers re-validated; reviews, approvals, mergeability and checks re-audited after any push.
- [ ] Whole stack or an explicit bounded prefix merged through the stack command.
- [ ] Every selected PR reports `MERGED`; remaining layers still form the expected stack.
- [ ] Branch deletion only after merged-state and zero-dependent checks.
