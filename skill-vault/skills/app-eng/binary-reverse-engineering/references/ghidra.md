# Ghidra — decompile binaries into readable C

https://github.com/NationalSecurityAgency/ghidra

Ghidra's defining feature is a decompiler that turns machine code into readable C. For a binary you don't have source for, this is the right starting point, not `strings` and not staring at hex.

## Install

```bash
# macOS
brew install --cask ghidra
# or download the release zip and run ./ghidraRun

# Linux: download the release, requires JDK 21+
./ghidraRun
java -version   # must be 21+
```

## First-time workflow

1. `ghidraRun`.
2. File → New Project → Non-Shared → name it something you can find again, and record the path so you can remove it later if it's disposable.
3. File → Import File → pick the target; accept default format detection.
4. Double-click the imported binary. Say yes to "Analyze?" and accept defaults for the first pass — seconds for a small binary, tens of minutes for a large one.
5. Once analysis completes you're in the CodeBrowser view: **Listing** (middle, disassembly) and **Decompiler** (right, reconstructed C) are the two panels you use most.

## Finding the right function fast

- **Symbol Tree → Functions**: stripped binaries show `FUN_00401234`; unstripped show real names.
- **Symbol Tree → Imports**: which library functions does it call — a fast way to see "does this call `system()`, `strcpy`, a specific HTTP client function?"
- **Search → For Strings**, then right-click a string → References → Show References to Address: jumps to the code that references an error message you saw at runtime. This is how you find the function that produced a specific observed string.
- **Search → Memory**: hex or text search for known magic bytes or constants.
- **Right-click a function → References → Find References to**: walk the call graph backward from an interesting function.

## Making the decompiler output readable

1. **Rename variables**: click a variable in the Decompiler → `L` → type a better name; propagates everywhere.
2. **Set types**: click a variable typed `undefined4` or `void *` → `Ctrl+L` → set a real type. For struct pointers, File → Parse C Source to load a header, then assign the struct type.
3. **Retype function signatures**: click the function name → `F` → set return and argument types; propagates through callers.

Doing these three on the 3-5 most relevant functions makes the output near-source-readable.

## Patterns for specific bug types

- **Overflow**: look for `LEA`/`CMP` on sizes in the Listing, and `memcpy`/`strcpy`/`sprintf` with a non-constant size, or arithmetic on a length without a bounds check in the Decompiler.
- **Missing check**: from the handler entry (found via Strings or Imports), does the function return early or branch to an error path when a flag is unset? If that branch is absent, that's the defect.
- **Hardcoded values**: Search → For Strings, filter for `http:`, `https:`, `/etc/`, `bearer `.
- **Plugin/dispatch loading**: Imports → `dlopen`, `LoadLibrary`, `dlsym`, `GetProcAddress`; the strings referenced near those calls are often plugin names.

## Scripting (headless Ghidra)

```bash
$GHIDRA_INSTALL_DIR/support/analyzeHeadless <project-dir> <project-name> \
  -import <binary> -postScript <script.py-or-script.java>
```

Useful for repeating the same analysis across many binaries: dumping function signatures to JSON, finding calls to a specific function with constant arguments, auto-renaming `FUN_xxx` by heuristic.

## Bookmarks and comments as your journal

Right-click an address → Set Bookmark → tag Note, with a description. Right-click → Comments → Set EOL Comment for inline notes in the decompiler. If you keep the project after the session, these become durable documentation.

## Gotchas

- Large binaries need more Java heap: edit `support/launch.properties`, bump `VMARGS=-Xmx8G` (default is often 2G).
- Save often; autosave is not instant.
- The decompiler times out on very complex functions and prints a warning comment; raise the timeout in Edit → Tool Options → Decompiler.
- Signed-vs-unsigned decompilation is frequently wrong; retype manually when integer behavior matters.

## When Ghidra is not the right tool

You have the source (read it instead); you only need linked libraries (`ldd`/`otool -L`/`readelf -d` is faster); you only need strings (`strings` is faster). Ghidra earns its cost when you need to read the logic of a binary you don't have source for.

## Cleanup

```bash
ls ~/ghidra-projects/ 2>/dev/null   # confirm the exact path before removing
```

Delete only the project directory you created for this session (`trash ~/ghidra-projects/<your-project-name>` where available), never the parent directory.

If you kept the project intentionally, say so in your final report instead of deleting it.
