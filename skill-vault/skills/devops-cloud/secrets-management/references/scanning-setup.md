# Secret scanning setup

Catch secrets before they enter history (pre-commit), block them at review (CI), and adopt scanning on an old repository without blocking everyone on day one (baseline).

Installing a hook or a CI job changes the repository's configuration: show the files and get a yes first.

## Option A: bundled scanner, no extra tools

```bash
# one-off scans
python3 <skill-dir>/scripts/secret_scan.py .                 # working tree
python3 <skill-dir>/scripts/secret_scan.py . --history       # all commits on all refs
python3 <skill-dir>/scripts/secret_scan.py . --staged        # what is about to be committed
```

Local pre-commit hook (per clone; `.git/hooks` is not versioned):

```bash
cat > .git/hooks/pre-commit <<'HOOK'
#!/bin/sh
exec python3 "<absolute skill dir>/scripts/secret_scan.py" . --staged --fail-on high
HOOK
chmod +x .git/hooks/pre-commit
```

## Option B: gitleaks (open source, wide rule set)

Current CLI (v8.19+; older releases used `detect` and `protect`):

```bash
gitleaks git . --redact --report-format json --report-path gitleaks.json   # history
gitleaks dir . --redact                                                    # files only, no git
gitleaks git --pre-commit --staged --redact .                              # staged changes
```

`--redact` keeps values out of the output. Fingerprints of accepted findings go in `.gitleaksignore`, one per line.

Team-wide hook with the pre-commit framework (`pip install pre-commit`, then `pre-commit install`):

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/gitleaks/gitleaks
    rev: vX.Y.Z          # pin a release tag; update it deliberately
    hooks:
      - id: gitleaks
```

Custom rules for internal token formats:

```toml
# .gitleaks.toml
[extend]
useDefault = true

[[rules]]
id = "acme-internal-token"
description = "Acme service-to-service token"
regex = '''acme_tok_[A-Za-z0-9]{40}'''
keywords = ["acme_tok_"]

[allowlist]
description = "Narrow, reviewed exceptions only"
paths = ['''(^|/)testdata/fixtures/''']
regexes = ['''EXAMPLE''']
```

## CI gate

Scan the pull request's commits, not only the final tree, so a secret added and removed inside the same pull request is still caught. Check out with full history for the range.

```yaml
# .github/workflows/secret-scan.yml
name: secret-scan
on: [pull_request]
permissions:
  contents: read
jobs:
  scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@<full-commit-sha>   # pin by SHA
        with:
          fetch-depth: 0
          persist-credentials: false
      - name: Scan pull request commits
        env:
          BASE: ${{ github.event.pull_request.base.sha }}
          HEAD: ${{ github.event.pull_request.head.sha }}
        # tools/secret_scan.py is a reviewed copy of scripts/secret_scan.py committed to the repository
        run: python3 tools/secret_scan.py . --history --range "$BASE..$HEAD" --fail-on high
```

With gitleaks in CI, install a pinned release binary and verify its checksum before running it; scan the range with `gitleaks git --log-opts="$BASE..$HEAD" --redact .`.

Hosting platforms also offer push protection that rejects recognised token shapes at push time. Turn it on where available; it does not replace local and CI scanning, and it also blocks fake credential-shaped strings in test fixtures.

## Gradual adoption on an existing repository (baseline)

1. Scan the full history once: `secret_scan.py . --history --format json > history.json` (or `gitleaks git`).
2. Triage every finding: active (rotate now), already revoked (verify at the provider, do not assume), false positive (placeholder, test data).
3. Rotate every active credential before creating the baseline. A baseline of untriaged findings is accepted risk nobody accepted.
4. Write the baseline from the triaged state: `secret_scan.py . --write-baseline .secret-baseline.json` (gitleaks: `--baseline-path`). Commit it.
5. Gate new work against it: `secret_scan.py . --baseline .secret-baseline.json`. Only new findings fail.
6. Shrink the baseline as historical items are rotated or rewritten away. Review it quarterly.

## Fixtures that need credential shapes

Scanners, push protection and partner scanning cannot tell an invented key from a real one; a provider may even try to revoke it. Keep fixtures complete without committing the shapes: commit placeholders and generate the credential-shaped values at test time from a fixed seed (or assemble them by concatenation inside the test), so the published tree contains nothing a scanner recognises.

## Allowlist discipline

- Prefer a precise rule or a single fingerprint over ignoring a path or a whole directory.
- Every allowlist entry says why, and test-data paths stay narrow.
- Review allowlists and baselines during audits; patterns drift into hiding real leaks.
