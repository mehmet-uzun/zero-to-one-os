# Language server table and per-language notes

Command, arguments and extension map live in `scripts/lsp_servers.json` (the single source for `detect_lsp.py`, `verify_lsp.py` and the generated config). Install commands change; confirm against the server's own documentation before running one. Every install runs a package manager and downloads code: show the command and wait for the user's yes.

| Language | Server (command) | Install | Needs |
|---|---|---|---|
| TypeScript, JavaScript | `typescript-language-server --stdio` | `npm install -g typescript-language-server typescript` | Node; the `typescript` package must be present too |
| Python | `basedpyright-langserver --stdio` | `uv tool install basedpyright` or `pip install basedpyright` | Python |
| Python lint and format | `ruff server` (companion) | `uv tool install ruff` | runs alongside a type server, never instead of one |
| Go | `gopls` | `go install golang.org/x/tools/gopls@latest` | Go toolchain, `$(go env GOPATH)/bin` on PATH |
| Rust | `rust-analyzer` | `rustup component add rust-analyzer rust-src` | rustup |
| C, C++ | `clangd --background-index --clang-tidy` | Homebrew `llvm` (keg-only, add bin to PATH) or `apt install clangd` | `compile_commands.json` |
| Java | `jdtls` | Homebrew `jdtls` or a release archive | JDK 17+ |
| Kotlin | `kotlin-lsp` | release archive of the JetBrains server (pre-release) | JDK |
| C# | `csharp-ls` | `dotnet tool install -g csharp-ls` | .NET SDK, `~/.dotnet/tools` on PATH |
| Swift | `sourcekit-lsp` | ships with Xcode or a swift.org toolchain | `Package.swift` or `compile_commands.json` |
| Ruby | `rubocop --lsp` | `gem install rubocop` | the binary that runs is `rubocop`, not `ruby-lsp` |
| PHP | `intelephense --stdio` | `npm install -g intelephense` | Node |
| Dart | `dart language-server --lsp` | included in the Dart or Flutter SDK | SDK on PATH |
| Elixir | `elixir-ls` | Homebrew `elixir-ls` or a release build | Erlang/OTP and Elixir matching the project |
| Zig | `zls` | Homebrew `zls` or a matching release | same version as `zig` |
| Lua | `lua-language-server` | Homebrew `lua-language-server` or a release | none |
| Shell | `bash-language-server start` | `npm install -g bash-language-server` | `shellcheck` for real diagnostics |
| YAML | `yaml-language-server --stdio` | `npm install -g yaml-language-server` | Node |
| Terraform | `terraform-ls serve` | Homebrew `hashicorp/tap/terraform-ls` or a release | `terraform` on PATH; `terraform init` per module |
| Haskell | `haskell-language-server-wrapper --lsp` | `ghcup install hls` | GHC plus cabal or stack matching HLS |
| Julia | `julia --startup-file=no --history-file=no -e "using LanguageServer; runserver()"` | install Julia with juliaup, then add the `LanguageServer` package to a shared `@lsp` environment | `JULIA_PROJECT=@lsp` in `env` |

## Alternatives and companions

- TypeScript: `deno lsp` for Deno projects, `biome lsp-proxy --stdio`, `vscode-eslint-language-server --stdio` (from `vscode-langservers-extracted`), `oxlint --lsp`, `vue-language-server --stdio`, `svelteserver --stdio`, `astro-ls --stdio`. Pick one server per extension; running two on the same extension can produce duplicate diagnostics.
- Python: `pyright-langserver --stdio` (upstream checker), `ty server` (fast, pre-1.0). Choose one type checker; add `ruff` beside it.
- Ruby: the standalone `ruby-lsp` gem (command `ruby-lsp`) gives richer navigation; `solargraph stdio` is older.
- PHP: `phpactor language-server` has no Node dependency. Elixir: `lexical`, `nextls --stdio`. C#: Razor and Blazor use `roslyn-language-server --stdio` (v5.8.0+, `dotnet tool install -g roslyn-language-server --prerelease`).
- Kotlin: the older community `kotlin-language-server`. Haskell: standalone `hlint` for lint only.

## Initialization options worth knowing

Put these under `initializationOptions` (or `settings`) in the server entry, only when the default misbehaves.

| Server | When | Example |
|---|---|---|
| gopls | enable staticcheck | `{"staticcheck": true}` |
| rust-analyzer | run clippy on save | `{"check": {"command": "clippy"}}` |
| yaml-language-server | map files to schemas | `{"yaml": {"schemas": {"./schemas/app.schema.json": "config/*.yaml"}, "validate": true}}` |
| lua-language-server | Neovim or other runtime globals | `{"Lua": {"runtime": {"version": "LuaJIT"}, "diagnostics": {"globals": ["vim"]}}}` |
| intelephense | pin the PHP version | `{"intelephense": {"environment": {"phpVersion": "8.2.0"}}}` |
| terraform-ls | validate on save | `{"experimentalFeatures": {"validateOnSave": true}}` |

Python type-check strictness belongs in `pyrightconfig.json` or `[tool.basedpyright]`, not in the LSP entry. clangd reads flags from a project `.clangd` file. Do not put licence keys or tokens in a committed config; use an environment variable.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `command not found` right after install | binary dir not on PATH (`~/.local/bin` for uv tools, `~/go/bin`, `~/.cargo/bin`, `~/.dotnet/tools`, npm global bin); fix PATH, restart the shell and the session |
| Server starts, no diagnostics | project root not detected: open the directory that holds `go.mod`, `Cargo.toml`, `package.json`, `pom.xml` and so on; shell diagnostics need `shellcheck` |
| Spurious errors in C or C++ | missing or stale `compile_commands.json`: CMake `cmake -B build -DCMAKE_EXPORT_COMPILE_COMMANDS=ON`, others `bear -- make`; regenerate after build changes |
| Missing imports in Python | the server does not see the project virtual environment: set `venvPath` and `venv` in `pyrightconfig.json` or start from an activated environment |
| "Could not find tsserver" | the `typescript` package is absent: install it globally or in the project |
| Java or Kotlin exits at once | no JDK: install JDK 17+ and set `JAVA_HOME` through `env` |
| Slow or silent first start | jdtls, elixir-ls, haskell-language-server and the Julia server index or compile on first open; wait, do not kill them |
| zls crashes or misparses | zls and zig versions differ: install the zls build for your exact Zig |
| Terraform completion empty | run `terraform init` in the module so provider schemas exist |
| Swift or Objective-C unresolved | add `Package.swift` or a compilation database; on macOS check `xcode-select -p` |
