# rule-loosening-guard

A deterministic gate against rule-gaming. Under pressure to make a linter, formatter, type checker or test run pass, a model tends to change the rule instead of the code: switch a rule off, add an ignore entry, turn strictness off, skip the failing test, or put a suppression comment on the line. This `PreToolUse` hook looks at the file path and at the lines an edit adds or removes, and returns `ask` when the edit loosens a quality check. It never returns `deny`, because a deliberate rule change is legitimate and only needs a human yes.

Script: `plugins/guards/scripts/rule-loosening-guard.py` (Python 3, stdlib only, no network, about 400 ms budget, fail-open).

## What it checks

| Check | Files | Asks when |
|---|---|---|
| Pure quality config | ESLint, Prettier, Biome, Oxlint, Stylelint, JSHint, XO, Jest, Vitest, Playwright, Cypress, Karma, Mocha, AVA, nyc, c8, lint-staged, Ruff, Flake8, Pylint, mypy, Pyright, ty, Bandit, isort, `pytest.ini`, `.coveragerc`, ShellCheck, yamllint, hadolint, markdownlint, Taplo, golangci-lint, Clippy, rustfmt, RuboCop, PHPStan, Psalm, PHPCS, PHPUnit, Checkstyle, detekt, lint baselines, SwiftLint, clang-tidy, clang-format, pre-commit, lefthook, `.husky/`, `.semgrepignore`, Sonar | any change, including a new file (a new nested config can override the parent) |
| Mixed config | `tsconfig*.json`, `jsconfig*.json`, `package.json`, `deno.json(c)`, `pyproject.toml`, `setup.cfg`, `tox.ini`, `Cargo.toml`, CI workflows | only when the changed line sits in a quality section and loosens it (signals below) |
| Test files | `*.test.*`, `*.spec.*`, `test_*.py`, `*_test.go`, `*_spec.rb`, `*Test.java`, files under `test/`, `tests/`, `__tests__/`, `spec/`, `e2e/`, ... | a skip, only, xfail, ignore or disabled marker is added, or an assertion is commented out |
| Inline suppressions (strict mode) | code, shell, YAML, Dockerfile; never docs | `eslint-disable`, `@ts-ignore`, `@ts-expect-error`, `@ts-nocheck`, `biome-ignore`, `noqa`, `type: ignore`, `pylint: disable`, `nolint`, `NOLINT`, `#[allow(...)]`, `@SuppressWarnings`, `#pragma warning disable`, `rubocop:disable`, `phpstan-ignore`, `shellcheck disable=`, coverage ignore, ... |

Quality sections of mixed files: `compilerOptions`, `exclude`, `extends` (tsconfig); `eslintConfig`, `eslintIgnore`, `prettier`, `stylelint`, `jest`, `mocha`, `ava`, `nyc`, `c8`, `xo`, `standard`, `lint-staged` and flags in `scripts` (package.json); `lint`, `fmt`, `test`, `compilerOptions`, `exclude` and flags in `tasks` (deno); `[tool.ruff]`, `[tool.mypy]`, `[tool.pyright]`, `[tool.pytest]`, `[tool.coverage]`, `[tool.pylint]` and other Python tool tables (pyproject); `[flake8]`, `[mypy*]`, `[tool:pytest]`, `[coverage:*]` and flags in `[testenv*]` (setup.cfg, tox.ini); `[lints]`, `[workspace.lints]` (Cargo.toml); every line of a CI workflow.

Loosening signals inside those sections:

- strictness flag set to false or removed: `strict`, `noImplicitAny`, `strictNullChecks`, `noUnused*`, `noUnchecked*`, `exactOptionalPropertyTypes`, `useUnknownInCatchVariables`, `noEmitOnError`, mypy `disallow_*`, `warn_*`, `check_untyped_defs`, pytest `xfail_strict`, ...
- permissive flag set to true: `allowUnreachableCode`, `suppressImplicitAnyIndexErrors`, `ignoreDeprecations`, mypy `ignore_errors`, `ignore_missing_imports`, `allow_untyped_*`, `follow_imports = skip`, jest `passWithNoTests`
- check level lowered: pyright `typeCheckingMode` to off, basic or standard, `report*` to false, none, warning or information
- rule severity lowered to off or warn (ESLint, Stylelint, Deno, Clippy lint tables), rule entry removed, code removed from `select`, `enable` or `extends`
- in an existing file: an ignore, exclude, skip, disable, per-file-ignores, overrides, omit or baseline key touched
- numeric limit loosened: `max-line-length`, `line-length`, `max-complexity`, `max-args`, `max-warnings` raised; `fail_under`, coverage thresholds lowered
- loosening flags: `|| true`, `--passWithNoTests`, `--max-warnings -1`, `--exit-zero`, `--deselect`, `-k "not ..."`, `--ignore=`, `--exclude`, `--no-verify`, `continue-on-error: true`, `allow_failure: true`, `if: false`
- a quality command (`eslint`, `ruff check`, `mypy`, `tsc`, `pytest`, `npm run lint`, ...) or a strict flag (`--strict`, `--max-warnings 0`, `--check`, `-Werror`) removed from scripts or CI

