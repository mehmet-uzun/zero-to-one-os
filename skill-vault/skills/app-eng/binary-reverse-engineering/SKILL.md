---
name: binary-reverse-engineering
description: "Inspect or diagnose an artifact with no source: native binary, bundled JS/Electron/Python app, model file (GGUF/safetensors), APK, game pack, GPU code object. Target router, static-first evidence ladder with gates, clean-room rebuild. Kaynağı olmayan ikili, tersine mühendislik, artefakt inceleme."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Binary and artifact reverse engineering

Make sense of a shipped artifact you cannot read as source: find out what it does,
why it crashes or misbehaves, what exactly is inside it, or how a feature works so
you can rebuild it in your own project. "Binary" here is broad: a stripped native
executable, a bundled JS/Electron/Python app, a model file, an archive, a game
pack, a GPU code object, a database or a capture. Use this only on artifacts you
own, are authorized to test, or that are offered for legitimate interoperability
or security research. It does not cover producing exploits, bypassing licensing,
DRM, anti-cheat or authentication, or attacking systems you do not control.

## When to use

- A stripped or third-party binary crashes, misbehaves, or does something
  undocumented, and no trustworthy source is available.
- You need to know what is inside a shipped artifact: a model file's format and
  dtypes, an archive's or app bundle's members, a GPU code object's kernels, an
  app's embedded build metadata.
- An app is a "binary" only on the surface: it is a Bun/Node SEA, Deno compile,
  `pkg`, nexe, Electron or PyInstaller bundle, and the real logic is the embedded
  JS or Python.
- You want to understand how a feature in an app you own or are authorized to
  inspect works, then build a similar feature cleanly in your own project.
- You need to confirm what a running process actually calls or receives, with no
  access to its source.

## When not to use

- Source is available and trustworthy: debug it directly with `debug-root-cause`,
  and `interactive-debugger` for breakpoints in your own code.
- The question is only "what does this error mean": `error-explain`.
- Reverse engineering a live site's undocumented JSON API into a browserless
  client: use the sibling method
  [site-api-reverse-engineering](../../scraping-veri/site-api-reverse-engineering/SKILL.md).
  This method handles the site's own downloaded bundle (Electron, JS); that method
  handles its live network API.
- Writing an exploit, bypassing licensing, DRM, anti-cheat or authentication, or
  testing a system you do not own or lack written authorization for: out of scope.
  `authorized-dynamic-testing` covers authorized penetration testing with its own
  consent and scoping process.
- Routing all machine traffic through a proxy, or trusting a new CA system-wide:
  only inside your own test environment with your own tooling, never delegated to
  this method.

## Steps

### 1. Identify the target type first

Run the router before anything else. It reads only a bounded window of the file,
so it is safe on a huge target and never runs it:

```bash
python3 scripts/target_detect.py ./target --json
```

It classifies by magic bytes and structure and prints the recommended ladder for
that type. Map the result through [references/target-router.md](references/target-router.md),
which holds the full magic table and per-type ladders. The branches:

- **Bundled high-level app** (Bun/Node SEA, Deno, pkg, nexe, Electron, PyInstaller
  markers, or an ASAR): the source is usually plaintext or cheaply recoverable.
  Go to [references/bundled-apps.md](references/bundled-apps.md); do not open a
  decompiler on the runtime VM. `scripts/asar_list.py app.asar` lists Electron
  ASAR entries without extracting.
- **Model file, GPU code object, or game-engine container** (GGUF, safetensors,
  CUDA/HIP, Godot PCK, IL2CPP): read the header, never the payload. Go to
  [references/model-and-package-artifacts.md](references/model-and-package-artifacts.md).
  `scripts/model_header.py model.gguf` reads GGUF and safetensors headers
  (metadata, tensor count, dtypes) without loading weights.
- **Archive, SQLite, capture** (ZIP/APK/IPA, SQLite db, HAR, pcap): list and read
  with free tools per the router's ladders. A HAR capture of a live API is better
  handled by the sibling site-api method.
- **Genuine native binary** (ELF, Mach-O, PE, small, no bundler markers):
  continue with the native ladder below.

### 2. Native binary ladder: static first, dynamic gated

```
[1] Triage        identity, architecture, security posture, is it stripped   (static)
[2] Static reads  imports, linked libs, strings, one decompiled function     (static)
--- gate: did static evidence answer the question? If yes, stop. ---
[3] Dynamic trace what syscalls/library calls it makes with real input        (gated, runs it)
[4] Dynamic confirm a breakpoint or hook to confirm the static hypothesis     (gated, runs it)
[5] Lock the repro a scripted input that reliably reproduces the symptom
[6] Fix or report
```

Steps 1 and 2 take minutes and are read-only; do them before opening a decompiler,
because triage tells you which function to focus on. Full commands:

- [references/triage-and-tracing.md](references/triage-and-tracing.md): the
  5-minute fingerprint, `strace`/`ltrace`/`lldb`, Mach-O inspection, the
  `strings -n N` truncation trap, sanitizer rebuilds.
- [references/ghidra.md](references/ghidra.md): install, first-time workflow,
  finding the right function fast, making the decompiler output readable.
- [references/frida.md](references/frida.md): hook a live process and read real
  argument and return values; `frida-trace` for a zero-code start.

