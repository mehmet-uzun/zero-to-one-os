# Triage and dynamic tracing

## [1] Triage — 5-minute fingerprint

```bash
file ./target                           # Mach-O/ELF/PE, 32/64-bit, dynamically linked, stripped?
readelf -h ./target                     # Linux: entry point, arch, type
lipo -info ./target 2>/dev/null         # macOS: universal binary?

strings -n 8 ./target | head -100
strings -n 8 ./target | grep -iE '(http|/api/|error|debug|version)'

nm -D ./target 2>/dev/null              # dynamic symbols (Linux)
readelf -d ./target                     # NEEDED libs (Linux)
ldd ./target 2>/dev/null                # resolved library paths (Linux)
checksec --file=./target                # NX, PIE, RELRO, canary (if installed)

nm ./target 2>/dev/null | head          # empty → stripped; full → not stripped
```

### `strings -n N` silently drops short content

`strings` prints only runs of printable characters of length **≥ N**. With `-n 8`, a short token like `${x}` sandwiched between non-printable bytes is dropped silently, and nothing warns you. A real example: a template literal `<INSTRUCTIONS>\n${x}\n</INSTRUCTIONS>` came out as `<INSTRUCTIONS>\n</INSTRUCTIONS>` — the `${x}` vanished without a trace, and a reader would conclude the template was empty.

Use `strings` only for fingerprinting. For any extraction whose correctness matters, read bytes directly:

```bash
LC_ALL=C grep -aoc 'NEEDLE' ./target        # count occurrences
LC_ALL=C grep -aob 'NEEDLE' ./target | head # byte offsets

python3 -c "
data = open('./target','rb').read()
pos = data.find(b'NEEDLE')
print(repr(data[max(0,pos-100):pos+200]))
"
```

### Sanitizer rebuild for a crashing C/C++ binary

If the source is available and the binary can be rebuilt, reproduce the crash with sanitizers before inferring the fault from machine code:

```bash
CFLAGS='-g -O1 -fsanitize=address,undefined' CXXFLAGS='-g -O1 -fsanitize=address,undefined' make clean all
./target
```

AddressSanitizer catches out-of-bounds access and use-after-free; UndefinedBehaviorSanitizer reports undefined operations, both with the exact allocation/free or operation stack. For a binary that cannot be rebuilt, continue with the triage and debugger workflow below.

Record a short triage summary before moving on:

```markdown
## Binary triage
- Type: <ELF 64-bit, dynamically linked, stripped>
- Arch: <x86_64 | arm64>
- Libs: <...>
- Security: <NX, PIE, partial RELRO, no canary>
- Interesting strings: <short list>
- First hypothesis surface: <which function/area looks relevant>
```

## [2] Dynamic tracing — what does it actually call?

Cheap, run before Ghidra.

### Linux: strace + ltrace

```bash
strace -f -o trace.out ./target arg1 arg2
strace -f -e trace=network ./target
strace -f -e trace=file ./target
ltrace -f -o ltrace.out ./target
```

### macOS

`dtruss`/`dtrace` are blocked by System Integrity Protection on anything in `/usr`, `/bin`, `/System`, Apple-signed binaries and notarized vendor binaries — it will appear to run but produce zero events. That is SIP working as designed, not a bug; don't try to disable SIP for this. Use Mach-O metadata inspection and `lldb` instead, which need no special privilege:

```bash
file ./target
lipo -info ./target
otool -h ./target                  # Mach header
otool -l ./target | head -100      # load commands, dylibs, segments
otool -L ./target                  # linked dylibs with versions
otool -tv ./target | head -200     # quick disassembly
nm -u ./target                     # undefined references = imports
nm -gU ./target                    # external defined = exports
codesign -dv --entitlements :- ./target 2>&1   # signature + entitlements
```

**Interactive debugging on macOS: use `lldb`, not `gdb`.** GDB needs a self-signed certificate and is unreliable on arm64; `lldb` ships with Xcode command line tools and needs no setup.

```bash
lldb ./target
(lldb) settings set target.run-args arg1 arg2
(lldb) breakpoint set --name function_name
(lldb) breakpoint set --address 0x1000034c0
(lldb) breakpoint set --regex '.*decode.*'
(lldb) run
(lldb) bt                                          # backtrace
(lldb) frame variable                              # locals
(lldb) register read
(lldb) memory read --size 8 --format x --count 16 $sp
(lldb) disassemble --frame
(lldb) image lookup -a 0x1000034c0                 # module + symbol for an address
(lldb) process attach --pid 12345
```

### Data watchpoints — catch the corruption, not just the crash

When a value is already wrong by the time execution reaches the crash, watch the address for writes and stop at the instruction that corrupts it:

```text
(lldb) watchpoint set expression -- <addr>
(gdb)  watch *(<type> *)<addr>
(gdb)  rwatch *(<type> *)<addr>     # break on read, if a read is the first symptom
```

Narrow to a suspect object first — hardware watchpoint slots are limited.

### App-level debug logging (always works, ignores SIP)

When a debugger cannot attach, maximize the app's own logging instead:

```bash
APP_DEBUG=1 APP_LOG_LEVEL=debug APP_LOG_FILE=/tmp/trace.log ./target
OS_ACTIVITY_MODE=debug ./target                   # macOS os_log subsystem
log stream --predicate 'process == "target"' --level debug
```

### What to look for

| Observation | Hypothesis |
|---|---|
| `open("/etc/secret-config", ...)` | reads unexpected config |
| `connect(... host:443)` | phones home or depends on an external service |
| `getenv("FOO")` returning null | expected env var not set |
| repeated `poll`/`epoll_wait` with no progress | stuck on I/O |
| `SIGSEGV` caught by a signal handler | custom crash recovery, often hiding the real bug |
| `dlopen("libfoo.so")` | dynamic plugin loading; check the plugin path |

## Silent-failure patterns in native binaries

| Pattern | Why it's silent |
|---|---|
| Ignored return codes (`read`, `write`, `malloc`) | continues with garbage data, no check |
| Signal handler swallows `SIGSEGV` | crash becomes "something didn't work", no log |
| `errno`/`GetLastError` never read | error happened, nobody asked |
| Assertion compiled out of a release build | precondition violations silently corrupt state |
| Dangling pointer read after free | looks like valid data until it doesn't |

## Cleanup

```bash
ls -l ./core ./core.* trace.out ltrace.out 2>/dev/null   # confirm they are yours and from this session
```

Delete only the exact core dump and trace files you listed (`trash <path>` where available); core dumps may also land in another directory, so check the system's core pattern before assuming none exist.

Stop only the debugger process you started, using its recorded PID, not a name pattern that could match an unrelated process.
