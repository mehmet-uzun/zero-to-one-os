---
name: secrets-management
description: "Leaked or exposed secret, API key in git history, credential rotation, .env handling, secrets manager, pre-commit secret scanning, short-lived CI identity. Türkçe: sır sızdı, anahtar sızıntısı, anahtar rotasyonu, .env yönetimi, gizli bilgi saklama."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Secrets management

Handle the whole secret lifecycle: find exposed secrets in the working tree and in git history without printing them, contain a leak in the right order, rotate without downtime, keep `.env` files and CI credentials out of the repository, and add scanning that blocks the next leak.

## When to use

- A key, token, password or private key was committed, pushed, printed in a CI log, baked into an image, or pasted into an issue, chat or ticket.
- "Is there an API key in our git history?", "scan the repo for secrets", "rotate this credential".
- Setting up `.env` and `.env.example` conventions, or moving production secrets into a secret store.
- Adding pre-commit or CI secret scanning, including on an old repository that already has findings (baseline).
- Replacing long-lived cloud keys in CI with short-lived OIDC identity; planning a rotation schedule.

## When not to use

- A security review of the project's own code: security-scan. Dependencies, lockfiles and registry tokens as supply chain risk: supply-chain-audit (it hands literal tokens back here).
- Deciding whether a private repository is ready to be made public: the pre-open-source-audit recipe (it applies the masking rules below).
- A live production outage: the `/incident-response` command. Whether a leak must be reported to authorities or customers: the incident reporting obligations method.
- Writing the CI workflow itself: ci-pipelines (this skill supplies the secret and OIDC parts).
- Third-party skills, plugins or MCP servers that might exfiltrate secrets: agent-extension-security-audit.

## Requirements

- `python3` (standard library) and `git` for `scripts/secret_scan.py` and `scripts/rotation_planner.py`; no network access.
- Optional, open source: `gitleaks`, the `pre-commit` framework, `git-filter-repo` (history rewrite).
- Optional: a cloud secret manager or a self-hosted secret server. Not needed to handle a leak; free tiers and open-source editions exist.

## Masking rules

These rules apply to every step here and to any scan or audit that reports secrets.

1. Never print, paste, log, echo or commit a full secret value: not in chat, reports, commit messages, issues, tickets or test output. Show the first 4 characters, the length and a fingerprint (`scripts/secret_scan.py` does this).
2. Never paste a leaked value into a search engine, code search, paste site or AI service to "check whether it is public". That publishes it again.
3. Do not read `.env` or key files into the conversation to inspect them; work with variable names, file paths and masked scanner output. If a guard hook blocks reading or writing a real `.env`, that is intended: give the user the variable names and let them fill in values.
4. Pass secrets to commands through environment variables or files, never as command-line arguments (visible in process lists and shell history).
5. Reports carry type, location, fingerprint and status, never the value.

## Steps

### Find exposed secrets

1. **Scan the working tree, then the history.** From this skill's folder:
   ```bash
   SKILL_DIR=<directory containing this SKILL.md>
   python3 "$SKILL_DIR/scripts/secret_scan.py" <repo>                    # tracked + untracked, not ignored
   python3 "$SKILL_DIR/scripts/secret_scan.py" <repo> --history          # every commit on every ref
   python3 "$SKILL_DIR/scripts/secret_scan.py" <repo> --staged           # before a commit
   ```
   It flags provider token shapes, private key blocks, connection strings with passwords, high-entropy assignments to secret-named keys, tracked secret-bearing files (`.env`, keys, keystores, credential JSON, terraform state), real-looking values in `.env.example`, and common secret files that `.gitignore` does not cover. A secret deleted in a later commit is still in history and in every clone; report tree and history findings separately. If `gitleaks` is installed, `gitleaks git . --redact` is a good second opinion.
2. **Triage each finding:** real credential, placeholder or test data (reported as low), or false positive. For real ones decide whether it is live by checking the provider's console or key list (key id, last used). Do not test a found key by calling the provider's API with it.

### Contain a leak (real credential)

3. **Revoke or rotate at the provider first.** Rewriting history, deleting the file or making the repository private do not end the exposure; clones, forks, caches and scanner bots already have it. Severity levels and timings: [references/leak-response.md](references/leak-response.md).
4. **Deploy the replacement to every consumer** from the secret store and verify each one authenticates; for planned (non-leak) rotation use an overlap window instead ([references/rotation.md](references/rotation.md)).
5. **Audit the exposure window** in the provider's access log ("last used", unknown addresses, actions taken) and rotate adjacent credentials the leaked one could reach.
6. **Find every copy:** other branches, tags and forks (`--history` covers all local refs), CI logs and artifacts, container image layers, issue and chat messages, backups.
7. **Remove it from the tree now** (replace with an environment variable or a store lookup). **History rewrite is the owner's decision:** it changes commit hashes, breaks clones and needs a force push. Present an approval packet (refs affected, exact `git filter-repo` commands, backup mirror as the undo path, who must re-clone) and run only after an explicit yes. Commands: [references/leak-response.md](references/leak-response.md#history-rewrite-commands-after-approval-only).
8. **Record the incident** with the template in the leak-response reference (fingerprint, never the value), including what could not be verified.

