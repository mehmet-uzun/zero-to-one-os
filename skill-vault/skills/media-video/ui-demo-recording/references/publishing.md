# Publishing the GIF

Only when the task includes attaching the demo to a pull request. Never commit the GIF to the PR's own branch or any branch that merges into a long-lived branch: binary media bloats history for every clone.

## Attach with the hosting CLI

Requires the GitHub CLI `gh` v2.99.0 or later (`gh --version`), a repository on github.com (not Enterprise Server), write access, and a GIF of at most 10 MB. Shrink with `--max-width`, then `--colors` or `--fps` if needed.

Reference the GIF in the body file by its local path; `gh` rewrites it to the uploaded URL in place:

```markdown
![alt text](path/to/demo.gif)
```

Immediately before attaching, re-read the demonstrated PR's live head (for a new PR, the pushed branch tip) and compare with the SHA recorded beside the GIF; stop and re-record if it moved. Then:

```sh
gh pr create --body-file body.md --attach path/to/demo.gif
gh pr edit <pr> --body-file body.md --attach path/to/demo.gif
```

After attaching: re-read the live head (must still equal the recorded SHA), re-read the body and confirm the reference now points at the uploaded URL, render the body through the Markdown API and confirm the `<img>`, and fetch the URL once to confirm `200` and `image/gif`.

A tooling PR may embed a clearly labeled example recorded for another PR: name that source PR and compare its head instead.

## Fallback: assets branch

Use only when attach cannot apply (GIF above 10 MB, old `gh`, not github.com). Media lives on a dedicated orphan branch named `<series>-assets` with nothing but media; one branch serves a whole PR series (`git ls-remote --heads origin '*assets*'`).

```sh
git clone --branch <assets-branch> --single-branch --depth 1 <repo-url> "$TMPDIR/assets-checkout"
cp demo.gif "$TMPDIR/assets-checkout/<name>.gif"
cd "$TMPDIR/assets-checkout" && git add <name>.gif
git commit -m "assets: <what it shows> gif (#<pr>)" && git push origin <assets-branch>
```

For a new series: shallow clone, `git switch --orphan <assets-branch>`, add, commit, push. Before pushing verify the branch holds media only and the staged checksum matches the verified artifact. After pushing, confirm path, size, checksum, `200` and `image/gif` with authenticated requests (an anonymous 404 does not disprove a private asset).

Embed with the raw blob URL; `?raw=true` is required or the file page renders instead of the image:

```markdown
![alt text](https://github.com/<owner>/<repo>/blob/<assets-branch>/<name>.gif?raw=true)
```

Never delete, rewrite or force-push an assets branch: merged PR bodies reference its URLs forever. Append commits only.

Pushing and editing a PR body are outward actions: confirm with the user first.
