---
name: regex-builder
description: "Write, explain or debug a regular expression for a chosen flavor; test against match and no-match cases, capture groups, catastrophic backtracking and ReDoS timing. build a regex, lookahead. Regex yaz, düzenli ifade test et, desen neden eşleşmiyor, yakalama grubu."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Regex builder

Turn a plain-language description into the simplest regular expression that is correct for the target flavor, then prove it: a table of must-match and must-not-match inputs with captured groups, a TP/TN/FP/FN accuracy line, and a timed ReDoS probe on adversarial input of at least 1000 characters.

## When to use

- Writing a regex from a description ("match ISO dates", "extract the order id from these log lines").
- Explaining what an existing pattern matches, or debugging why it matches too much, too little or nothing.
- Checking a pattern for catastrophic backtracking or ReDoS before it runs on user input.
- Porting a pattern between flavors (Python, JavaScript, Java, PCRE, Go, .NET, Ruby, POSIX).

## When not to use

- Parsing nested or structured formats (HTML, JSON, XML, source code, CSV with quoting): use a real parser.
- Full validation of emails, URLs, IP addresses or dates where a standard library validator exists: use the validator, keep the regex as a cheap pre-filter at most.
- Cutting LLM pipeline cost by replacing model calls with rules: use `llm-cost-routing`.
- General slow-code investigations where the regex is not yet the suspect: use `perf-investigator`.

## Requirements

- `python3` 3.8+ standard library for `scripts/regex_test.py` (tests the Python `re` flavor).
- Optional, for other flavors: the target runtime (`node`, `perl`, `pcre2test`, `ruby`, `go`, `java`, `pwsh`). Commands in [references/flavors.md](references/flavors.md).

## Steps

Set `SKILL_DIR` to the directory containing this SKILL.md; the harness is `python3 "$SKILL_DIR/scripts/regex_test.py"`.

1. **Pin the flavor and the match semantics first.** Language and API (`re.fullmatch`, `String.match`, `Matcher.find`, `grep -E`...), flags (case, multiline, dotall, Unicode), and whether the pattern must match the whole string, find a substring, or find all occurrences. If unknown, ask; a pattern is only correct relative to a flavor. Check [references/flavors.md](references/flavors.md) for features the flavor lacks (lookbehind, backrefs and lookaround are absent in RE2-family engines).

2. **Decompose the description** into literals, character classes, repetition (exact count, range, optional), alternatives, and the parts to capture. Write each as a phrase before writing any syntax.

3. **Write the cases before the pattern.** At least 3 inputs that must match and 3 that must not, including near misses (one character off, wrong separator, extra prefix or suffix). Add boundary cases: empty string, match at the very start and end, trailing newline, leading or trailing spaces, CRLF line endings, Unicode letters or digits when international text is possible, a very long input. For extraction, write the expected group values. Save as a case file:
   ```json
   {"pattern": "", "mode": "fullmatch", "flags": [],
    "cases": [
      {"input": "2024-07-31", "expect": true, "groups": {"year": "2024", "month": "07", "day": "31"}},
      {"input": "2024-13-01", "expect": false},
      {"input": "2024-07-31\n", "expect": false},
      {"input": "", "expect": false}
    ]}
   ```
   `mode` is `search`, `match`, `fullmatch` or `findall` (then `expect` is the list of matches). Optional per case: `"match"` (exact matched text), `"groups"` (dict for named, list for positional).

4. **Build incrementally, simplest first.** Start with the smallest pattern that matches the positive cases, run the harness, then add one feature at a time and re-run:
   - Anchor (`^...$`, `\A...\z`, or a full-match API) when the whole string must match; otherwise partial matches slip through.
   - Named groups (`(?P<name>...)` in Python, `(?<name>...)` elsewhere) for parts to extract; non-capturing `(?:...)` for everything else.
   - A character class instead of single-character alternation: `[abc]`, not `(a|b|c)`.
   - Explicit counts and ranges (`{4}`, `{1,3}`) instead of `+` where the length is known; lazy `*?` only where it is really needed.
   - Escape metacharacters in literals (`.`, `+`, `?`, `(`, `[`, `{`, `\`, `|`, `^`, `$`); `[0-9]` instead of `\d` when only ASCII digits are valid.
   - Lookahead or lookbehind only for context that must not be consumed, and only if the flavor supports it.

5. **Avoid catastrophic backtracking by construction.**
   - No nested quantifiers over content that both levels can consume: `(a+)+`, `(\w+\s?)*`, `(.*,)*`.
   - Alternation branches inside a repeat must be mutually exclusive: not `(\w|\d)+`.
   - Between delimiters use a negated class (`"[^"]*"`) rather than `".*?"`.
   - Adjacent quantifiers must not overlap: `\s*\s*`, `\d+\d*`, `.*.*=` are polynomial.
   - Where the flavor supports it, use atomic groups `(?>...)` or possessive quantifiers `*+`; bound repetition on untrusted input.

