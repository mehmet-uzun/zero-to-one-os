# C++ asynchronous networking with Boost.Asio or standalone Asio

Write async networking code that compiles on the toolchain the user actually has. Asio's API changed shape three times (classic `io_service`, then `io_context`, then C++20 coroutines) and most examples online come from the first era, so the style is chosen from the installed versions, never from memory of the newest release.

## Detect (before writing any code)

Find the Boost (or standalone Asio) version and the C++ standard in use:

```bash
grep -nE "CMAKE_CXX_STANDARD|find_package\(Boost|cxx_std_" CMakeLists.txt cmake/*.cmake 2>/dev/null
grep -rn "BOOST_LIB_VERSION\|define ASIO_VERSION" /usr/include/boost/version.hpp /usr/include/asio/version.hpp 2>/dev/null
dpkg -l 'libboost*-dev' 2>/dev/null | tail -n +6; brew info boost 2>/dev/null | head -3
cat conanfile.txt conanfile.py vcpkg.json 2>/dev/null | grep -i -E "boost|asio"
```

If none of these answer it, ask. Then pick the style:

| Boost | C++ standard | Style |
|---|---|---|
| 1.77 or later | C++20 | Coroutines: `awaitable<T>`, `co_await`, `co_spawn` (preferred) |
| 1.74 or later | C++11 to 17 | Completion handlers (callbacks): the portable baseline |
| 1.80 or later | C++11 to 17 | Stackful `asio::spawn` with `yield_context` (links Boost.Coroutine, not header-only) |
| 1.62 to 1.65 | C++11 | Classic `io_service`, `strand.wrap`, `expires_from_now` |

`io_context`, `make_strand`, `bind_executor`, `steady_timer`, `signal_set`, `async_read` / `async_write` / `async_read_until`, buffers and `resolver` are library features shared by the coroutine and callback styles; only the suspension mechanism differs.

## Version floors (compile-verified)

| Feature | Needs |
|---|---|
| `experimental/awaitable_operators.hpp` (`||`, `&&` on awaitables) | Boost 1.77 / Asio 1.20 |
| `as_tuple` completion token | Boost 1.79 / Asio 1.21 |
| `co_composed` custom composed operations | Boost 1.85 / Asio 1.30 |
| Three-argument `asio::spawn(ex, fn, token)` | Boost 1.80 |
| `any_io_executor`, `strand<any_io_executor>` | Boost 1.74 (below: legacy `io_context::strand`) |
| `io_context`, `make_strand`, `expires_after` | Boost 1.66 (below: classic `io_service`) |

Distribution floors that bite: Debian 12 ships Boost 1.74 (the awaitable operators header does not exist), Ubuntu 20.04 ships 1.71 (no `any_io_executor`), Debian 9 ships 1.62. Chrono literals (`250ms`) are C++14; a real C++11 build writes `std::chrono::milliseconds(250)`.

## Idioms and lifetime rules

- **Buffers do not own memory.** `asio::buffer()` is a view; the storage must outlive the operation. Coroutine locals survive across `co_await` in the same frame; in callback style the data must be a member, not a local.
- **Connections outlive their handlers.** Derive from `std::enable_shared_from_this` and capture `self` in every handler and every `co_spawn` (read loop, write loop, timers).
- **Frame with composed operations.** Length prefix then body with `async_read` (fills the buffer exactly) or `async_read_until` for delimiters; never `async_read_some` for framing, it returns short reads.
- **Wrap `as_tuple`:** always `as_tuple(use_awaitable)`; bare `as_tuple` resolves against the operation's default token and compiles in some contexts only.
- **Accepting onto a strand** (`acceptor.async_accept(make_strand(ex), use_awaitable)`) needs an explicit completion token, and the resulting socket is `basic_stream_socket<tcp, strand<...>>`, not `tcp::socket`: take it by value or with `auto`.
- The acceptor sets `reuse_address` before `bind` and `listen`.
- Support both Boost and standalone with a namespace shim:

  ```cpp
  #ifdef USE_STANDALONE_ASIO
    #include <asio.hpp>
    namespace net = asio;
    using error_code = asio::error_code;
  #else
    #include <boost/asio.hpp>
    namespace net = boost::asio;
    using error_code = boost::system::error_code;
  #endif
  using tcp = net::ip::tcp;
  ```

## Concurrency

