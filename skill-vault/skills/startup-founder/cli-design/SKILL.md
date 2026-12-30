---
name: cli-design
description: "Use when writing or reviewing a command-line tool: subcommand tree, flags and aliases, exit codes, --json output, stdout vs stderr, help text, config precedence, non-interactive mode, shell completion. TR: komut satırı aracı, CLI tasarımı, alt komut, bayrak, çıkış kodu."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# CLI Design

Build or review a command-line tool against one predictable contract (consistent command tree, standard flags, clean stdout and stderr split, POSIX exit codes, safe non-interactive behavior) and prove it with tests that run the real binary as a subprocess.

## When to use

- Writing a new CLI, adding a subcommand or flag, or turning a script into a reusable tool. Small scripts included: the contract costs a few lines.
- Reviewing an existing CLI, or a change to its arguments, output or exit behavior.
- A tool misbehaves in pipes, CI or cron: hangs on a prompt, writes color codes into files, exits 0 on failure, mixes log lines into data.
- Adding `--json` output, a config file, environment variable overrides or shell completion.

## When not to use

- Wrapping an existing app, REST API or MCP server as an agent-facing CLI plus companion skill: use the `/agent-cli-harness` command.
- Driving someone else's interactive CLI or REPL in a terminal pane: use `terminal-session-control`.
- End-to-end testing of a full-screen terminal UI through a PTY: use `desktop-tui-e2e-testing`.
- HTTP or RPC API contracts: use `api-contract-design`. The release pipeline that publishes the package: use `ci-pipelines`.

## Steps

1. **Gather requirements.** Who runs it (people, scripts, CI, agents), on which runtime and OS, how many commands it will grow to, and whether interactive use or scripted automation is primary. When the repo already has a CLI, read its parser setup and follow its conventions; record deviations from this contract as decisions. In review mode, run the Verification section and report each finding as `command → observed → expected → fix`.
2. **Pick the framework.** Use what the repo already uses. Otherwise choose by language ecosystem, need for plugins, and depth of subcommand nesting:

   | Language | Default | Pick instead when | Completion |
   |---|---|---|---|
   | Python | argparse (stdlib, zero dependencies) | Click or Typer: deep subcommand trees, built-in prompts | Click and Typer built in; argparse needs argcomplete |
   | Node.js | Commander.js | yargs: complex parsing and validation; oclif: plugin system, large command surface; Ink: full-screen interactive UI | yargs `.completion()`; oclif autocomplete plugin |
   | Go | cobra | urfave/cli: lighter, fewer conventions | cobra generates a `completion` command |
   | Rust | clap (derive API) | add dialoguer for prompts | clap_complete |

3. **Design the command tree.** One naming scheme for the whole tool (`acme <noun> <verb>` or `acme <verb>`, never both). Every flag has a GNU-style long option; give a short alias only to frequent operations. A flag means the same thing in every command (`-f` cannot be `--force` here and `--file` there). Reserve the standard flags:

   | Flag | Scope | Meaning |
   |---|---|---|
   | `-h`, `--help` | every command | usage, description, examples; exit 0 |
   | `--version` | root | semantic version on stdout; exit 0 |
   | `--json` | every command that prints a result | machine-readable result on stdout |
   | `-q`, `--quiet` | every command | hide progress and info messages; errors and the result still print |
   | `--no-color` | every command | disable color (same as `NO_COLOR=1`) |
   | `-y`, `--yes` | commands that ask for confirmation | answer yes without prompting |
   | `-n`, `--dry-run` | commands that change state | show what would change, change nothing |

4. **Parse strictly.** Reject unknown flags and extra arguments. Validate and coerce types at parse time (paths, integers, durations, enums) and declare mutually exclusive option groups where the semantics require it. A usage error prints one line saying what is wrong and how to fix it, with a "did you mean" suggestion for a misspelled command or flag (built into cobra, clap and Commander.js; Python 3.14+ argparse covers subcommands and choices with `suggest_on_error=True`; otherwise use `difflib.get_close_matches`), then exits 2. Treat `-` as a file argument meaning stdin, and read stdin when input is piped to a command that takes file input.
5. **Write the help text.** Usage line, one-sentence description, options, and at least two runnable examples; every line fits 80 columns. Template:

   ```
   Usage: acme sync [OPTIONS] SOURCE DEST

   Copy changed files from SOURCE to DEST.

   Options:
     -n, --dry-run   Show what would change, change nothing
     -y, --yes       Skip the confirmation prompt
         --json      Print the result as JSON on stdout
     -q, --quiet     Hide progress and info messages
         --no-color  Disable colored output (also NO_COLOR=1)
     -h, --help      Show this help and exit

   Examples:
     acme sync ./site /mnt/backup/site --dry-run
     acme sync ./site /mnt/backup/site --yes --json | jq .changed
   ```

