# Git error patterns

Explanations only. Many recoveries rewrite or discard work (force push, hard reset, checkout over local changes): name the risk and let the user decide; never run them as part of an explanation.

| Signature | Means | Typical causes | Safe next step to suggest |
|---|---|---|---|
| `! [rejected] {branch} -> {branch} (non-fast-forward)` / `Updates were rejected because the remote contains work that you do not have locally` | remote has commits you do not | someone pushed, or history was rewritten locally | fetch and integrate (merge or rebase); a force push overwrites others' work and needs explicit agreement (`--force-with-lease` at most) |
| `Permission denied (publickey)` | SSH authentication failed | key not loaded in the agent, key not registered with the host, wrong key for this host | `ssh -T git@{host}` (add `-v` for detail), `ssh-add -l`; never print private key material |
| `Authentication failed for 'https://...'` | HTTPS credentials rejected | password auth disabled on the host, expired or under-scoped token, stale stored credential | the credential helper in use; the token's expiry and scopes |
| `CONFLICT (content): Merge conflict in {file}` | both sides changed the same lines | parallel edits | `git status`, resolve markers, `git add`, then `git commit` or `git rebase --continue`; `--abort` returns to the previous state |
| `error: Your local changes to the following files would be overwritten by checkout/merge` | uncommitted work would be lost | switching or pulling with a dirty tree | commit or stash first; discarding changes is irreversible |
| `cannot pull with rebase: You have unstaged changes` | rebase needs a clean tree | uncommitted work | stash or commit, then pull |
| `error: pathspec '{name}' did not match any file(s) known to git` | no branch or file by that name | typo, remote branch not fetched | `git fetch`, `git branch -a` |
| `You are in 'detached HEAD' state` | HEAD points at a commit, not a branch | checking out a tag or SHA | new commits here need a branch (`git switch -c {name}`) or they become hard to find |
| `could not apply {sha}... {message}` during rebase | a replayed commit conflicts | upstream changed the same lines | resolve, `git rebase --continue`; `--skip` drops that commit's changes |
| `fatal: no submodule mapping found in .gitmodules for path` / empty submodule directories | submodules not initialised or out of sync | clone without submodules | `git submodule update --init --recursive` |
| `File {f} is {n} MB; this exceeds ... file size limit` | host rejects large blobs | binary committed without large-file storage | the file is in history: removing it needs a history rewrite, which is a user decision |
| `Encountered {n} file(s) that should have been pointers, but weren't` | large-file storage tracking mismatch | file added before the tracking rule | large-file storage migration for those paths |
| `Author identity unknown` | no user name or email configured | fresh environment | set `user.name` and `user.email` for the repository |
| `fatal: detected dubious ownership in repository` | repository owned by another OS user | containers, shared volumes, another user's checkout | add that **single** path to `safe.directory` after confirming it is trusted; never a wildcard |
| `fatal: refusing to merge unrelated histories` | branches share no common commit | two independent repositories, or a re-initialised repository | confirm the two histories really belong together before allowing it |
