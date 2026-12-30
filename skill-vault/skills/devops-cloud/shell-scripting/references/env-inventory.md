# Environment variable inventory and validation

Goal: one documented template (`.env.example`) that lists every variable the code needs, env files that match it, environments that differ only where they should, and an application that refuses to start with a broken configuration.

## 1. Inventory what the code reads

If a template exists (`.env.example`, `.env.sample`, `.env.template`), start from it, then confirm it against the code. If none exists, derive it from code:

```bash
python3 scripts/env_check.py scan --root .            # name, where, kind (code, compose, ci-secrets, ci-vars)
python3 scripts/env_check.py scan --root . --json
```

Access patterns the scanner recognizes:

| Language | Patterns |
|---|---|
| JavaScript, TypeScript | `process.env.NAME`, `process.env["NAME"]`, `import.meta.env.NAME`, `Deno.env.get("NAME")`, `Bun.env.NAME` |
| Python | `os.environ["NAME"]`, `os.environ.get("NAME")`, `os.getenv("NAME")` |
| Go | `os.Getenv("NAME")`, `os.LookupEnv("NAME")` |
| Rust | `env::var("NAME")`, `env!("NAME")`, `option_env!("NAME")` |
| Ruby | `ENV["NAME"]`, `ENV.fetch("NAME")` |
| PHP | `getenv('NAME')`, `$_ENV['NAME']`, `env('NAME')` |
| Java, Kotlin, C#, Elixir | `System.getenv("NAME")`, `Environment.GetEnvironmentVariable("NAME")`, `System.get_env("NAME")` |
| Shell | `${NAME:?...}`, `${NAME:-...}` |
| Compose files | `${NAME}`, `${NAME:-default}` |
| CI workflow files | `${{ secrets.NAME }}`, `${{ vars.NAME }}` |

Dynamic access (`process.env[name]`, config libraries that map prefixes) is invisible to static scanning; read the config loader and add those names by hand.

## 2. Write the template

```bash
python3 scripts/env_check.py example --root . > .env.example.draft
```

Review the draft, then write `.env.example`:

```
# --- Database ---
# @required @type=url
DATABASE_URL=postgres://user:password@localhost:5432/acme
# @optional @type=int  Pool size per process (default 10)
DATABASE_POOL_SIZE=10

# --- API keys ---
# @required @secret  Dashboard, Developers, API keys
ACME_API_KEY=

# --- Feature flags ---
# @optional @type=bool
ENABLE_SIGNUP=false
# @optional @type=enum:debug|info|warn|error
LOG_LEVEL=info
```

Rules:

- Group by purpose with a header comment; UPPER_SNAKE_CASE names with a consistent prefix per subsystem.
- Comments go on their own line above the variable. Inline `# comment` after a value is parsed differently by different loaders.
- Annotation tokens on the comment line drive validation: `@required` or `@optional`, `@secret`, `@type=url|port|bool|email|int|enum:a|b`. Without annotations, an empty value means required and a non-empty value is an optional default.
- Secrets get an empty value or an obvious placeholder; never a real credential. Sensible defaults only for non-sensitive values.
- Quote values containing spaces, `#`, `$` or quotes.
- `.env` and every real env file are git-ignored (`git check-ignore -q .env` succeeds); only templates are committed.
- If the user needs `.env` created, copy the template and let the human fill secrets (the wizard mode does this); the agent does not type real secret values into files.

## 3. Validate env files

```bash
python3 scripts/env_check.py validate --example .env.example .env
python3 scripts/env_check.py validate --example .env.example .env.production --env production --strict
```

| Check | Level |
|---|---|
| Required variable missing or empty | error |
| Optional variable missing | info (default applies) |
| Variable not in the template | warn (leftover, or the template is out of date) |
| Duplicate definition | error |
| Line without `=`, invalid name, unterminated quote | error |
| Format: URL with `scheme://host`, port 1-65535, integer, email, enum | error |
| Loose boolean (`yes`, `1`, `on`) | warn: use `true`/`false` |
| Trailing whitespace, inline comment, unquoted special characters | warn |
| Placeholder value (`changeme`, `<...>`, `your-...`, `xxx`) in a real env file | warn |
| Secret-looking variable with a value in the template | error |

Values are never printed. `--show-values` adds non-secret values to findings; names matching key, secret, password, token, credential patterns and URLs with embedded credentials stay masked. Exit code 1 on errors (or warnings with `--strict`), so the same command works as a CI gate.

### Per-environment rule matrix

`--env production` (also `prod`, `live`) applies built-in rules; a JSON file can override or add environments:

```json
{
  "production": {"forbid_true": ["DEBUG", "*_DEBUG"], "require_https": true, "forbid_localhost": true},
  "staging": {"forbid_true": ["DEBUG"], "require_https": true, "forbid_localhost": false}
}
```

| Rule | Meaning |
|---|---|
| `forbid_true` | listed flags (wildcards `*_X`, `X_*`) must not be true |
| `require_https` | URLs must not use plain `http://` except localhost |
| `forbid_localhost` | URLs must not point at localhost or 127.0.0.1 |

Extend the idea for project specifics (minimum secret length in production, required TLS mode in database URLs) as checks in the application's startup validation.

## 4. Compare environments

```bash
python3 scripts/env_check.py diff .env.staging .env.production
```

Reports variables present in only one file, empty or placeholder values, and values that differ (as short hashes, never plain). It flags environment-specific variables (URLs, hosts, databases, buckets, keys, tokens) that are identical in both files, a common sign of a copied production credential or a staging service wired into production. Values that should match across environments (API versions, feature defaults) appear as "same".

Never copy secret values between environments; add the missing variable with a placeholder and let the owner set it.

## 5. Dead and undefined variables

```bash
python3 scripts/env_check.py unused --root . --example .env.example .env .env.production
```

- Defined but never referenced in code, compose or CI: candidates for removal (check dynamic access first).
- Referenced in code but defined nowhere: will crash or silently default at runtime; add to the template.

## 6. Fail fast at startup

Add a config module that reads every variable once, validates type and presence, and exits with a clear list of problems before the app serves traffic:

```python
# config.py
import os, sys
from urllib.parse import urlparse

def _require(name, errors):
    v = os.environ.get(name, "")
    if not v:
        errors.append(f"{name} is required")
    return v

def load():
    errors = []
    db = _require("DATABASE_URL", errors)
    if db and not urlparse(db).scheme:
        errors.append("DATABASE_URL must be a URL")
    port = os.environ.get("PORT", "8000")
    if not port.isdigit() or not 1 <= int(port) <= 65535:
        errors.append("PORT must be 1-65535")
    debug = os.environ.get("DEBUG", "false").lower()
    if debug not in ("true", "false"):
        errors.append("DEBUG must be true or false")
    if errors:
        sys.exit("invalid configuration:\n  " + "\n  ".join(errors))   # names only, never values
    return {"database_url": db, "port": int(port), "debug": debug == "true"}
```

In TypeScript the same role is usually a schema validator over `process.env` at import time. Keep the list of names in sync with `.env.example`; `env_check.py unused` catches drift.

## Secret handling rules

- Never print secret values in reports, logs or chat; compare by hash.
- Identify secrets by name (`*_KEY`, `*_SECRET`, `*_PASSWORD`, `*_TOKEN`, `*_DSN`) and by shape (URLs with `user:pass@`).
- Production secrets belong in a secrets manager or the platform's secret store; env files on disk are for local development. Rotation and leak response belong to the secrets management method.