6. **Route output.** stdout carries only the command's result; in `--json` mode exactly one JSON document (JSON Lines for streams) with no log lines and no color codes. Diagnostics, progress, warnings and prompts go to stderr. Treat the `--json` shape as a contract: add fields, do not rename or remove them without a version bump. Color only when the target stream is a TTY, `TERM` is not `dumb`, `NO_COLOR` is unset or empty, and `--no-color` was not given. Long-running operations show progress with an estimated time remaining on stderr, only when stderr is a TTY and `--quiet` is off.
7. **Load configuration with a fixed precedence:** CLI flag > environment variable > config file > built-in default. Name variables with one prefix (`ACME_TIMEOUT` for `--timeout`), read the config file from `--config PATH` or `$XDG_CONFIG_HOME/acme/` (default `~/.config/acme/`), and parse flags with a default of "not given" so a flag that was not passed does not mask the lower layers. Secrets come from an environment variable, a file or stdin, never from a flag value: flags are visible in process lists and shell history.
8. **Add shell completion** for bash, zsh, fish and PowerShell where the framework can generate it, exposed as `acme completion <shell>` printing the script to stdout, with install instructions in that command's help.
9. **Write integration tests that run the binary as a subprocess** and assert on stdout, stderr and exit code (skeleton below). Start from `scripts/cli_contract_test.py` for the generic checks and add the tool's own cases.
10. **Package and test the install.** Shebang `#!/usr/bin/env node` (or `python3`) plus the executable bit; `"bin"` in `package.json`, `[project.scripts]` in `pyproject.toml`, a `[[bin]]` target in `Cargo.toml`, `cmd/<tool>/main.go` for Go. Install into a throwaway prefix, not the global environment, and run it from outside the repo:

    ```bash
    PREFIX="${TMPDIR:-/tmp}/cli-install"
    npm pack && npm install -g --prefix "$PREFIX" ./acme-1.2.3.tgz      # Node.js
    python3 -m venv "$PREFIX" && "$PREFIX/bin/pip" install .           # Python
    cargo install --path . --root "$PREFIX"                            # Rust
    GOBIN="$PREFIX/bin" go install ./cmd/acme                          # Go
    cd / && "$PREFIX/bin/acme" --version
    ```

    If the package is meant to run through `npx` or `bunx`, try that path too.

## Contract checklist

- [ ] Exit codes: 0 success, 1 runtime error (the operation failed), 2 usage error (unknown flag, missing or invalid argument, confirmation refused in non-interactive mode), 128+N after signal N (130 for SIGINT, 143 for SIGTERM). Document any extra code in `--help`.
- [ ] stdout holds only the result; diagnostics, progress, warnings and prompts go to stderr.
- [ ] `--help` on every command, with examples, within 80 columns; `--version` prints a semantic version.
- [ ] `--json`, `--quiet` and `--no-color` on every command; `NO_COLOR` set to a non-empty value disables color.
- [ ] Precedence: flag > environment variable > config file > default.
- [ ] Never prompts when stdin is not a TTY; every answer can come from a flag (`--yes`, explicit values).
- [ ] SIGINT and SIGTERM run cleanup (temp files, locks, child processes, terminal state) before exiting.
- [ ] Piped input works: `-` means stdin.
- [ ] Errors are one line `error: <what went wrong>` plus a hint; no stack trace unless a debug or verbose flag is set.
- [ ] Shell completion for bash, zsh, fish and PowerShell where the framework supports it.
- [ ] Long operations show progress with an ETA on stderr, only on a TTY.

## Patterns

Interactive mode only on a TTY, color detection, signal cleanup and exit codes (Python; the same shape works in any language):

```python
import os, signal, sys

EXIT_OK, EXIT_ERROR, EXIT_USAGE = 0, 1, 2

def color_enabled(no_color_flag: bool, stream=sys.stdout) -> bool:
    if no_color_flag or os.environ.get("NO_COLOR"):      # set and non-empty disables color
        return False
    return stream.isatty() and os.environ.get("TERM") != "dumb"

def confirm(question: str, assume_yes: bool) -> bool:
    if assume_yes:
        return True
    if not (sys.stdin.isatty() and sys.stderr.isatty()):  # pipe, CI, cron: never ask
        print(f"error: {question} needs confirmation; re-run with --yes", file=sys.stderr)
        raise SystemExit(EXIT_USAGE)
    sys.stderr.write(f"{question} [y/N] ")                # the prompt goes to stderr, not stdout
    sys.stderr.flush()
    return sys.stdin.readline().strip().lower() in ("y", "yes")

def _on_term(signum, frame):
    raise SystemExit(128 + signum)                        # unwinds through finally -> cleanup

def main(argv=None) -> int:
    signal.signal(signal.SIGTERM, _on_term)
    args = build_parser().parse_args(argv)                # argparse exits 2 on usage errors
    try:
        return run(args)                                  # EXIT_OK, or EXIT_ERROR after printing "error: ..."
    except KeyboardInterrupt:
        return 130
    finally:
        cleanup()                                         # temp files, locks, child processes

if __name__ == "__main__":
    sys.exit(main())
```

TTY checks elsewhere: Node.js `process.stdin.isTTY` and `process.stdout.isTTY`; Go `term.IsTerminal(int(os.Stdin.Fd()))` from `golang.org/x/term`; Rust `std::io::stdin().is_terminal()` via `std::io::IsTerminal`.

