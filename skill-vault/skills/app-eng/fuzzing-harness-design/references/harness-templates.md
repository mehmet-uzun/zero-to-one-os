# Harness templates

Replace `parse_message` with the target. Each harness takes bytes, calls the target, and lets real bugs surface.

## C/C++ with libFuzzer

```cpp
#include <cstdint>
#include <cstddef>
#include "parser.h"

extern "C" int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
  if (size < 4 || size > 1 << 16) return 0;      // cheap rejects and a length cap
  parse_message(data, size);                       // no try/catch, no return-value ignoring tricks
  return 0;
}
```

Build and run:

```
clang++ -g -O1 -fsanitize=fuzzer,address,undefined harness.cpp parser.cpp -o fuzz_parser
mkdir -p corpus && ./fuzz_parser corpus/ seeds/ -dict=format.dict -max_len=65536 -timeout=5 -rss_limit_mb=2048 -max_total_time=300
./fuzz_parser crash-<hash>                        # reproduce
./fuzz_parser -minimize_crash=1 -runs=10000 crash-<hash>
./fuzz_parser -merge=1 corpus_min/ corpus/        # minimize corpus
```

Structured input from bytes: `FuzzedDataProvider` (`#include <fuzzer/FuzzedDataProvider.h>`) with `ConsumeIntegral`, `ConsumeBytes`, `ConsumeRemainingBytesAsString`.

Dictionary file format (`format.dict`): one token per line, `kw1="GET"`, `magic="\x89PNG"`.

Round-trip invariant: `auto out = encode(decode(data)); if (decode(out) != decode(data)) __builtin_trap();`

## Rust with cargo-fuzz

```rust
#![no_main]
use libfuzzer_sys::fuzz_target;
fuzz_target!(|data: &[u8]| {
    let _ = mycrate::parse_message(data);   // returning Err is fine; panics and UB are the findings
});
```

`cargo install cargo-fuzz`, `cargo fuzz init`, `cargo fuzz run parse_message -- -max_total_time=300`, `cargo fuzz tmin parse_message <crash file>`. For structure: derive `arbitrary::Arbitrary` and take the typed value in the closure.

## Go (native)

```go
func FuzzParse(f *testing.F) {
    f.Add([]byte("seed"))                      // seeds from real samples
    f.Fuzz(func(t *testing.T, data []byte) {
        msg, err := ParseMessage(data)
        if err != nil { return }                // documented rejection only
        if out := Encode(msg); !bytes.Equal(Normalize(out), Normalize(data)) { t.Fatal("round trip") }
    })
}
```

`go test -fuzz=FuzzParse -fuzztime=5m`; failing inputs are saved under `testdata/fuzz/` and replay as ordinary tests.

## Python (Atheris or Hypothesis)

```python
import atheris, sys
with atheris.instrument_imports():
    import mypkg

def one(data: bytes):
    fdp = atheris.FuzzedDataProvider(data)
    mypkg.parse(fdp.ConsumeUnicodeNoSurrogates(256))   # catch only the library's documented ParseError

atheris.Setup(sys.argv, one); atheris.Fuzz()
```

Hypothesis alternative for in-process invariants: `@given(st.binary(max_size=4096))` on a round-trip test; it shrinks failures itself.

## Checklist before a long run

- Length cap, per-input timeout, memory limit, bounded total time.
- Sanitizers on, symbolized stack traces on.
- Seeds from real valid samples, a dictionary, a coverage look after five minutes.
- Crash directory and corpus directory are separate and the crash directory is not wiped by cleanup.
