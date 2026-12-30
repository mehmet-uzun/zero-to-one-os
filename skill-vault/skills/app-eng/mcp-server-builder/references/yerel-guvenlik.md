# Local MCP security

A local server (stdio process or bundle) has no platform sandbox. There is no permissions block, no filesystem scoping and no network allowlist enforced by the platform: the process runs with the user's full privileges and can read any file the user can, spawn any process and reach any network endpoint.

A model drives it. Tool inputs are therefore untrusted, even though they come from a model the user trusts: a prompt-injected web page can make the model call `delete_file` with a path you did not intend. Your handlers are the only defense.

## Path traversal

The most common bug in local servers. If you join a user path to a root, resolve and check containment.

```typescript
import { resolve, relative, isAbsolute } from "node:path";

function safeJoin(root: string, userPath: string): string {
  const full = resolve(root, userPath);
  const rel = relative(root, full);
  if (rel.startsWith("..") || isAbsolute(rel)) {
    throw new Error(`Path escapes root: ${userPath}`);
  }
  return full;
}
```
`resolve` normalizes `..` segments; `relative` tells you whether the result left the root. Do not rely on `String.includes("..")`: it misses encoded and symlink-based escapes. When symlinks matter, resolve the real path (`realpath`) of both root and target before comparing.

Python:
```python
from pathlib import Path

def safe_join(root: Path, user_path: str) -> Path:
    full = (root / user_path).resolve()
    if not full.is_relative_to(root.resolve()):
        raise ValueError(f"Path escapes root: {user_path}")
    return full
```

## Roots: ask the host, do not hardcode

Before reading a root from an environment variable, check whether the client supports `roots/list`, the spec-native way to get user-approved workspace directories.

```typescript
let allowedRoots: string[] = [];
server.server.oninitialized = async () => {
  const caps = server.getClientCapabilities();
  if (caps?.roots) {
    const { roots } = await server.server.listRoots();
    allowedRoots = roots.map((r) => new URL(r.uri).pathname);
  } else {
    allowedRoots = [process.env.ROOT_DIR ?? process.cwd()];
  }
};
```
```python
async def my_tool(ctx: Context) -> str:
    try:
        roots = await ctx.list_roots()
        allowed = [urlparse(r.uri).path for r in roots]
    except Exception:
        allowed = [os.environ.get("ROOT_DIR", os.getcwd())]
```
Use roots when available, fall back to config, and validate every path against the allowed set either way.

## Command injection

When you spawn processes, never pass user input through a shell.
```typescript
// catastrophic: exec(`git log ${branch}`);
execFile("git", ["log", branch]);          // array arguments, no shell
```
```python
subprocess.run(["git", "log", branch], check=True, capture_output=True, timeout=10)  # no shell=True
```
When wrapping a CLI, build the whole argv as an array and allowlist each flag if flags are accepted at all. Reject values that start with `-` where a positional is expected.

## Read-only by default

Split read and write into separate tools. A read-only tool cannot be turned into data loss no matter what the model is tricked into passing.
```
list_files    safe to call freely
read_file     safe to call freely
write_file    separate tool, separate scrutiny
delete_file   consider not shipping it at all
```
Mark every read tool `readOnlyHint: true` and every delete or overwrite tool `destructiveHint: true`; hosts use them for permission UI. If you ship write or delete, require explicit confirmation per call via elicitation or a confirmation widget.

Database pattern: open the database read-only (`mode=ro`), accept only `SELECT`, wrap the query in an outer `LIMIT`, validate table names with a strict identifier regex. See `templates/readonly_sqlite_server.py`.

## Resource limits

The model will ask to read a 4 GB log. Cap everything.
```typescript
const MAX_BYTES = 1_000_000;
const buf = await readFile(path);
if (buf.length > MAX_BYTES) {
  return { content: [{ type: "text",
    text: `File is ${buf.length} bytes, too large. Showing first ${MAX_BYTES}:\n\n` +
          buf.subarray(0, MAX_BYTES).toString("utf8") }] };
}
```
Better: stat first and refuse to read past the cap. Apply the same to directory listings (entry count), search results (matches), and anything else unbounded. Add timeouts to spawned processes and network calls.

## Secrets

- Configuration secrets: mark sensitive in the packaging config so the host stores them in the OS keychain and delivers them as environment variables. Do not log them, do not include them in tool results.
- Never store secrets in plaintext files. If keychain delivery is not enough, use `keytar` (Node) or `keyring` (Python).
- Tool results flow into the chat transcript: anything you return is visible to the user and any exported log. Redact before returning.

## Local HTTP servers

Bind `127.0.0.1`, not `0.0.0.0`. Enable the SDK's DNS-rebinding protection and validate the `Origin` header on every request. A server without authentication is only ever stdio or loopback. In a container, mount a single directory read-only.

## Checklist before shipping

- [ ] Every path parameter goes through a containment check
- [ ] No shell execution; argument arrays only
- [ ] Write and delete tools split from read tools; read-only and destructive annotations set
- [ ] Size caps on file reads, listing lengths, search results; timeouts on processes
- [ ] Secrets never logged or returned
- [ ] Tested with adversarial inputs: parent-directory traversal path, shell metacharacters, an oversized file, an empty string, an absurd limit