argparse global flags: options defined only on the root parser are rejected after the subcommand (`acme list --json`). Put them in a parent parser with `add_help=False` and `default=argparse.SUPPRESS`, pass it via `parents=[common]` to the root and to every subparser, and read them with `getattr(args, "json", False)`.

Subprocess test skeleton (Python `unittest`, also collected by pytest; the same assertions apply with `child_process.spawnSync`, Go `exec.Command` or Rust `assert_cmd`):

```python
import json, os, subprocess, unittest

CLI = ["acme"]

def run(*args, **env):
    return subprocess.run(CLI + list(args), stdin=subprocess.DEVNULL, capture_output=True,
                          text=True, timeout=10, env={**os.environ, **env})

class AcmeCli(unittest.TestCase):
    def test_list_json(self):
        p = run("list", "--json")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIsInstance(json.loads(p.stdout), list)    # stdout is pure JSON
        self.assertNotIn("\x1b[", p.stdout)                  # no color into a pipe

    def test_usage_error(self):
        p = run("list", "--bogus")
        self.assertEqual(p.returncode, 2)
        self.assertEqual(p.stdout, "")                       # errors never touch stdout
        self.assertIn("--bogus", p.stderr)

    def test_no_prompt_without_tty(self):
        p = run("delete", "demo")                            # stdin is not a TTY
        self.assertEqual(p.returncode, 2)                    # refused, did not hang
        self.assertIn("--yes", p.stderr)

if __name__ == "__main__":
    unittest.main()
```

## Verification

1. Generic contract checks against the real binary (standard library only; set the variables your tool supports):

   ```bash
   CLI="acme" CLI_SUBCOMMANDS="list delete" CLI_JSON_ARGS="list --json" \
     CLI_PROMPT_ARGS="delete demo" python3 <skill-dir>/scripts/cli_contract_test.py -v
   ```

   It checks: `--help` exits 0 within 80 columns and names `--json`, `--quiet`, `--no-color` (override with `CLI_REQUIRED_FLAGS`); every listed subcommand's `--help`; `--version` prints a semantic version; unknown flag and unknown subcommand exit 2 with empty stdout and a message on stderr; no ANSI codes in piped output or under `NO_COLOR=1`; `CLI_JSON_ARGS` prints valid JSON; `CLI_PROMPT_ARGS` finishes without a TTY with exit 0 or 2 instead of hanging. Every test must pass, or a skipped one must be explained.
2. The project's own subprocess tests pass.
3. JSON output parses: `acme list --json | jq -e . >/dev/null` (or `python3 -m json.tool`).
4. Invalid input gives a useful error: misspell a subcommand and a flag; the message names the problem and suggests the correction.
5. Signals: start a long operation, press Ctrl-C (or `kill -TERM <pid>`); the exit code is 130 (143) and no temp files or locks remain.
6. Completion scripts are valid: `acme completion bash | bash -n`, `acme completion zsh > "${TMPDIR:-/tmp}/_acme" && zsh -n "${TMPDIR:-/tmp}/_acme"`, then try suggestions for commands, flags and dynamic values in a shell.
7. The installed binary from Step 10 runs from outside the repo.

## Pitfalls

- **Logs on stdout.** A single "loading..." line breaks `| jq` and every downstream parser. Route everything except the result to stderr.
- **Python `input()` writes its prompt to stdout**, which corrupts piped output; write the prompt to stderr and read with `sys.stdin.readline()`.
- **Prompting without a TTY.** CI and cron jobs hang until timeout, or crash on EOF with exit 1. Check the TTY first and fail fast with exit 2 naming the flag to pass.
- **Exit 1 for usage errors.** argparse, Click and clap exit 2 by default; Commander.js, yargs and a typical cobra `main()` exit 1, so map parse errors to 2 explicitly. Catching every exception and exiting 0 hides failures from scripts.
- **Colors into pipes and files.** Check the stream with `isatty`, honor `NO_COLOR` and `--no-color`, and treat `TERM=dumb` as no color. Spinners and progress bars on a non-TTY flood logs.
- **Defaults that mask precedence.** If the parser fills in a default, the code cannot tell that the flag was not given and the environment variable and config file never apply. Default to "not given" and resolve the layers afterwards.
- **Inconsistent flags.** The same short flag meaning different things in different subcommands, or a flag available on one command and missing on its sibling.
- **Silent `--json` changes.** Renaming a key breaks every script built on it; treat the JSON shape like an API contract.
- **Secrets in flags.** `--token abc` leaks through `ps` and shell history; read secrets from an environment variable, a file or stdin.
- **Testing functions instead of the binary.** Unit tests of the handler miss argument parsing, stream routing, exit codes and the entry point; keep at least one subprocess test per command.
- **Help that only lists flags.** Without examples users guess; lines wider than 80 columns wrap badly in narrow terminals and CI logs.

## Requirements

- `python3` (standard library only) for `scripts/cli_contract_test.py`. Optional: `jq` for JSON checks, the target shells for completion checks.
