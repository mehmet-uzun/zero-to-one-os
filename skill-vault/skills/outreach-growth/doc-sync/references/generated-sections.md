# Generated sections

Some doc content has a single source of truth in the repository. Generate it from that source, mark it as generated, and never edit it by hand. Hand-written prose around it stays untouched.

## Sources of truth

| Source | Generates |
|---|---|
| `package.json` scripts, `Makefile` targets, `pyproject.toml` or `Cargo.toml` commands | commands reference |
| env example file (`.env.example`, `.env.template`, `.env.sample`) | environment variable table |
| OpenAPI spec, route files | API endpoint reference |
| exported symbols, docstrings | public API reference |
| `Dockerfile`, compose files | infrastructure setup notes |

## Rules

- Single source of truth: generate from the source; never edit generated sections by hand.
- Preserve manual sections: regenerate only what sits between markers; hand-written prose stays as is.
- Mark generated content so readers and tools can tell it apart.
- Do not create new doc files to hold generated content unless asked.
- Generated reference pages built by a doc tool (API pages from docstrings or a spec): fix the source and rerun the project's generator.

## Markers

```markdown
<!-- AUTO-GENERATED:scripts source=package.json START -->
| Command | Runs |
|---|---|
| `npm run dev` | `vite` |
<!-- AUTO-GENERATED:scripts END -->

<!-- AUTO-GENERATED:env source=.env.example START -->
| Variable | Required | Description | Example |
|---|---|---|---|
| `DATABASE_URL` | yes | Postgres connection string (required) | - |
| `LOG_LEVEL` | no | Log verbosity | `info` |
<!-- AUTO-GENERATED:env END -->
```

- `source=` is relative to the Markdown file's directory, or to `--root DIR` when given.
- Generator `scripts`: `package.json` scripts (command and what it runs) or `Makefile` targets that carry a `## description` comment (`build: ## Compile the app`).
- Generator `env`: `KEY=value` lines; the `#` comment lines directly above a key become its description. A key is required when its value is empty or its comment says "required". Values of keys that look secret (pass, secret, token, key, auth, credential, private) are shown as `<set me>`, never copied.

## Behavior

```bash
python3 "$SKILL_DIR/scripts/docsync.py" autogen check README.md docs/configuration.md   # exit 1 and a diff when stale
python3 "$SKILL_DIR/scripts/docsync.py" autogen write README.md docs/configuration.md   # rewrite the regions only
```

- **Idempotent**: output depends only on the source; running `write` twice produces byte-identical files.
- **Fail-closed**: an unknown generator, a missing `source=`, a source file that does not exist or has nothing to generate, a START without END, a nested or mismatched marker all exit 2 and write nothing, for any of the files given.
- A generator the project needs but the script lacks (for example a CLI options table): write a small project script that prints the table deterministically, keep the same markers, and call it from CI the same way.

## CI example

Run on changes to the sources so generated sections cannot fall behind:

```yaml
name: docs-generated
on:
  pull_request:
    paths: ["package.json", "Makefile", ".env.example", "README.md", "docs/**", "src/**"]
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: python3 tools/docsync.py autogen check README.md docs/configuration.md
      - run: python3 tools/docsync.py docstrings src --min 80
```

Copy `docsync.py` into the project (for example `tools/`) to use it in CI; pin the threshold to the current coverage and raise it over time.

## Docstring coverage (Python)

```bash
python3 "$SKILL_DIR/scripts/docsync.py" docstrings src             # list public items without docstrings and the percentage
python3 "$SKILL_DIR/scripts/docsync.py" docstrings src --min 80    # exit 1 below 80%
python3 "$SKILL_DIR/scripts/docsync.py" docstrings src --json
```

Counts public modules, classes, functions and methods (names without a leading underscore; methods of private classes are skipped). Test files and `tests/` directories are ignored. Missing docstrings on public API are inputs for `docs-from-code` (code comments reference), not something to fill in during a drift pass unless the reference page is generated from them.