- Implicit strand: a single thread running `io_context::run()`, or one half-duplex chain per connection.
- Explicit strand required when several threads run the context, when a socket is read and written concurrently, or when several chains touch shared state. Every async operation on a shared object runs on the same strand.
- **A strand does not serialise writes.** It serialises handler execution, not whole composed operations; two `async_write` calls in flight on one strand still interleave bytes on the wire. Full duplex needs a per-connection strand **and** an outbound queue with an in-flight flag:

  ```cpp
  class connection : public std::enable_shared_from_this<connection> {
      tcp::socket socket_;                       // bound to its own strand
      std::deque<std::string> outbox_;
      bool writing_ = false;
  public:
      explicit connection(tcp::socket s) : socket_(std::move(s)) {}

      // Call only from the connection's strand; elsewhere: net::dispatch(socket_.get_executor(), ...).
      void send(std::string frame) {
          outbox_.push_back(std::move(frame));
          if (!writing_) {
              writing_ = true;                   // set before spawning: a second send() must not start another loop
              net::co_spawn(socket_.get_executor(),
                            [self = shared_from_this()] { return self->write_loop(); }, net::detached);
          }
      }
  private:
      net::awaitable<void> write_loop() {
          while (!outbox_.empty()) {
              co_await net::async_write(socket_, net::buffer(outbox_.front()), net::use_awaitable);
              outbox_.pop_front();               // pop only after the write completed
          }
          writing_ = false;
      }
  };
  ```

  Set the in-flight flag in `send()`, before spawning. Whether `co_spawn` starts the coroutine inline or posts it depends on the Asio version; if the flag is only set inside `write_loop`, two `send()` calls in a row can start two loops and interleave frames.

- Never block inside a completion handler or coroutine running on the I/O context; hand blocking work to a thread pool.
- A detached side coroutine (ticker, heartbeat) does not stop by itself: re-check a flag each iteration and `co_return`, or spawn it with a `cancellation_signal` and emit on shutdown.
- SSL streams: every `ssl::stream` operation goes through the strand.

## Errors

- Coroutines throw `system_error` by default; for expected conditions destructure `auto [ec, n] = co_await op(..., net::as_tuple(net::use_awaitable));` or use `redirect_error(ec)`.
- Callbacks check `ec` on every completion; never ignore it.
- Re-arming a timer completes the pending wait with `operation_aborted`: in an idle-timeout loop that means "keep waiting", not failure. Distinguish `operation_aborted` and `eof` from real errors.
- Shutdown closes the acceptor, cancels timers and drains sessions; forgetting `io.run()` means no handler ever runs.

## Testing

- Build every configuration you claim to support; most mistakes in this area are compile-time and version-dependent.
- Loopback integration tests: start the server on port 0, connect real clients, exercise partial frames, half-open sockets and idle timeouts.
- Run the tests under AddressSanitizer (dangling buffers, lifetime bugs) and, in a separate build, ThreadSanitizer (missing strands).

## Anti-patterns

| Mistake | Fix |
|---|---|
| Buffer from a local that goes out of scope during the operation | Coroutine local or member storage |
| Concurrent socket access without a strand | Strand, or one coroutine chain |
| Assuming the strand prevents interleaved writes | Write queue plus in-flight flag |
| `async_read_some` for framing | `async_read` / `async_read_until` |
| `use_awaitable` everywhere | Default `deferred` unless using `||` / `&&` |
| No `reuse_address` on the acceptor | Set it before bind |
| Blocking inside a handler | Thread pool |
| Accepted strand socket bound to `tcp::socket&` | By value or `auto` |
| Linking `Boost::system` on 1.74+ | `Boost::headers` plus `BOOST_ERROR_CODE_HEADER_ONLY` in one place |
| Coroutine code for a Boost that predates it | Detect first |

## Build notes

- GCC needs `-fcoroutines` for the C++20 style: `target_compile_options(app PRIVATE $<$<CXX_COMPILER_ID:GNU>:-fcoroutines>)`.
- Header-only Boost (1.74+): link `Boost::headers` and define `BOOST_ERROR_CODE_HEADER_ONLY` in exactly one place (CMake). Only classic Boost below 1.66 needs `Boost::system` linked; stackful `spawn` needs `Boost::coroutine`.

## Closing chain

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug
cmake --build build -j
ctest --test-dir build --output-on-failure
cmake -S . -B build-asan -DCMAKE_CXX_FLAGS="-fsanitize=address,undefined -fno-omit-frame-pointer" && cmake --build build-asan -j && ctest --test-dir build-asan --output-on-failure
```

Do not call it done until it compiles against the target Boost or Asio version; the version floors above are only real once built. Official documentation: https://www.boost.org/doc/libs/latest/doc/html/boost_asio.html and https://think-async.com/Asio/.
