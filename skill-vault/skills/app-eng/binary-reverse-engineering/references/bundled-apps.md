# Bundled-JS / embedded-source binaries (Bun SEA, Node SEA, Deno compile, pkg, Electron, PyInstaller)

A growing class of "binaries" are not stripped C/C++ at all — they are a runtime VM glued onto a high-level-language bundle. The bundle is plaintext or cheaply decodable inside the binary. Reaching for Ghidra and a debugger here wastes hours decompiling a runtime you don't care about, while the actual logic sits exposed a few megabytes away.

## Workflow

```
[1] Identify the bundler
[2] Locate the embedded bundle
[3] Extract it to disk
[4] Read it like a normal codebase (rg + Read, not Ghidra)
[5] Runtime verification (debug logs, --inspect)
```

Step 3 is the unlock: once plaintext source is on disk, the rest is ordinary codebase exploration.

## [1] Identify the bundler

```bash
strings -n 12 ./target 2>/dev/null | grep -iE 'bun|node_modules|webpack|esbuild|deno|pkg/lib|electron|pyinstaller|nexe|NODE_SEA_FUSE|NODE_SEA_BLOB|tauri|ESZIP_V2|denort' | head -20
```

| Marker | Bundler | Source format |
|---|---|---|
| `@oven/bun-darwin`, `// @bun` | Bun SEA (`bun build --compile`) | plaintext JS, one big bundle |
| `NODE_SEA_BLOB` + `NODE_SEA_FUSE_...:1` | Node SEA | plaintext JS, or V8 code cache / startup snapshot (not plaintext) if those options were used at build time |
| `pkg/lib/bootstrap.js`, `PAYLOAD_POSITION` | pkg (vercel/pkg) | plaintext or v8 cached data |
| `ESZIP_V2`, `denort` | Deno compile | eszip archive, readable with the `eszip` crate |
| `app.asar`, `Squirrel.Mac` | Electron | `app.asar` archive (plaintext JS once extracted) |
| `PyInstaller`, `_MEIPASS` | PyInstaller | compressed `.pyc` bytecode |
| `nexe-` | nexe | plaintext JS appended to the node binary |
| `Tauri`, `tao`, `wry` | Tauri | JS frontend extractable here; Rust core logic is native — use the native-binary workflow for that half |

Only Bun SEA, pkg (without `--public-packages`), nexe and Electron `.asar` are reliably plaintext. Node SEA with a code cache or snapshot, PyInstaller, and Deno eszip need the extra tooling named above — don't assume `strings` finds readable code before checking which one you have.

## [2]+[3] Locate and extract

**Bun SEA / nexe** — JS is a plaintext blob inside the binary:

```bash
LC_ALL=C grep -aob '"use strict"' ./target | head -5
```

```python
# extract_bundled_js.py <target>  →  stdout: the bundle
import sys
data = open(sys.argv[1], 'rb').read()
markers = [b'// @bun', b'"use strict"', b"'use strict'", b'#!/usr/bin/env']
start = -1
for m in markers:
    p = data.find(m)
    if p != -1 and (start == -1 or p < start):
        start = p
if start == -1:
    raise SystemExit("no bundle marker found")
end = data.find(b'\x00' * 1024, start)
if end == -1:
    end = len(data)
sys.stdout.buffer.write(data[start:end])
```

Verify the tail looks like JS (closing braces, not binary garbage) before trusting the extract.

**Node SEA**: confirm with `grep -aob 'NODE_SEA_FUSE_...:1'`, locate the `NODE_SEA_BLOB` section/segment. Plaintext only when the build didn't use a code cache or snapshot; otherwise this needs the Node SEA tooling to decode.

**Deno compile**: locate the `ESZIP_V2` offset, parse with the `eszip` crate or its JS port.

**pkg**: locate via `PAYLOAD_POSITION`, use a `pkg`-aware extractor at that offset.

**Electron**: the `.asar` is usually a sibling file, not embedded:

```bash
npx @electron/asar extract app.asar ./extracted/
```

For a single-file build with the asar embedded, use a Pickle-aware extractor (the `asar` npm package's `extractAll()`) that validates the JSON header before treating a byte match as real — raw 4-byte pattern matching produces false positives.

**PyInstaller**: use the dedicated extractor, not runtime self-extraction (which only catches what runs during the brief `_MEIPASS` extraction window, and executes the binary to get there):

```bash
python3 pyinstxtractor.py ./target     # → ./target_extracted/*.pyc
decompyle3 ./target_extracted/main.pyc # or uncompyle6 for older Python
```

## [4] Read the extracted source

```bash
rg -n "^function |^const \w+ = (function|\(.*\) =>)" extracted-bundle.js | head
rg -n "specific_behavior_you_are_looking_for" extracted-bundle.js
rg -aoP 'var \w+="[^"]+"' extracted-bundle.js | head -50    # resolve minified identifiers
```

Treat it as an obfuscated codebase: minified names (`T`, `R`, `a`) are resolved by tracing assignments, since source maps are almost never shipped for a compiled release.

## [5] Runtime verification

- **Bun**: `./target --inspect` for the inspector, `BUN_CONFIG_VERBOSE_FETCH=curl ./target ...` to print every `fetch()`/HTTP call as a curl command — high-value, Bun-specific evidence with no code reading required.
- **Node SEA / pkg / nexe**: `./target --inspect`, then `chrome://inspect`.
- **Electron**: `./target --inspect=9229 --remote-debugging-port=9223` (main process via the inspector port, renderer via `chrome://inspect`).
- Generic fallback: `APP_DEBUG=1 APP_LOG_LEVEL=debug APP_LOG_FILE=/tmp/trace.log ./target`.
- If the real call needs credentials, hardware, or a paid quota you don't have, a static read plus whatever partial signal you can still gather (a pre-send debug log, a version string, a build-metadata flag) is weaker evidence than a full dynamic run — say so explicitly rather than presenting a static-only read as confirmed.

## Gotchas

- **`strings -n N` drops short tokens** the same way it does for native binaries (see [triage-and-tracing.md](triage-and-tracing.md)); use it only to fingerprint the bundler, read bytes directly for the actual extraction.
- **A cached installer binary can be stale.** If the user reports behavior you don't see in the extracted source, check whether a newer version exists before concluding the source is wrong.
- **Case-insensitive filesystems (APFS, NTFS) silently overwrite.** When saving many minified function bodies to individual files (`cVR`, `CVR`), the second write can clobber the first; prefix filenames to disambiguate, or hash the name.
- **Runtime noise.** A Bun-compiled binary is mostly Bun's own runtime (tens of MB); filter it out when grepping for the app's own logic (`rg -v 'node_modules|@oven/bun|tree-sitter'`).
- **Extracted proprietary source is the vendor's IP.** Use it to understand behavior; never commit it to git or paste it into a public issue. Delete the extracted files at the end of the session.

## Escalate back to native-binary workflow

If extraction reveals the bundle is actually compiled to V8 cached data or bytecode-only mode and decompilation is non-trivial, switch to [triage-and-tracing.md](triage-and-tracing.md) and [ghidra.md](ghidra.md) against the runtime. This bundled-app workflow only helps when the high-level source is recoverable as readable text.

## Cleanup

```bash
ls -ld /tmp/extracted-bundle.js /tmp/asar-extracted /tmp/extract_bundled_js.py   # the exact paths you created
```

Delete only those exact files and directories (`trash <path>` where available), plus the `_MEI*` directory a PyInstaller run created if you executed the binary. Never delete by a broad wildcard, and confirm each path before deleting.
