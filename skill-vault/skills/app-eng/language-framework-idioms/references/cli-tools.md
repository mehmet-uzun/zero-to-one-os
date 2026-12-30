# Command-line tools (implementation idioms, Rust examples)

Language-independent rules for implementing a command-line tool, with Rust and clap as the worked example. The command tree, flag naming, exit-code table and configuration precedence are designed with `cli-design`; this file covers how to build them well.

## Before writing

- **Existing tool:** read `Cargo.toml` (clap version, serde, tokio), the entry point (`src/main.rs` or `src/cli.rs`), whether clap uses derive or builder, the subcommand structure, existing error types, config structs and output helpers, and whether `src/lib.rs` separates logic from the CLI.
- **New tool:** check for a workspace `Cargo.toml`, `.cargo/config.toml` and `rust-toolchain.toml` (edition). Settle with the user: single command, multi-command or pipeline filter; what it operates on (files, network, stdin); flags only or a config file; human output, JSON or both; synchronous or async (synchronous unless there is real network concurrency); simple error chains (anyhow) or typed errors (thiserror in the library, anyhow in the binary).

## Rules (any language)

1. **stdout is data, stderr is everything else** (progress, warnings, errors), so `tool status --format json | jq` works.
2. `--format json` (or `--json`) prints one valid JSON document on stdout and nothing else there; errors still go to stderr with a non-zero exit code.
3. No colour when `NO_COLOR` is set or stdout is not a terminal.
4. Exit codes: 0 success, 1 runtime failure, 2 usage error (argument parsers do this by default); document any others.
5. A missing default config file means defaults, not an error; a config path the user passed explicitly must exist.
6. Precedence: flags over environment variables over config file over built-in defaults.
7. Error messages say what failed, on which input (path, URL), and how to fix it.
8. Parsing lives in one module; logic lives in a library or `commands/` module that is testable without spawning the binary.
9. Never prompt when stdin is not a terminal; provide flags for every interactive answer.

## Rust skeleton

```toml
[dependencies]
clap = { version = "4", features = ["derive", "env"] }
anyhow = "1"
serde = { version = "1", features = ["derive"] }
serde_json = "1"          # JSON output
toml = "0.8"              # config file
# thiserror = "2"         # typed errors in the library part

[dev-dependencies]
assert_cmd = "2"
predicates = "3"
tempfile = "3"
```

```rust
use clap::{Parser, Subcommand, ValueEnum};
use std::path::PathBuf;

/// One-line description shown in --help.
#[derive(Parser, Debug)]
#[command(name = "acme", version, about)]
pub struct Cli {
    /// Increase verbosity (-v, -vv)
    #[arg(short, long, action = clap::ArgAction::Count, global = true)]
    pub verbose: u8,
    /// Output format
    #[arg(long, value_enum, default_value_t = Format::Text, global = true)]
    pub format: Format,
    /// Config file (default: the user config directory)
    #[arg(long, env = "ACME_CONFIG", global = true)]
    pub config: Option<PathBuf>,
    #[command(subcommand)]
    pub command: Command,
}

#[derive(Subcommand, Debug)]
pub enum Command {
    /// Create a new project
    Init { name: String },
    /// Show project status
    Status,
}

#[derive(ValueEnum, Clone, Copy, Debug)]
pub enum Format { Text, Json }
```

- Doc comments on the derive structs become the help text; every subcommand and flag gets one.
- Errors: `anyhow::Context` on every fallible step (`.with_context(|| format!("reading {}", path.display()))`); `main` returns `anyhow::Result<()>` so the chain prints on stderr with exit code 1.
- Config: `#[derive(Deserialize, Default)]` struct; `load(explicit: Option<&Path>)` returns defaults when the default path does not exist and an error when an explicit path does not.
- Output: one small `Output` type that knows the format and verbosity; `data()` prints to stdout (pretty text or `serde_json::to_string_pretty`), `info()` / `warn()` print to stderr and stay silent in JSON mode unless verbose.
- Colour: disable when `NO_COLOR` is set or stdout is not a TTY (`std::io::IsTerminal`).
- Layout: `main.rs` (parse and dispatch), `cli.rs` (clap types), `config.rs`, `output.rs`, `error.rs` (if typed), `commands/<name>.rs`, `tests/cli.rs`.

## Tests

```rust
use assert_cmd::Command;
use predicates::prelude::*;

#[test]
fn json_status_is_valid_json() {
    let out = Command::cargo_bin("acme").unwrap()
        .args(["--format", "json", "status"]).assert().success().get_output().stdout.clone();
    serde_json::from_slice::<serde_json::Value>(&out).expect("stdout must be JSON");
}

#[test]
fn init_refuses_existing_directory() {
    let dir = tempfile::tempdir().unwrap();
    Command::cargo_bin("acme").unwrap()
        .args(["init", dir.path().to_str().unwrap()])
        .assert().failure().stderr(predicate::str::contains("already exists"));
}
```

Also cover `--help`, `--version`, a usage error (exit code 2), a missing explicit config file, and output with `NO_COLOR=1`.

## Other languages

| Language | Parser | Packaging the command |
|---|---|---|
| Python | argparse (stdlib), click, typer | `[project.scripts]` entry in `pyproject.toml` |
| Go | `flag` (stdlib), cobra | `cmd/<name>/main.go`, `go install` |
| Node.js | `node:util` `parseArgs`, commander, yargs | `bin` in `package.json`, shebang `#!/usr/bin/env node` |

The rules above apply unchanged.

## Anti-patterns

| Anti-pattern | Fix |
|---|---|
| Progress or log lines on stdout | stderr |
| Colour codes written into files and pipes | Honour `NO_COLOR` and TTY detection |
| Exit code 0 on failure | Non-zero, and 2 for usage errors |
| Crash when the default config file is missing | Defaults |
| Interactive prompt in CI | Flags, and detect non-interactive stdin |
| Logic inside argument-parsing code | Library functions called by thin commands |
| Test checks `stdout.starts_with("{")` | Parse the JSON |

## Closing chain (Rust)

```bash
cargo fmt --check
cargo clippy --all-targets -- -D warnings
cargo test                              # unit plus assert_cmd integration tests
cargo run -q -- --help >/dev/null       # the binary starts and prints help
```
