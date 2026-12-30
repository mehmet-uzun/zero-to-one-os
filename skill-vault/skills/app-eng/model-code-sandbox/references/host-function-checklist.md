# Host function checklist

A host function is a name the sandboxed code can call; the call suspends the sandbox, runs your code on the host with your process authority, and resumes the sandbox with the result. The sandbox can reach nothing you did not hand it, but it cannot make what you handed it safe.

## Surface design

- One verb per business action, narrow arguments: `get_invoice(invoice_id)`, `list_orders(customer_id, limit)`. Not `read_file(path)`, `http_get(url)`, `query(sql)`, `run(cmd)`: those are a filesystem, a network, a database and a shell.
- Expose the tool surface lazily where the runtime supports it (resolve names when first read) so the model pays only for tools it calls; keep small always-needed values as eager inputs.
- Fewer tools beat many: each is a validation and audit obligation.

## Argument validation (host side, always)

| Argument kind | Check |
|---|---|
| Identifier | exact type, regex such as `^[A-Za-z0-9_-]{1,64}$`, existence check, caller authorization for that object |
| Number | type, finite, min and max |
| String | max length, allowed charset, no control characters or null bytes |
| Path | do not accept; use a mount. If unavoidable: resolve against a fixed root, reject `..`, absolute paths, symlinks, null bytes, then verify the resolved path is inside the root |
| URL | do not accept arbitrary URLs; map a key to an allow-listed endpoint; if unavoidable: scheme allow-list, host allow-list, resolve and block private and link-local ranges, no redirects off-list, size and time caps |
| Query text | do not accept; parameterise server-side |
| Collections | max items, validate each item |

Return a clear exception for a violation; the exception type name crosses into the sandbox and the model can retry. Never include host paths, stack traces or secrets in the message.

## Files

- Prefer a mount: the sandbox sees a virtual path, the host path never leaks, `..` and symlink escapes are rejected structurally, and each mount can be read-only, read-write or an in-memory overlay with its own memory cap.
- Grant the smallest directory and the weakest mode. Output goes to a dedicated, empty directory.
- A hand-written `read_file` host function does not get these guarantees.

## Host objects and classes

- Allow-list attributes and methods by name; default is nothing; `all` should still skip underscore names.
- A method that returns another object must fail conversion unless you wrap it with a policy you chose.
- Constructors are a gate that defaults to closed.
- Every allowed method runs your code with host authority: treat each like a host function.

## Side effects and retries

- Make callbacks idempotent or give them an idempotency key. A suspended session restored after a restart re-announces the call that was in flight, and a retry loop in sandboxed code can re-issue a rejected call while time budgets are paused.
- Count round trips per session and abort at a cap.
- For sensitive calls (payment, delete, send), suspend instead of answering automatically: store the pending call, ask a human, resume with the answer. Log each call with name, arguments and result summary.

## Return values

- Return plain data the sandbox can represent: scalars, lists, dicts, tuples. Unsupported values become strings and deep or cyclic values are truncated, so convert explicitly.
- Cap result size before it crosses; a 50 MB return is a memory-limit trip waiting to happen.
- Async host functions need the async runtime driver; blocking work inside one blocks your event loop.

## Review questions

1. What is the worst thing a malicious argument can do here?
2. Who is the effective caller, and is that caller allowed to touch this object?
3. What happens when it is called 1,000 times? Twice with the same arguments?
4. Does the error message reveal anything about the host?
