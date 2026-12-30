#!/usr/bin/env python3
"""Generic contract checks for a command-line tool, run against the real binary as a subprocess.

Usage:
  CLI="acme" python3 cli_contract_test.py -v
  CLI="python3 -m acme" CLI_SUBCOMMANDS="list delete" CLI_JSON_ARGS="list --json" \
    CLI_PROMPT_ARGS="delete demo" python3 cli_contract_test.py -v

Environment:
  CLI                 command that starts the tool (required; split like a shell would)
  CLI_SUBCOMMANDS     space-separated subcommands whose --help is checked; also enables
                      the unknown-subcommand check
  CLI_JSON_ARGS       arguments that must exit 0 and print valid JSON (or JSON Lines) on stdout
  CLI_PROMPT_ARGS     arguments that would ask a question on a TTY; without a TTY they must
                      finish promptly with exit 0 (non-interactive default) or 2 (refused)
  CLI_REQUIRED_FLAGS  flags the root --help must mention (default "--json --quiet --no-color";
                      set to an empty string to skip)
  CLI_HELP_WIDTH      maximum help line width (default 80)
  CLI_TIMEOUT         seconds allowed per invocation (default 10)

Standard library only. pytest also collects these tests. Copy the file into the project's
test suite as a starting point and add tool-specific cases next to the generic ones.
"""
import json
import os
import re
import shlex
import subprocess
import sys
import unittest

ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")
SEMVER = re.compile(r"\b\d+\.\d+\.\d+")
UNKNOWN_FLAG = "--definitely-not-a-real-flag"
UNKNOWN_COMMAND = "definitely-not-a-real-command"


def _words(name, default=""):
    return shlex.split(os.environ.get(name, default))


CLI = _words("CLI")
SUBCOMMANDS = _words("CLI_SUBCOMMANDS")
JSON_ARGS = _words("CLI_JSON_ARGS")
PROMPT_ARGS = _words("CLI_PROMPT_ARGS")
REQUIRED_FLAGS = _words("CLI_REQUIRED_FLAGS", "--json --quiet --no-color")
WIDTH = int(os.environ.get("CLI_HELP_WIDTH", "80"))
TIMEOUT = float(os.environ.get("CLI_TIMEOUT", "10"))


def setUpModule():
    if not CLI:
        raise unittest.SkipTest('set CLI to the command that starts the tool, e.g. CLI="acme"')


def run(args, no_color=False):
    """Run the tool with stdin closed and stdout/stderr piped (never a TTY)."""
    env = dict(os.environ)
    env.pop("NO_COLOR", None)
    env["COLUMNS"] = str(WIDTH)
    env["TERM"] = "xterm-256color"  # a color-capable TERM: the tool must still see the pipe
    if no_color:
        env["NO_COLOR"] = "1"
    return subprocess.run(
        CLI + list(args),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=TIMEOUT,
        env=env,
    )


def describe(args, proc):
    return (
        f"\n$ {shlex.join(CLI + list(args))}\nexit={proc.returncode}"
        f"\n--- stdout ---\n{proc.stdout[:2000]}\n--- stderr ---\n{proc.stderr[:2000]}"
    )


def parse_json_output(text):
    try:
        return json.loads(text)
    except ValueError:
        lines = [line for line in text.splitlines() if line.strip()]
        if not lines:
            raise
        return [json.loads(line) for line in lines]


class HelpAndVersion(unittest.TestCase):
    def check_help(self, args):
        proc = run(args)
        self.assertEqual(proc.returncode, 0, "--help must exit 0" + describe(args, proc))
        self.assertTrue(proc.stdout.strip(), "--help must print to stdout" + describe(args, proc))
        wide = [line for line in ANSI.sub("", proc.stdout).splitlines() if len(line) > WIDTH]
        self.assertFalse(wide, f"help lines wider than {WIDTH} columns: {wide[:3]}")
        return proc.stdout

    def test_root_help(self):
        text = self.check_help(["--help"])
        missing = [flag for flag in REQUIRED_FLAGS if flag not in text]
        self.assertFalse(missing, f"root --help does not mention {missing}")

    def test_subcommand_help(self):
        if not SUBCOMMANDS:
            self.skipTest("CLI_SUBCOMMANDS not set")
        for sub in SUBCOMMANDS:
            with self.subTest(subcommand=sub):
                self.check_help([sub, "--help"])

    def test_version(self):
        proc = run(["--version"])
        self.assertEqual(proc.returncode, 0, describe(["--version"], proc))
        self.assertRegex(proc.stdout, SEMVER, "--version must print a semantic version on stdout")


class UsageErrors(unittest.TestCase):
    def check_usage_error(self, args):
        proc = run(args)
        self.assertEqual(proc.returncode, 2, "usage errors must exit 2" + describe(args, proc))
        self.assertEqual(proc.stdout.strip(), "", "usage errors must not write to stdout" + describe(args, proc))
        self.assertTrue(proc.stderr.strip(), "usage errors must explain the problem on stderr")

    def test_unknown_flag(self):
        self.check_usage_error([UNKNOWN_FLAG])

    def test_unknown_subcommand(self):
        if not SUBCOMMANDS:
            self.skipTest("CLI_SUBCOMMANDS not set")
        self.check_usage_error([UNKNOWN_COMMAND])


class OutputStreams(unittest.TestCase):
    def samples(self):
        yield ["--help"]
        if JSON_ARGS:
            yield JSON_ARGS

    def test_no_ansi_when_piped(self):
        for args in self.samples():
            with self.subTest(args=args):
                proc = run(args)
                self.assertIsNone(ANSI.search(proc.stdout + proc.stderr),
                                  "color codes in piped output" + describe(args, proc))

    def test_no_color_env(self):
        for args in self.samples():
            with self.subTest(args=args):
                proc = run(args, no_color=True)
                self.assertIsNone(ANSI.search(proc.stdout + proc.stderr),
                                  "NO_COLOR=1 ignored" + describe(args, proc))

    def test_json_output(self):
        if not JSON_ARGS:
            self.skipTest("CLI_JSON_ARGS not set")
        proc = run(JSON_ARGS)
        self.assertEqual(proc.returncode, 0, describe(JSON_ARGS, proc))
        try:
            parse_json_output(proc.stdout)
        except ValueError as exc:
            self.fail(f"stdout is not valid JSON ({exc})" + describe(JSON_ARGS, proc))


class NonInteractive(unittest.TestCase):
    def test_no_prompt_without_tty(self):
        if not PROMPT_ARGS:
            self.skipTest("CLI_PROMPT_ARGS not set")
        try:
            proc = run(PROMPT_ARGS)
        except subprocess.TimeoutExpired:
            self.fail(f"hung for {TIMEOUT}s with no TTY: it is waiting for input it can never get")
        self.assertIn(proc.returncode, (0, 2),
                      "without a TTY expect 0 (safe default) or 2 (refused, flag needed)"
                      + describe(PROMPT_ARGS, proc))
        if proc.returncode == 2:
            self.assertTrue(proc.stderr.strip(), "a refusal must name the flag to pass on stderr")


if __name__ == "__main__":
    if not CLI:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    unittest.main()