Only changed lines count. The diff is a multiset of (section, stripped line), so moved lines and re-indentation do not trigger. A pre-existing skip in a rewritten test file does not trigger.

## What the user and Claude see

`permissionDecisionReason` (shown to the user in the prompt) uses one line per finding, in the `(L012) message` form:

```
rule-loosening-guard: this edit to tsconfig.json may loosen a quality check.
(L007) strictness flag turned off (strict): "strict": false,
Approve only if changing this rule or test is the task itself; otherwise reject so the code gets fixed.
```

`additionalContext` (for Claude) names the loosened checks and says: fix the code so the check passes, not the rule; no rules off or down to warn, no ignore or exclude entries, no lowered strictness or thresholds, no suppression comments, no skipped or focused tests, no commented-out assertions, no unsafe casts or mechanical type laundering; if approved, name the rule and the reason in the summary.

## Modes

| Variable | Effect |
|---|---|
| `MASTER_RULE_GUARD=ask` | default: config, mixed config and test-marker checks |
| `MASTER_RULE_GUARD=strict` | adds inline suppression checks; `MASTER_GUARD_PROFILE=strict` selects it too |
| `MASTER_RULE_GUARD=off` | disables the hook (also `0`, `false`, `no`) |
| `MASTER_RULE_GUARD_IGNORE=a,b` | extra fnmatch globs, matched against the project-relative path or the file name |
| `MASTER_RULE_GUARD_STOP=1` | enables the Stop part (off by default) |

`node_modules`, `vendor`, `third_party`, `.venv`, `dist`, `.tox` and cache directories are always skipped.

The Stop part runs when the main agent finishes a turn. It lists files changed against `HEAD` (staged, unstaged and untracked), keeps the quality config files, and reports those with findings as `additionalContext`, so Claude reverts or explains them. This also catches config edits made through Bash (`sed -i`, `echo >`), which the `Write|Edit|MultiEdit` matcher cannot see. The same set is reported once per session; it is silent when `stop_hook_active` is true, in plan mode, outside a git work tree, or without a `HEAD` commit.

## Run and verify

```bash
S=plugins/guards/scripts/rule-loosening-guard.py
python3 $S --self-test                               # 43 unit tests, allowed and asked inputs, exit 0
python3 $S check pyproject.toml                      # compare with the git HEAD version; exit 1 on findings
python3 $S check tsconfig.json --old tsconfig.base.json

# asked: strictness turned off (prints the hook JSON with "permissionDecision": "ask")
D=$(mktemp -d) && printf '{"compilerOptions": {"strict": true}}\n' > "$D/tsconfig.json"
printf '{"hook_event_name":"PreToolUse","tool_name":"Edit","cwd":"%s","tool_input":{"file_path":"%s/tsconfig.json","old_string":"\\"strict\\": true","new_string":"\\"strict\\": false"}}' "$D" "$D" | python3 $S
# allowed: no output
printf '{"hook_event_name":"PreToolUse","tool_name":"Write","cwd":"%s","tool_input":{"file_path":"%s/app.py","content":"x = 1\\n"}}' "$D" "$D" | python3 $S
```

## Requirements

`python3` (3.8 or later, stdlib only). The Stop part and `check` without `--old` use `git` read-only; without git they stay silent.

## Pitfalls

- `ask` needs a human. In headless runs (`claude -p`) without a permission host the prompt cannot be answered and the edit does not happen; set `MASTER_RULE_GUARD=off` for unattended jobs that legitimately edit config.
- There is no in-file bypass marker on purpose: a marker the agent can type would defeat the gate. Use `MASTER_RULE_GUARD_IGNORE` for generated configs and fixtures.
- Scaffolding a project creates many config files and asks for each; switch the hook off for that session or approve them.
- Context scanners for JSON, TOML and INI are line based and tolerant, not full parsers. Unusual layouts (one-line configs, TOML multi-line strings) fall back to fewer signals. An Edit whose `old_string` is not in the file is judged on the edit text alone ("of edit text" in the location).
- Key-based signals cannot tell direction: adding `filterwarnings = ["error"]` or `skipLibCheck: false` to an existing file also asks.
- `.only` in end-to-end specs is also reported by `e2e-spec-lint-hook` after the write; this hook asks before it. Both may show for the same line.
- Loosening done in Makefiles, build scripts (`build.gradle`, `composer.json` scripts) or editor settings is not covered.