### Keep secrets out

9. **`.env` discipline.** `.env` and variants are git-ignored (check with `git check-ignore -v .env`); only placeholder templates are committed (`.env.example`, `.env.sample` or `.env.template`, values like `replace-me` or `${VAR}`). The application fails fast when a required variable is missing. Production reads from a secret store or platform identity, not from files in the image. Store options and access patterns: [references/secret-stores.md](references/secret-stores.md).
10. **CI credentials.** Replace stored cloud keys with OIDC short-lived identity (`id-token: write` plus a cloud trust policy bound to repository and branch or environment); scope remaining secrets to protected environments with reviewers; never echo secrets; never expose secrets to workflows that run fork pull request code.
11. **Rotation schedule.** Keep an inventory of names, types, owners and dates (never values) and run:
    ```bash
    python3 "$SKILL_DIR/scripts/rotation_planner.py" --inventory secrets.json --policy 90d --fail-on-overdue
    ```
    It lists overdue and upcoming rotations with the method for each type (overlap window, dual-account swap, dynamic issuance).
12. **Scanning gates.** With the user's approval add a pre-commit hook (`secret_scan.py --staged` or gitleaks) and a CI job that scans the pull request's commits (`secret_scan.py --history --range "$BASE..$HEAD"`). On an existing repository: scan history, triage, rotate every live finding, then write a baseline (`--write-baseline`) so only new findings fail, and shrink it over time. Configurations and fixture guidance: [references/scanning-setup.md](references/scanning-setup.md).

## Verification

- The provider shows the leaked credential as revoked (console or API status, quoted), and every consumer runs healthy on the replacement.
- `secret_scan.py <repo> --fail-on high` exits 0 on the working tree; the `--history` result contains only fingerprints that are revoked and recorded, or were rewritten away with the owner's approval.
- `git check-ignore -v .env` prints the ignore rule; example env files hold placeholders only.
- The pre-commit hook or CI job blocks a synthetic credential generated at test time (never a committed one) and passes on clean changes.
- `rotation_planner.py --fail-on-overdue` exits 0, or the overdue items have owners and dates.
- No full secret value appears in the conversation, reports, commits or tickets produced during the work.
- Script self-tests pass: `python3 -m unittest discover -s "$SKILL_DIR/tests" -v`.

## Pitfalls

- **History before revocation.** A force push does not un-fetch what was already cloned; revoke first, always.
- **"Deleted in the next commit."** The value stays in history, in forks and in every clone.
- **Revoking before consumers switch.** Planned rotation without an overlap window causes outages; a confirmed leak justifies a short outage.
- **Missed consumers.** Rotating the app but not the cron job, the other team's service or CI.
- **Real values in `.env.example`.** Templates get copied and committed everywhere.
- **Secrets in image layers.** A file removed in a later layer is still in the earlier one; use build secrets.
- **Debug logging.** Printing configuration or request headers during an incident creates a new leak.
- **Baselines without triage.** A baseline of unrotated live keys is risk nobody accepted.
- **Broad allowlists.** Ignoring a whole directory hides the next real leak; allow single fingerprints.
- **Fake keys in fixtures.** Push protection and partner scanning treat invented credential shapes as real; generate them at test time instead of committing them.
- **Checking a leak by searching for it.** Pasting the value anywhere online is a second leak.

## References

- [references/leak-response.md](references/leak-response.md): severity table, ordered response, history rewrite commands behind approval, verification, incident record template.
- [references/rotation.md](references/rotation.md): strategy by secret type, overlap window, dual-account swap, mass rotation order, post-rotation checks.
- [references/scanning-setup.md](references/scanning-setup.md): bundled scanner and gitleaks commands, pre-commit and CI configuration, baseline adoption, fixtures, allowlist discipline.
- [references/secret-stores.md](references/secret-stores.md): choosing a store, runtime access patterns, OIDC and workload identity, policy, audit signals, anti-patterns, migration.
- `scripts/secret_scan.py`: masked scanner for tree, staged diff, history and revision ranges, with baseline support.
- `scripts/rotation_planner.py`: rotation schedule from a metadata-only inventory.
- `tests/`: unit tests (`python3 -m unittest discover -s tests -v`).