6. **Run the harness and fix until it passes.**
   ```bash
   python3 "$SKILL_DIR/scripts/regex_test.py" cases.json
   python3 "$SKILL_DIR/scripts/regex_test.py" --pattern '^[0-9]{4}$' --mode fullmatch --match 2024 --no-match 202 --no-match 20245
   ```
   Each case runs in a child process with a timeout (default 2 s), so a runaway pattern shows TIMEOUT instead of hanging. Output: a markdown table (input, expected, actual, result, matched text, groups), problem lines for wrong groups or matched text, `Accuracy: TP TN FP FN`, a ReDoS probe (adversarial inputs built from the positive cases' characters plus custom `redos.inputs`, length at least 1000, default 5000, timed at half and full length; a timeout or more than 3x time growth on doubled input is flagged), and a static nested-quantifier check. Exit 0 means every case passed and nothing was flagged; 1 means a failure; 2 means a usage or compile error. Fix each FP by tightening (anchors, narrower class, explicit count) and each FN by loosening one element at a time; re-run after every change.

7. **Verify in the target flavor.** If the target is not Python, translate syntax (named group form, lookbehind limits, `\Z` vs `\z`, flags) and run the same inputs through the one-liner for that runtime in [references/flavors.md](references/flavors.md), plus its timing check for backtracking flavors. Compare with the Python table. If the runtime is unavailable, state "not verified in <flavor>".

8. **Deliver:**
   - The final pattern in the target language's literal syntax (raw string in Python, `/.../flags` in JavaScript, doubled backslashes in Java and C# regular strings).
   - A plain-language sentence of what it matches and what it deliberately rejects.
   - A commented breakdown, one line per component (or the verbose-mode form where the flavor supports `x`):
     ```text
     ^                          start of string
     (?P<year>[0-9]{4})         year: exactly four ASCII digits
     -                          literal hyphen
     (?P<month>0[1-9]|1[0-2])   month 01-12
     -
     (?P<day>0[1-9]|[12][0-9]|3[01])   day 01-31 (no per-month check: validate the date in code)
     \Z                         true end of string, so "2024-07-31\n" is rejected
     ```
   - The harness table, the accuracy line, the ReDoS line, and the flavor it was verified in.

## Debugging an existing pattern

1. Reproduce: put the failing input and one input that should behave the opposite way in a case file and run the harness, in the flavor actually used.
2. Check, in order: the flavor's syntax support; the API mode (search vs whole-string); escaping lost in the string literal; flags (case, multiline, dotall); `$` matching before a trailing newline; `\r` from CRLF input; greedy `.*` overreaching; Unicode `\d`/`\w`.
3. Shrink: remove components from the end until the input matches, then add them back one by one; the component that breaks it is the culprit.
4. Fix, add the input as a permanent case, re-run until exit 0.

## Verification

- `regex_test.py` exits 0 on the final case file; the table has at least one must-not-match case and a boundary case (empty or trailing newline).
- The ReDoS line reports `OK` with length ≥ 1000; any static nested-quantifier warning is explained (for example a required separator between repetitions).
- For a non-Python target, the flavor's one-liner output agrees with the table, or the answer says "not verified in <flavor>".
- Harness self-test: `python3 "$SKILL_DIR/scripts/regex_test.py" --selftest` prints `selftest OK`.

## Pitfalls

- Missing anchors: `[0-9]{4}` "validates" `12345` in search mode.
- `$` in Python, Java, PCRE and .NET also matches before a final `\n`; use `\Z`/`\z` or a full-match API for validation.
- Python 3 `\d` matches non-ASCII digits; use `[0-9]` or the ASCII flag when input must be ASCII.
- Ruby `^` and `$` are always line anchors; a multi-line string can pass a "whole string" check line by line. Use `\A` and `\z`.
- Backslashes are consumed twice in non-raw string literals; test the pattern exactly as the program receives it.
- `.` does not match newlines by default; `[\s\S]` or the dotall flag does.
- Greedy `.*` between delimiters spans to the last delimiter on the line; use a negated class.
- A pattern that is fast on the cases can still be exponential on a crafted input; only the timed probe is evidence.
- Linear-time engines (RE2, Go, Rust) reject lookaround and backreferences; restructure rather than emulate.
- Testing only positives proves nothing about specificity; every table needs must-not-match rows.

## References

- [references/flavors.md](references/flavors.md): feature and semantics tables per flavor, one-line checks for Node, Perl, PCRE2, Ruby, Go, Java, .NET, and the timing check under a kill timer.
- `scripts/regex_test.py`: the harness (`--help`, `--selftest`, `--json` for machine-readable output).
