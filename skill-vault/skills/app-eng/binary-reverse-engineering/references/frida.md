# Frida — hook a live process and see real values at runtime

https://frida.re

Frida injects a JavaScript engine into a running process so you can intercept function calls, read arguments, and observe return values without touching the binary on disk. Where Ghidra's static read shows what a function does, Frida shows what it does right now with real input. Use Frida only against your own processes or ones you are authorized to test.

## Install

```bash
pip install frida-tools
frida --version
```

On macOS, attaching to another user's process needs root. SIP-protected system binaries (`/usr/bin/*`, `/usr/sbin/*`) are off-limits. On Linux, attaching may need `ptrace` permission (root, or `kernel.yama.ptrace_scope=0`).

## Target discovery

```bash
frida-ps                  # local processes
frida-ps -U               # USB-connected device
frida-ps | grep -i target
```

## `frida-trace` — zero-code entry point

Auto-generates JS handler stubs for every matched function:

```bash
frida-trace -p <pid> -i "recv*"
frida-trace -f ./target -i "open"     # spawn + trace from start
```

Generated handlers land in `__handlers__/`:

```js
{
  onEnter(log, args, state) {
    log(`open("${args[0].readUtf8String()}")`);
  },
  onLeave(log, retval, state) {
    log(`  => ${retval}`);
  }
}
```

Edit, save, it hot-reloads. Fastest path from "what does this receive?" to a concrete answer.

## Writing your own agent

```js
// Find a function by exported symbol, or by offset in a stripped binary (offset from Ghidra)
const openPtr = Module.getExportByName(null, "open");
const funcPtr = Module.getBaseAddress("target").add(0x1a3c);

Interceptor.attach(openPtr, {
  onEnter(args) {
    send({ event: "open", path: args[0].readUtf8String() });
  },
  onLeave(retval) {
    send({ event: "open_ret", fd: retval.toInt32() });
  }
});
```

Reading memory: `args[0].readUtf8String()`, `args[0].readCString()`, `args[1].readByteArray(len)`.

A host script loads the agent and receives its messages:

```python
import frida, sys
with open("agent.js") as f:
    agent_source = f.read()

def on_message(message, data):
    if message["type"] == "send":
        print(f"[*] {message['payload']}")
    else:
        print(f"[!] {message}")

session = frida.attach(int(sys.argv[1]))
script = session.create_script(agent_source)
script.on("message", on_message)
script.load()
try:
    sys.stdin.read()
except KeyboardInterrupt:
    session.detach()
```

## Output-budget discipline

Hooking a hot function (`malloc`, `read`) floods your context with thousands of lines. Aggregate in the agent instead of printing every call:

```js
let callCount = 0;
Interceptor.attach(mallocPtr, {
  onEnter() {
    callCount++;
    if (callCount % 1000 === 0) send({ event: "malloc_summary", total_calls: callCount });
  }
});
```

Or filter by argument value or caller module, or batch and send on a timer.

## Gotchas

- **Attach vs spawn.** `frida -p <pid>` attaches to an already-running process; to catch early initialization, spawn with `frida -f ./target` (Frida pauses it at startup, resume with `%resume` or `device.resume(pid)`).
- **Stripped binaries have no symbol names.** `Module.getExportByName` returns null for internal functions; find the offset in Ghidra first and compute the address at runtime: `Module.getBaseAddress("target").add(0x4a20)`.
- **A crashing target kills your session.** Script a respawn loop if you expect crashes.
- **Thread safety**: `onEnter`/`onLeave` fire on multiple threads; keep shared state to simple counters.

## Scope note

`Interceptor.replace` can force a function to always return a fixed value. That capability exists for legitimate debugging (stubbing out a flaky dependency while isolating a different bug in your own process), but using it to defeat a license, paywall or security check in someone else's software is outside this skill. Note in your journal whenever you use `replace`, including why, since a forgotten override in a long-running target causes confusing behavior later.

## Cleanup

```bash
kill <pid>              # only a process you spawned with -f, by its recorded pid
ls -d __handlers__ agent.js host.py   # the exact scratch paths you created in this session
```

Delete only those paths (`trash <path>` where available).
