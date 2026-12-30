# Remedies by finding

Every remedy that rewrites history or changes visibility is the owner's decision and runs only after an explicit yes. Present the choice with its cost; do not pick for them.

## Two ways to clean history

| Option | What it does | Cost | Fits when |
|---|---|---|---|
| Publish fresh | Create a new repository whose first commit is the cleaned current tree; keep the old one private | Loses public history, blame and contributor graph | Many history findings, internal project, history has no value to outsiders |
| Rewrite in place | `git filter-repo` removes paths, replaces values, rewrites identities on every commit | New hashes for every rewritten commit; existing clones, forks and open pull requests break; tags move | History matters and the findings are few and well located |

Either way: take a mirror backup first (`git clone --mirror <url> backup.git`), run the scan again on the result (`scripts/publication_scan.py`), and only then change visibility.

## Credentials

- Real credential anywhere (tree or history): revoke at the provider first, using the secrets-management method. Cleaning history after revocation reduces discovery; it never replaces revocation.
- Invented credential shapes in fixtures: scanners and push protection cannot tell them from real ones. Replace the committed values with placeholders and generate the shaped values at test time (fixed seed or string concatenation in the test), so the published tree contains nothing a scanner recognises.

## Secret-bearing and local-only files

- In the tree only: `git rm --cached <path>`, add a `.gitignore` pattern, commit.
- In history: remove with `git filter-repo --invert-paths --path <path>` (rewrite) or publish fresh.
- Tracked although ignored: `git rm --cached <path>`; the history copy needs the same decision as above.

## Author identities

- Future commits: `git config user.email <id>+<user>@users.noreply.<host>` (the hosting platform's private noreply address) and the platform's "block pushes that expose my email" setting.
- Past commits (rewrite): a mailmap file with lines like `Jane Doe <12345+jane@users.noreply.example> <jane@acme-corp.example>`, then `git filter-repo --mailmap mailmap.txt`. Co-author trailers are part of commit messages: `--message-callback` or `--replace-message` handles them.
- Count matters: report "N of M commits" so the owner sees the size of the decision.

## Machine-specific and internal details

- Home paths: replace with relative paths, `~`, or environment variables; for documentation use `/home/user/` or `$HOME`.
- Internal hostnames, private IP ranges, ticket and wiki URLs: replace with `example.internal`-style placeholders or configuration; check that the replacement does not break tests.
- Email addresses in files: keep only addresses meant to be public (a project contact, a security contact).

## Configuration

- Every environment variable the code reads appears in the committed example env file with a placeholder value and a one-line comment; names in the example that the code no longer reads are removed.
- Compose files reference `${VAR}` instead of literal values.

## License and metadata

- No license file means nobody may legally reuse the code. Choosing one is the owner's decision; afterwards the license file, the manifest `license` fields and the README must name the same license.
- Third-party code copied into the repository keeps its own license notice.

## Large files

Blobs over a few megabytes stay in history forever and every clone downloads them. Remove with `git filter-repo --strip-blobs-bigger-than 5M` (rewrite) or move them to release assets or a large-file store, then publish fresh.

## README claims

- Re-run the README's install, test and benchmark commands in a clean clone in a temporary directory, never in the author's working copy; tools that walk up to find a project root can measure the outer repository instead.
- A "local-only" or "no telemetry" claim must survive a search for network calls; otherwise fix the code or the sentence.
- Versions, links and badges named in the README must exist.

## Repository settings that change with visibility

- Workflows triggered by `pull_request_target`, `workflow_run` or issue comments become reachable by anyone once the repository is public: review them with the supply-chain-audit CI checks before the switch.
- Secrets and environments: confirm which secrets fork pull requests can reach (normally none) and that deploy environments require reviewers.
- Default branch, branch protection and the security policy file (`SECURITY.md` with a private reporting channel) are set before the switch.
