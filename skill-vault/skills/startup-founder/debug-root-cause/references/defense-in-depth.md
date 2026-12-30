# Defense in depth after the root-cause fix

When a bug was caused by invalid data, one validation at the fixed spot feels sufficient. It can still be bypassed by another code path, a later refactor, or a mock. Optional hardening after the root cause is fixed and proven: validate at every layer the data passes through, so the bug becomes structurally impossible.

Apply it when the bad value could reach the dangerous operation by more than one path, or when the consequence is destructive (writing outside a sandbox, deleting, corrupting data). Keep it proportional: this is not a licence for a refactor, and each layer is a small, separate change.

## The four layers

### 1. Entry-point validation
Reject obviously invalid input at the API or module boundary.

```typescript
function createProject(name: string, workingDirectory: string) {
  if (!workingDirectory || workingDirectory.trim() === '') {
    throw new Error('workingDirectory cannot be empty');
  }
  if (!existsSync(workingDirectory)) {
    throw new Error(`workingDirectory does not exist: ${workingDirectory}`);
  }
  if (!statSync(workingDirectory).isDirectory()) {
    throw new Error(`workingDirectory is not a directory: ${workingDirectory}`);
  }
  // ... proceed
}
```

### 2. Business-logic validation
Check that the data makes sense for this specific operation.

```typescript
function initializeWorkspace(projectDir: string, sessionId: string) {
  if (!projectDir) throw new Error('projectDir required for workspace initialization');
  // ... proceed
}
```

### 3. Environment guards
Refuse dangerous operations in contexts where they must never happen.

```typescript
async function gitInit(directory: string) {
  if (process.env.NODE_ENV === 'test') {
    const target = normalize(resolve(directory));
    const tmp = normalize(resolve(tmpdir()));
    if (!target.startsWith(tmp)) {
      throw new Error(`Refusing git init outside temp dir during tests: ${directory}`);
    }
  }
  // ... proceed
}
```

### 4. Debug instrumentation (kept, not temporary)
Capture context for forensics at the dangerous operation, at debug level, through the project logger. Unlike `[DEBUG-xxxx]` probes this stays in the code, so it must not log secrets or personal data.

```typescript
logger.debug('about to git init', { directory, cwd: process.cwd(), stack: new Error().stack });
```

## Applying the pattern

1. Trace the data flow: where does the bad value originate, where is it used? (See [root-cause-tracing.md](root-cause-tracing.md).)
2. List every checkpoint the data passes through.
3. Add a check at each relevant layer: entry, business logic, environment, instrumentation.
4. Test each layer: bypass layer 1 (call the inner function directly, or through a mock) and verify layer 2 still catches it.

## Why more than one layer

In practice each layer catches cases the others miss: other code paths bypass entry validation, mocks bypass business checks, platform differences need environment guards, and instrumentation reveals structural misuse later. One check says "we fixed the bug"; layered checks say "this bug cannot recur".
