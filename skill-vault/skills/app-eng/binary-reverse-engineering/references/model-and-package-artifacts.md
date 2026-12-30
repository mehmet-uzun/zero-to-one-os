# Model, GPU, and game-engine artifact inspection

A large class of shipped files are neither native code nor a bundled app: model
weights, GPU code objects, and game-engine containers. The question is usually
"what exactly is in this payload, and which build produced it", answered by
parsing a header or directory, never by running anything. Read headers only; a
weights file or a game pack is gigabytes, and the facts you want sit in a small
prefix. Keep every finding in the evidence contract
([evidence-and-cleanroom.md](evidence-and-cleanroom.md)): header facts are
`derived` from declarations, not measured from behavior.

## Model files: GGUF and safetensors

`scripts/model_header.py <path> --json` reads the header and never the weights:

- **GGUF** (llama.cpp and friends): magic, version (v2/v3), declared tensor
  count, metadata key/value count, a few headline keys (architecture, name,
  quantization), whether a chat template is present, and a histogram of tensor
  dtypes (F32, F16, Q4_K, Q6_K, BF16, MXFP4, and so on). The tensor directory is
  parsed for dtypes; the aligned weight region after it is never read.
- **safetensors**: the 8-byte little-endian header length, the JSON header's
  `__metadata__`, the tensor count and a dtype histogram (F16, BF16, F8_E4M3,
  and so on). Data ranges are declared in the header; no tensor bytes are read.

What the header establishes: the quantization and format, roughly which model
family and size, and whether two files share a header. What it does not: the
effective parameter count (shared weights are not deduplicated), runtime
behavior, or that the weights match the header. A header digest is not a
commitment to the weights; hash the whole file only when you need full-file
identity and can afford to stream every byte.

Do not load a model with its framework to inspect it. Loading a pickled or
code-bearing model format can execute code; the static header read avoids that
entirely. PyTorch pickle and ZIP checkpoints are out of scope here; convert them
to safetensors with a trusted workflow first, then read the header.

## GPU code objects: CUDA, HIP, PTX

These carry compiled kernels for a GPU target. Static inspection answers which
targets and kernels are present, using free vendor and LLVM tools:

- **CUDA fatbinary** (magic `0xba55ed50`, or in a `.nv_fatbin` ELF section):
  `cuobjdump --list-elf` and `--list-ptx` enumerate the embedded CUBIN and PTX
  entries and their `sm_` targets; `cuobjdump --dump-ptx` emits the PTX text.
  PTX is a virtual ISA (parameter declarations, virtual registers), not device
  SASS; `nvdisasm` disassembles a CUBIN to SASS when you need the real machine
  code. Each entry declares a base architecture such as `sm_90` or `sm_100a`.
- **HIP / AMDGPU offload bundle** (`__CLANG_OFFLOAD_BUNDLE__` or `CCOB`):
  `clang-offload-bundler --list` enumerates the bundled targets;
  `llvm-objdump` or `roc-obj` reads the AMDGPU code object. AMDGPU v3+ metadata
  lives in MessagePack notes (argument counts, SGPR/VGPR counts, segment sizes).
- **Standalone PTX text**: already human-readable; read the `.visible .entry`
  declarations for kernel names and parameters.

Compressed fatbin entries (LZ4, Zstd) declare their codec in the entry flags;
decompress with the matching tool before reading the inner payload. Report the
target and kernel declarations as `derived`; they do not establish that a kernel
ran or how the host launched it.

## Game-engine containers

- **Unity IL2CPP** `global-metadata.dat` (magic `0xFAB11BAF`): statically decode
  assembly images, type and method names, and string literals (supported format
  versions 24, 27, 29, 31, 39). Names map to code addresses in the companion
  `GameAssembly` / `libil2cpp` native image, which follows the native ladder in
  [triage-and-tracing.md](triage-and-tracing.md). An unrecognized magic may mean
  the file is encrypted; report that, do not guess.
- **Godot PCK** (`GDPC` at the start, or as an end-of-file trailer for an
  embedded pack): read the archive directory statically (formats 2, 3, 4) for
  the file inventory, and extract the assets you are entitled to inspect.
  Encrypted directories have unknown contents; say so. No GDScript decompilation
  or game execution is part of this.
- **Flutter**: the Dart AOT snapshot hash and per-ABI library digests identify
  the Dart SDK build by pure parsing of the APK; that build identity is what
  makes an SDK-specific snapshot parser applicable afterward.

## Binary provenance metadata (Go, Rust, PE, ELF)

These need no decompiler, only a static read of an embedded section:

- **Go**: `go version -m <file>` prints the embedded compiler version, module
  path, dependency versions and build settings. A missing record is not proof a
  binary is not Go.
- **Rust**: a `cargo-auditable` build embeds a `.dep-v0` section listing crate
  names, versions and the dependency graph. Absence of the section means the
  metadata was not embedded, not that there are no dependencies.
- **PE Authenticode**: the certificate table carries the signer's PKCS#7 and
  X.509 identity. It is identity, not a verified trust chain.
- **ELF notes**: `PT_NOTE` / `SHT_NOTE` owners, the GNU build-id and ABI tag.

## Where a new owner would not help

All of the above are "inspect an artifact you have no source for", the same
purpose as the rest of this method. They live here, under one owner, rather than
in a separate method, so one target router covers every artifact type and there
is no trigger overlap to resolve. A finding here feeds the clean-room rebuild
procedure the same way a decompiled function does: write the behavior
specification from these facts, then implement independently.
