# Strict toolchain settings and the escape-hatch scan

Use when bootstrapping a project, tightening an existing one, or adding a gate to the closing chain. Never loosen a repository's existing settings to make a change pass; propose tightening as a separate, reviewed change, because enabling strict lints on a large codebase produces many findings at once.

## Strict settings per stack

| Stack | Beyond the default |
|---|---|
| Python | type checker in its strictest mode (for example basedpyright `typeCheckingMode = "all"`, or mypy `--strict`); ruff with a broad rule selection and per-rule exceptions; frozen dataclasses with `slots=True` |
| TypeScript | `strict` plus `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `verbatimModuleSyntax`; the project's linter set to forbid `any` and non-null assertions; run `tsc --noEmit` |
| Go | `gofumpt` and `goimports -local`; `golangci-lint` with the strict bundle including `exhaustive`, `errorlint`, `errcheck`, `bodyclose`, `sqlclosecheck`; `nilaway` for nil dereferences; tests with `-race -shuffle=on -count=1` |
| Rust | the lint tables below; nightly `miri` when `unsafe` is touched; `cargo-deny` and `cargo-machete` for dependencies |

### Rust `Cargo.toml` lint table

```toml
[lints.rust]
unsafe_op_in_unsafe_fn = "deny"
unused_must_use = "deny"
missing_debug_implementations = "warn"
unreachable_pub = "warn"
unexpected_cfgs = { level = "deny", check-cfg = ["cfg(loom)"] }   # typo in a cfg fails the build

[lints.clippy]
all = { level = "deny", priority = -1 }
pedantic = { level = "warn", priority = -1 }
nursery = { level = "warn", priority = -1 }
undocumented_unsafe_blocks = "deny"
multiple_unsafe_ops_per_block = "deny"
unwrap_used = "deny"
expect_used = "deny"
panic = "deny"
todo = "deny"
unimplemented = "deny"
indexing_slicing = "deny"
as_underscore = "deny"
allow_attributes = "deny"                 # silence with #[expect(lint, reason = "...")]
allow_attributes_without_reason = "deny"
let_underscore_must_use = "deny"
arithmetic_side_effects = "warn"
cast_possible_truncation = "warn"
dbg_macro = "warn"
```

- `priority = -1` on the groups lets specific lints below override them. A per-lint `"warn"` for a lint already denied by a group silently downgrades the deny: do not re-list group lints.
- Silence a lint only with `#[expect(clippy::name, reason = "...")]` on the smallest item. Unlike `#[allow]`, `#[expect]` fails the build once the lint stops firing, so stale exceptions cannot pile up.
- Workspaces: `[workspace.lints]` in the root and `[lints] workspace = true` in each member; `resolver = "3"` and `edition = "2024"` need `rust-version = "1.85"` or later.
- `clippy.toml` knobs: `too-many-arguments-threshold`, `cognitive-complexity-threshold`, `allow-unwrap-in-tests = true` (and the `expect`, `panic`, `dbg` equivalents).
- Release profile and `target-cpu=native` or PGO are deployment decisions: apply only with a before and after measurement.
- Features are additive: enabling one never removes an API, and `--all-features` always builds; use `dep:` for optional dependencies; exclusive backends fail loudly with `compile_error!`. `build.rs` declares every input with `cargo::rerun-if-changed=` and writes only under `OUT_DIR`.

Rust CI sketch (each as its own job): `cargo +nightly fmt --all -- --check`; `cargo clippy --all-targets --all-features --workspace -- -D warnings`; `cargo nextest run ...` plus `cargo test --doc`; `RUSTDOCFLAGS="-D warnings" cargo doc --no-deps`; an MSRV `cargo check` on the pinned `rust-version`; `cargo deny check`; `cargo machete`; and, when `unsafe` exists, `cargo +nightly miri nextest run` with `MIRIFLAGS="-Zmiri-strict-provenance -Zmiri-symbolic-alignment-check"` (a second pass with `-Zmiri-tree-borrows`).

## Escape-hatch scan (optional closing step)

`scripts/escape_scan.py` flags hatches inside code that configuration-level lint settings do not report. It is read-only, offline and uses only the Python standard library.

```bash
D=<skill directory>
python3 "$D/scripts/escape_scan.py" <changed paths or directories>   # exit 0 clean, 1 findings, 2 input error
python3 "$D/scripts/escape_scan.py" --list                           # rules per language
python3 -m unittest discover -s "$D/tests" -v                        # self-test
```

| Language | Rules |
|---|---|
| Python | `cast(Any, ...)`, `# type: ignore` or `# pyright: ignore`, bare `except:`, `except` whose body only passes |
| TypeScript | `as any` and `: any`, `@ts-ignore` and `@ts-expect-error`, non-null assertion `x!`, empty `catch` |
| Go | `_ = err`, `//nolint` without linter names and a reason, `panic` and `log.Fatal` outside `main` and tests |
| Rust | `.unwrap()` and `.expect()` outside tests, `unsafe` without a `// SAFETY:` comment in the preceding 5 lines, `#[allow]` without `reason =`, `let _ = call()` |

Exemption: put `escape-ok: <reason>` on the same line or the line above. A bare marker without a reason does not exempt. Findings are heuristics (the scanner is line-based): confirm each one, fix the type or the handling, and only then consider an exemption. Do not add exemptions in bulk to turn the scan green. It is a complement to the project's linter, not a replacement; the repository's own opinionated rules (framework, size limits, library choices) are intentionally not encoded here.

## Pitfalls

- Enabling a strict group in one commit with hundreds of new findings: stage it per crate or per directory and keep the change reviewable.
- Treating `strict: true` or `-D warnings` as "strict enough": the extra flags above are what catch indexing, optional-property and import-elision bugs.
- Silencing with `#[allow]`, `# noqa` or `//nolint` without a reason, which hides the exception from review.
- Running the escape scan on generated code or vendored directories; point it at the changed source paths.
