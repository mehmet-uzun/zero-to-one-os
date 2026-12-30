---
name: error-explain
description: "Use to explain what an error message, exit code or stack trace means and where to look, without changing code; hands off to debugging if a fix is wanted. what does this error mean, explain traceback, error code; bu hata ne demek, hata mesajını açıkla, stack trace oku"
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Error explain

Explain what an error message, exit code or stack trace means, where it comes from and where to look, without changing any code: classify it, parse its fields, find the first application frame, match it to a known pattern, rank the likely causes, and hand off to `debug-root-cause` when the user wants a fix.

## When to use

- "What does this error mean?", "explain this traceback", "what is exit code 137?"
- A pasted error, log excerpt or stack trace where the user first wants to understand it.
- Several errors in a log that may share one cause and need grouping.
- Before a fix, to give `debug-root-cause` a clean starting point (signature, first application frame, ranked causes).

## When not to use

- The user wants it fixed: `debug-root-cause` (this method's output is its Phase 1 input).
- Build, compile, type-check or dependency-resolution failure that should be made green: the `build-fixer` agent.
- Locating which network layer fails with live probes: `network-api-triage` (this method explains the codes).
- Slowness, memory growth, timeouts under load: `perf-investigator`.
- Many failing tests in a red suite: the `test-failure-triage` agent.

## Steps

1. **Get the whole error and its context.** The complete message and every frame (not a screenshot crop), the command or action that produced it, environment and versions (runtime, OS, package versions), whether it is new or recurring. Ask once if the frame list or the command is missing. **Redact** secrets, tokens, cookies and personal data as `<REDACTED>` in everything you quote; quote only the lines that carry the signal.
2. **Check the local solution record.** If the project has `.claude/error-solutions/`, normalise the message (step 4) and look for a matching `pattern`; a high-confidence match (same pattern and context) gives the explanation directly, still confirmed against this occurrence.
3. **Classify.**

   | Category | Indicators | Common causes |
   |---|---|---|
   | Syntax | parse error, unexpected token | typo, unbalanced brackets, wrong language mode |
   | Type | TypeError, type mismatch | wrong type, null or undefined access |
   | Reference | ReferenceError, NameError, undefined symbol | undefined name, scope, missing import |
   | Runtime | RuntimeError, panic, unhandled exception | logic error, invalid operation, broken invariant |
   | Network | ECONNREFUSED, timeout, 4xx/5xx | service down, wrong URL, auth, rate limit |
   | Permission | EACCES, PermissionError, 403 | file or directory access, role or scope |
   | Dependency | ModuleNotFound, cannot find module | missing package, version mismatch |
   | Configuration | missing env var, invalid setting | wrong settings, environment drift |
   | Database | connection refused, constraint violation, deadlock | database down, bad query, concurrent writes |
   | Memory | OOM, heap out of memory, exit 137 | leak, large data in memory, limit too low |

   Then add: **severity** (fatal, error, warning, info), **scope** (build-time, runtime, test-time), **origin** (application code, framework, third-party library, system), and **observability**: deterministic (same input, same error), intermittent (timing or concurrency), environmental (only in some environments or configs), load-dependent (only under traffic or resource pressure).
4. **Parse into fields and a signature.**

   ```text
   Error type:       <TypeError / E0502 / SQLSTATE 40P01 / exit 137>
   Message:          <verbatim, redacted>
   Location:         <file:line:column of the origin frame>
   First app frame:  <function @ file:line>
   Value involved:   <the variable or value named in the message>
   Signature:        <message with variable parts as {placeholder}>
   ```

   Normalise values: `Cannot find module 'express'` becomes `Cannot find module '{module}'`; `Connection refused 127.0.0.1:5432` becomes `Connection refused {host}:{port}`.
5. **Read the trace.** Read in the language's direction (JavaScript and JVM: error on top; Python: error at the bottom). Skip runtime and library frames to the **first application frame**: the bug is almost always where application code hands bad input to a library. Follow `Caused by` / `cause` / "During handling of the above exception" chains to the innermost error; async errors often lose context across `await`, so look for the chain. Line numbers refer to the **version that was running**: check the deployed commit and use `git blame -L <start>,<end> <deployed-sha> -- <file>` to find the change that introduced that line. Language specifics: [references/stack-traces.md](references/stack-traces.md).
6. **Match a known pattern** in the ecosystem file:
   [Node, npm, React](references/patterns-node-react.md) · [Python](references/patterns-python.md) · [Go](references/patterns-go.md) · [Rust](references/patterns-rust.md) · [Network and HTTP](references/patterns-network.md) · [Databases](references/patterns-database.md) · [Docker](references/patterns-docker.md) · [Git](references/patterns-git.md).
   For compilers with error codes, the official explainer comes first (`rustc --explain E0502`, the language's error index).
7. **Group error families.** When a log holds many errors, group them by fingerprint (error type + normalised message + first application frame). Several fingerprints that start after the same timestamp or deploy, or cascade from one service to its callers (timeout upstream, then errors downstream), are one family: explain the family once, starting from its earliest member.
8. **Explain, ranked.** Say in plain words what the error means; list the likely causes **ranked**, each with the evidence that would confirm or rule it out; name exactly where to look (file:line, config key, command to run). Keep the three fix horizons separate as **hints**, without editing code: immediate (get unblocked), proper (the real fix), prevention (test, lint rule, setup step). Use **5 Whys** only as far as the evidence goes: each "why" must be supported, otherwise stop and mark the rest as hypotheses.
9. **Optional web search.** Only if no known pattern fits. Sanitise first: strip host names, IPs, file paths, SQL, customer and personal data; search the error category and normalised signature, never the raw message.
10. **Hand off.** If the user wants it fixed, pass to `debug-root-cause`: symptom, signature, first application frame, ranked causes and the command that reproduces it. Do not start editing code from this method.
11. **Optional record.** Only for a non-obvious error that is likely to recur and whose fix was confirmed: copy [templates/error-solution.yaml](templates/error-solution.yaml) to `.claude/error-solutions/<signature-id>.yaml` in the project (ID: `<language>-<category>-<specific>`). Do not record errors whose explanation is the message itself, and never store secrets or payloads in it.

## Exit codes

| Code | Usual meaning |
|---|---|
| 0 | success (not proof the intended work happened) |
| 1 | generic failure; read the program's own output |
| 2 | misuse: bad arguments or options (many CLIs), shell builtin misuse |
| 126 | found but not executable (permissions, wrong format) |
| 127 | command not found (PATH, missing binary, typo) |
| 128+N | killed by signal N |
| 130 | SIGINT (Ctrl+C) |
| 134 | SIGABRT (abort, failed assertion) |
| 137 | SIGKILL; in containers usually the out-of-memory killer |
| 139 | SIGSEGV (segmentation fault in native code) |
| 143 | SIGTERM (asked to stop: orchestrator, deploy, timeout wrapper) |

Tool-specific codes override this table; check the tool's documentation (for example a test runner's "tests failed" versus "no tests found").

## Output format

```text
## Error explanation

Classification: <category> / <severity> / <scope> / origin: <origin> / <observability>
Signature: <normalised message>
Location: <origin file:line>; first application frame: <function @ file:line>

What it means:
<2-4 plain sentences>

Likely causes (ranked):
1. <cause> - confirm with: <check>; evidence so far: <what supports it>
2. <cause> - confirm with: <check>
3. <cause> - confirm with: <check>

Where to look:
- <file:line / config key / command>

Fix hints (no code changed):
- Immediate: <get unblocked>
- Proper: <the real fix>
- Prevention: <test, rule, setup step>

Related errors in the log: <grouped family, or none>
Next: <hand off to debug-root-cause with the above> | <nothing; explanation was enough>
```

## Verification

- Every claim about the cause cites the frame, line, log entry or command output it rests on; anything else is labelled a hypothesis.
- The first application frame was identified, or the reply says why there is none (all frames in a library, minified bundle without source maps, trace truncated).
- No code, configuration or dependency was changed.
- Every quoted line was redacted.
- If a local record was written, it validates as YAML and contains no secrets.

## Pitfalls

- Explaining the top library frame instead of the application frame that called it.
- Treating a wrapped or rethrown error as the cause; the innermost one in the chain is.
- Reading the line number against the checked-out code when a different version was running.
- Presenting one guessed cause as fact. Rank several and say what would confirm each.
- "Fixes" that hide the problem: disabling certificate verification, world-writable permissions, ignoring peer-dependency conflicts, raising a recursion or memory limit, wrapping everything in try/except. Name them as anti-patterns if the user asks.
- Searching the web with the raw message: it leaks host names, paths and data.
- Recording every error: the solution record is for non-obvious, recurring ones only.

## References

- [references/stack-traces.md](references/stack-traces.md): reading direction per language, first application frame, cause chains, line numbers versus the deployed version.
- Pattern tables by ecosystem: [node-react](references/patterns-node-react.md), [python](references/patterns-python.md), [go](references/patterns-go.md), [rust](references/patterns-rust.md), [network](references/patterns-network.md), [database](references/patterns-database.md), [docker](references/patterns-docker.md), [git](references/patterns-git.md).
- [templates/error-solution.yaml](templates/error-solution.yaml): optional local solution record.

## Requirements

None. Web search is optional and only with a sanitised category and signature.
