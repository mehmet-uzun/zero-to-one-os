# Path confinement: structural, not a string check

`resolve()` plus a prefix test (the snippet in the main skill) is the minimum. It is a check-then-use pair: between the check and the open, a symlink or directory can be swapped, and a plain string prefix confuses `/data` with `/database`. Use it only where nobody else can write inside the root; use the structural form below when the root holds attacker-influenced files (uploads, extracted archives, sandbox output, shared hosts).

## Structural confinement

Open the root directory once and run every operation relative to that handle, so `..`, symlinks and mid-operation swaps cannot reach outside it.

| Stack | Primitive |
|---|---|
| Go 1.24+ | `os.OpenRoot(dir)` then `root.Open`, `root.Create`, `root.Stat` |
| Rust | `cap_std::fs::Dir::open_ambient_dir`, then operate on the `Dir` |
| Linux, C or via bindings | `openat2` with `RESOLVE_BENEATH`, or `openat` on a directory fd with `O_NOFOLLOW` per component |
| Python (POSIX) | `os.open(root, os.O_DIRECTORY)` once, then `os.open(name, flags, dir_fd=root_fd)` per component, rejecting symlinks with `O_NOFOLLOW` |
| Node | no handle-relative API in the standard library; reject symlinks with `lstat` per component and keep the root outside any attacker-writable path, or run the work in a process that only sees the mount |

Canonicalizing the root and comparing prefixes is not equivalent: do not "fix" a refused symlink by comparing against the root's host path, because that restores the check-then-use gap.

## Rules that go with it

1. Normalize `.` and `..` textually in the virtual namespace before touching the filesystem; reject null bytes, any segment containing a backslash or starting with a drive prefix (`C:`), over-long paths and an excessive component count (64 is generous).
2. Compare whole path components, never string prefixes.
3. Do not follow absolute symlink targets, even when they point back inside the root (inside and outside are indistinguishable from a handle). Relative links that stay inside may be followed; rewrite absolute links as relative before exposing a tree.
4. Allow only regular files: refuse FIFOs, sockets and device nodes (a read can block forever on a peer the caller controls). Decide from the opened handle, not from an earlier `stat`.
5. Return virtual paths to the caller, never host paths.
6. Refuse a rename that crosses mounts or leaves the root; never allow renaming or removing the root itself.
7. Cap bytes written per operation or session and memory used by reads; do not trust file size metadata, read incrementally up to the cap.

## Mount modes and overlaps

| Mode | Reads | Writes |
|---|---|---|
| read-only | host directory | refused |
| read-write | host directory | written to the host |
| overlay | fall through to the host | kept in memory, discarded at the end of the run |

Prefer read-only or overlay for untrusted code. Never register overlapping roots (same directory, nested, or the same virtual path twice): the mode is chosen by the virtual path, so a read-only subdirectory under a read-write parent is still writable through the parent. Expose different modes by mounting disjoint directories.

Files that untrusted code writes into a read-write mount are untrusted input. Do not execute or import them: a writable directory on the interpreter's module path lets the next host import run attacker code (a planted `json.py`). Use read-write only for a directory that holds no code or configuration and is not on any execution path.

## Verification

- `../`, `a/../../x`, `%2e%2e/`, `\..\`, an absolute path, an embedded null byte and a Windows drive prefix are all refused.
- A symlink inside the root that points outside is refused; replacing a directory with a symlink after opening does not redirect later reads.
- A FIFO placed in the root does not hang the read.
- Two overlapping mounts fail at registration.
