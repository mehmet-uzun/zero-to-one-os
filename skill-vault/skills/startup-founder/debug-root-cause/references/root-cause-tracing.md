# Root-cause tracing

Bugs often surface deep in the call stack: a command runs in the wrong directory, a file appears in the wrong place, a database opens with the wrong path. The instinct is to fix where the error appears. That treats the symptom.

**Principle:** trace backward through the call chain until you find the original trigger, fix it there, then consider [defense in depth](defense-in-depth.md).

## When to use

- The error happens deep in execution, not at the entry point.
- The stack trace shows a long call chain.
- It is unclear where an invalid value originated.
- You need to find which test or caller triggers the problem.

Decision: if you can trace one level up, keep tracing. Only when the chain is a genuine dead end (no caller information, external input) do you fix at the symptom point, and then you say so in the report.

## The tracing process

1. **Observe the symptom.** `Error: git init failed in <repo>/packages/core`
2. **Find the immediate cause.** Which line directly does this? `execFile('git', ['init'], { cwd: projectDir })`
3. **Ask what called it, with which value.**
   ```
   WorktreeManager.createSessionWorktree(projectDir, sessionId)
     <- Session.initializeWorkspace()
     <- Session.create()
     <- test at Project.create()
   ```
4. **Keep tracing up and record the value at each level.** `projectDir = ''`. An empty `cwd` resolves to the process working directory, which is the source tree.
5. **Find the original trigger.** The test read `context.tempDir` at module load time, before `beforeEach` populated it, so it was still `''`.

Fix at the trigger (here: make `tempDir` a getter that throws if read before setup), not at `git init`.

## Adding stack capture when you cannot trace by reading

Log immediately **before** the dangerous operation, not after it fails, and include the context that distinguishes callers:

```typescript
async function gitInit(directory: string) {
  console.error('[DEBUG-7c1e] git init', {
    directory,
    cwd: process.cwd(),
    nodeEnv: process.env.NODE_ENV,
    stack: new Error().stack,
  });
  await execFileAsync('git', ['init'], { cwd: directory });
}
```

```python
import sys, traceback
print("[DEBUG-7c1e] open db", path, file=sys.stderr)
traceback.print_stack(file=sys.stderr)
```

- In tests write to stderr directly (`console.error`, `sys.stderr`); the project logger may be silenced in test mode.
- Run and filter: `<test command> 2>&1 | grep 'DEBUG-7c1e'`.
- In the captured stacks look for test file names, the line that triggers the call, and the pattern (same test? same parameter?).
- Tag every line with the session's `[DEBUG-xxxx]` prefix so cleanup is one grep.

## Which test causes the pollution?

If something appears during a test run (a stray `.git`, a temp database, a leftover file) and you do not know which test creates it, bisect file by file:

```bash
bash <skill-dir>/scripts/find-polluter.sh .git 'src/**/*.test.ts' npx vitest run {}
bash <skill-dir>/scripts/find-polluter.sh tmp/app.db 'tests/**/test_*.py' python3 -m pytest -q {}
```

`<skill-dir>` is the absolute path of the folder that holds this skill's `SKILL.md` (the parent of this `references/` folder). Run the commands from the project root.

It runs the project's own single-file test command once per file and stops at the first file after which the path exists (exit 1). If nothing is found file by file but the path appears in a full run, the cause is an interaction between files: test order or shared state. Hand that to the `test-reliability` method.

## Worked example (generic)

Symptom: a `.git` directory is created inside `packages/core/` (the source tree) during tests.

Trace chain:
1. `git init` runs in the process working directory because `cwd` is empty.
2. The worktree manager was called with an empty project directory.
3. `Session.create()` passed the empty string through.
4. The test read `context.tempDir` before `beforeEach`.
5. The setup helper returns `{ tempDir: '' }` until setup runs.

Root cause: a top-level read of a value that is only initialised in a hook.
Fix: the getter throws when read before setup.
Defense in depth added afterwards: the entry point validates the directory, the manager rejects empty input, an environment guard refuses `git init` outside the temp directory during tests, and a tagged stack log precedes `git init`.

## Rules

- Never fix only where the error appears when you can trace further.
- Record the value at every level you trace; the report cites the chain.
- Stop at the first level where the value is created or chosen; that is the source.
