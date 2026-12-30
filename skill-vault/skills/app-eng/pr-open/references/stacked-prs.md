# Stacked PRs: building and editing a stack

Read when work is large enough to split into dependent, separately reviewable layers (a PR over about 20 files or 1000 changed lines with logically separable parts), or when the user mentions a stack, dependent PRs or branch layers. Landing a stack belongs to the pr-shepherd method (`references/stack-landing.md`).

A stack is an ordered chain of branches rooted on the trunk. Each branch has one PR whose base is the branch below it, so a reviewer sees only that layer's diff:

```text
(main) <- billing/schema <- billing/api <- billing/ui
```

Left is the bottom (merges first); right is the top.

## Design the layers before writing code

- One dependent concern per layer, bottom to top: shared types and schema, then code that uses them, then UI, then integration tests. Code may depend only on its own layer or lower ones.
- Create the stack at the start. Writing everything on one branch and splitting later is the failure mode.
- Name branches `<topic>/<concern>` unless the repository or user has a convention; names are used verbatim.
- Add a layer when you start a different concern that depends on what exists, when the reviewer audience changes, or when the current diff is already large enough to review alone. A layer you cannot describe in one sentence is usually two.
- One stack, one story. Unrelated work (another feature, an independent fix) gets its own stack or PR.
- Stage deliberately: `git add <paths of this layer>` and commit; never stage everything and sort it out later.

## Editing an existing stack

Commit a change in the layer that owns it, then rebase everything above it. Never commit a lower layer's concern on the top branch. If ownership is unclear: `git log --all -- <path>`.

## Option A: the official stacked-PR extension (optional)

Requires the extension (`gh extension install github/gh-stack`; installing it is the user's decision, ask first) and the stacked-PRs feature on the repository. If either is missing, use option B. Set `git config rerere.enabled true` (remember conflict resolutions); with several remotes set `git config remote.pushDefault origin` or pass `--remote <name>`.

The extension opens prompts or a full-screen TUI when stdout is a terminal and an agent harness can hang on them. Always use the non-interactive form:

| Always run | Never run bare | Why |
|---|---|---|
| `gh stack view --json` | `gh stack view` | TUI under a terminal |
| `gh stack submit --auto` | `gh stack submit` | prompts for each title |
| `gh stack init <branch>...` | `gh stack init` | prompts for names |
| `gh stack add <branch>` | `gh stack add` | prompts, fails when piped |
| `gh stack checkout <target>` | `gh stack checkout` | selection menu |
| `gh stack up` / `down` / `top` / `bottom` | `gh stack switch` | menu only |
| tear down and rebuild | `gh stack modify` | TUI only |

Core loop:

```bash
gh stack init billing/schema            # create the stack, check out the first layer
git add <schema files> && git commit -m "Add billing schema"
gh stack add billing/api                # next layer from the current one
git add <api files> && git commit -m "Add billing API"
gh stack submit --auto                  # push all layers, open draft PRs (--open for ready)
gh stack view --json                    # confirm
```

Edit a lower layer:

```bash
gh stack checkout billing/schema        # or: gh stack down
git add <files> && git commit -m "Add invoice status column"
gh stack rebase --upstack               # replay every layer above
gh stack top && gh stack push
```

`gh stack sync` fetches, rebases, pushes and refreshes PR state; if local and remote stacks diverged it prints both chains, changes nothing and still exits 0 with "Sync aborted", so check the output. PR titles and bodies are generated: fix them afterwards with `gh pr edit <n> --body-file <file>` using the pr-open body rules.

Reading state: `gh stack view --json` writes JSON to stdout (`trunk`, `currentBranch`, `branches[]` with `name`, `head`, `base`, `isMerged`, `needsRebase`, `pr.number`, `pr.state`); status text goes to stderr. Branch on exit codes:

| Exit | Meaning | Recovery |
|---|---|---|
| 2 | not in a stack | `gh stack init` or `gh stack checkout <target>` |
| 3 | rebase conflict | resolve, `git add`, `gh stack rebase --continue` (or `--abort`); after a failed `sync` run `gh stack rebase` to recreate the conflict |
| 4 | API failure | `gh auth status`, retry |
| 5 | invalid arguments | `add` must run from the top branch: `gh stack top` |
| 6 | branch in several stacks | check out a branch unique to the intended stack |
| 7 | rebase already in progress | `--continue` or `--abort` |
| 8 | stack file locked | another process is writing; retry after a few seconds |
| 9 | stacked PRs not enabled on the repository | tell the user; use option B |
| 10 | interrupted modify session | `gh stack modify --abort` |

## Option B: plain git (no extension)

`--update-refs` needs git 2.38 or newer (`git --version`).

```bash
git switch -c billing/schema main            # layer 1
# ...commit...
git switch -c billing/api                    # layer 2 from layer 1
# ...commit...
git switch -c billing/ui                     # layer 3
# ...commit...

# after editing a lower layer, from the top branch:
git switch billing/ui
git rebase --update-refs main                # moves billing/schema and billing/api refs too

# push each rewritten layer with a lease, never plain --force
for b in billing/schema billing/api billing/ui; do git push --force-with-lease origin "$b"; done

# one PR per layer, each based on the branch below
gh pr create --base main           --head billing/schema --title "..." --body-file "$SCRATCH/pr-schema.md"
gh pr create --base billing/schema --head billing/api    --title "..." --body-file "$SCRATCH/pr-api.md"
gh pr create --base billing/api    --head billing/ui     --title "..." --body-file "$SCRATCH/pr-ui.md"
```

State the stack order at the top of each PR body ("Part 2 of 3, based on #<n>"). Force-with-lease pushes rewrite published branches: do it only on branches you own, and tell reviewers. After a squash merge of a lower layer, rebase the next layer with `git rebase --onto main <old-lower-tip> <branch>` so the merged commits are not replayed.