Before any dynamic step, pass the gates in step 3 below.

### 3. Record findings with the evidence contract

State every finding as a record, not an assertion: `claim`, `evidence` (an offset,
symbol, `file:line`, decompiler address, HAR request id, log line), `method`
(static read, trace, breakpoint, header parse), `confidence` (observed / derived /
inferred), and `limits`. A static read is the weakest tier; confirm it dynamically
before treating it as a root cause. Declarations are `derived`, not measured.
Absence is "not observed", never "does not exist". Redact any secret in the
record. Full contract and the static-to-dynamic gates (authorization, isolation,
scope, reversibility) are in
[references/evidence-and-cleanroom.md](references/evidence-and-cleanroom.md). A
dynamic step runs the target with your rights; clear those gates first.

### 4. Lock the repro (for a diagnosis)

Once you have a hypothesis and a concrete input that reproduces the symptom, write
a small script that sends that exact input and asserts the output, so the repro
survives beyond your terminal:

```python
import subprocess
p = subprocess.run(["./target", "<trigger-args>"], input=b"<trigger-stdin>",
                   capture_output=True, timeout=5)
assert b"expected-output-when-fixed" in p.stdout, p.stdout
```

Treat it as the regression test: it must fail before the fix and pass after.

### 5. Fix, report, or rebuild

For a **diagnosis**, in order of preference:

1. **Source available** (your own code, or a vendored dependency you can patch
   upstream): fix at the source, rebuild, standard `debug-root-cause` path.
2. **No source, tiny fix, your own build artifact:** a one- or two-byte patch at
   a file offset. Record the original bytes before writing, so it is reversible.
3. **No source, third-party binary:** write a report, not a patch: triage summary,
   the decompilation of the relevant function, the repro script, the root-cause
   hypothesis, and a suggested fix in pseudocode. Send it upstream.

To **rebuild a feature in your own project**, follow the clean-room procedure in
[references/evidence-and-cleanroom.md](references/evidence-and-cleanroom.md): write
a behavior specification from the evidence, stop reading the target's code,
implement independently against the specification, and verify against behavior.
Never copy decompiled code, extracted source, or proprietary assets into your
project, commits, or prompts. Never patch, wrap or bypass a third party's
licensing, signing or security checks, regardless of how small the change.

### Optional tool provider

Static and dynamic analysis engines can be driven through an optional MCP server
(`plugins/mcp/servers/rea.md`): static inspection modes first, runtime capture off
unless the task asks for it and the step-3 gates are met. It is optional; the
OS-native tools and the scripts here answer most questions without it.

## Verification

- The target type was identified before any heavy tool ran, and the triage summary
  (type, architecture, security posture, relevant strings or header facts) is
  recorded with evidence quoted, not asserted from memory.
- Every finding carries its evidence location, method, confidence and limits. Any
  static-analysis claim treated as a root cause was cross-checked dynamically (a
  breakpoint, a hook, or a log line); code reading alone is the weakest tier.
- A dynamic step that ran the target did so only after the authorization and
  isolation gates were met, and what it did was recorded.
- The repro script, if any, actually ran and its output is quoted.
- A rebuild, if any, was written from a behavior specification; no decompiled or
  extracted source was copied in. The specification and its evidence are recorded.
- Every scratch artifact (decompiler project, extracted bundle, hook script, trace
  output, core dump) is deleted at the end of the session, or kept only with an
  explicit note of where and why.
- A binary patch, if any, is reversible: the original bytes were recorded first.

## Pitfalls

- Opening a decompiler on a bundled JS/Python app or a model file: you decompile
  the runtime VM or stare at weights instead of reading the real logic a few
  megabytes away. Always run the router first.
- Trusting `strings -n 8` output as extracted source: it silently drops short
  tokens between non-printable bytes. Use it only to fingerprint; read bytes
  directly for real extraction.
- Treating a static read ("this function looks like it does X") as proven without
  a dynamic check, or treating a header declaration as a measurement of behavior.
- Running an untrusted or third-party target on your normal machine or account.
  A dynamic step belongs in a sandbox or throwaway VM, on an authorized target.
- Loading a model with its framework to inspect it: a pickled checkpoint can
  execute code. Read the header statically instead.
- Leaving a decompiler project, an extracted proprietary bundle, or a hook script
  behind; extracted third-party source is the vendor's IP and must never be
  committed or pasted into a public issue.
- Reaching for exploit-style tooling when the task is understanding a crash; a
  debugger and a repro script answer almost every "why does this do X" question.

## Requirements

`file`, `strings`, and platform-native tools (`otool`/`codesign` on macOS,
`readelf`/`ldd` on Linux) ship with the OS. The scripts here
(`target_detect.py`, `model_header.py`, `asar_list.py`) are Python 3 standard
library, read-only, with `--help` and `--json`. `lldb` ships with the Xcode
command line tools; `gdb` on Linux. Optional and only on authorized targets:
Ghidra (free, JDK 21+) for decompilation, Frida (`pip install frida-tools`) for
live hooking, `cuobjdump`/`clang-offload-bundler` (free vendor and LLVM tools)
for GPU code objects, a JADX plus JDK for APK classes. All optional beyond the
OS-native tools and the stdlib scripts; use the smallest tool that answers the
question.
