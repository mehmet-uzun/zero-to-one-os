# Bundler: Vite

Pitfalls that ship bugs or secrets. Check the Vite major version: Rollup-based versions use `build.rollupOptions`, Rolldown-based versions use `build.rolldownOptions`; the default minifier also changed between majors.

## Security

- **The `VITE_` prefix is not a security boundary.** Every `VITE_*` variable is inlined into the client bundle at build time; minification and disabled source maps do not hide it. Only public values (API base URL, public keys, feature flags) get the prefix. Secrets stay server-side behind an endpoint.
- **`loadEnv(mode, root, '')` loads every variable**, including server secrets, and makes them available to `define`. Pass an explicit prefix list: `loadEnv(mode, process.cwd(), ['VITE_'])`.
- **Never set `envPrefix: ''`**: it exposes the whole environment to client code.
- **Production source maps leak source.** Keep `build.sourcemap: false` unless you upload maps to an error tracker and do not deploy them (`'hidden'` plus removal from the deploy artifact).
- `.gitignore`: `.env.local`, `.env.*.local`, `dist/`, `node_modules/.vite`.
- The same rule applies to other frameworks' public prefixes (`NEXT_PUBLIC_`, `NUXT_PUBLIC_`, `PUBLIC_`).

## Correctness

- **`vite build` transpiles but does not type-check.** Type errors ship silently unless CI runs `tsc --noEmit` (or `vue-tsc`) or the project uses a checker plugin.
- **Dev is not build.** Dev serves native ESM with on-demand transforms; build bundles. CommonJS dependencies can behave differently. Verify with `vite build && vite preview` before deploying.
- **`vite preview` is a smoke test, not a production server.** Deploy `dist/` to a static host or a proper server image.
- **Stale chunks after deploy.** New builds have new chunk hashes; open tabs request old filenames that no longer exist. Keep the previous build's `assets/` online for a deployment window and catch dynamic-import failures in the router to force one reload.
- Application code is ESM: `import`, not `require()`.
- Clear `node_modules/.vite` after switching branches or patching dependencies; a stale pre-bundle cache causes phantom errors.

## Performance

- Avoid barrel files in your own code (`@/utils` re-exporting everything); import the file directly. This is the most common dev-server slowdown.
- Explicit import extensions (`./Component.tsx`) skip filesystem probing in large codebases.
- `server.warmup.clientFiles` pre-transforms hot entry files.
- Slow dev server: `vite --profile`, interact, press `p` + Enter, open the `.cpuprofile` and find the slow plugin hooks.
- Vendor splitting with a small object form of `manualChunks` (`{ 'react-vendor': ['react', 'react-dom'] }`). Do not split every package into its own chunk; hundreds of tiny files are slower.
- Do not ship the legacy-browser plugin by default (large bundle increase); enable it only when real analytics show the need.
- Bundle reports: a visualizer plugin run occasionally, or measure with `web-performance-budget`.

## Config habits

- `defineConfig` for types; use `vite-tsconfig-paths` instead of re-declaring `tsconfig` paths as aliases.
- `optimizeDeps.include` for CommonJS dependencies with interop errors; excluded packages must be valid ESM.
- `server.proxy` for API calls in dev (`changeOrigin: true` for virtual-hosted backends, `ws: true` for WebSockets).
- Containers: `server.host: true` (bind all interfaces) and `server.hmr.clientPort` behind a reverse proxy. Monorepos: `server.fs.allow: ['..']` to serve workspace packages.
- Custom plugins: start inline, name them uniquely, use `enforce`/`apply`; virtual modules use the `\0` prefix in `resolveId`. `import.meta.hot.data` is mutated, never reassigned.

## Library mode

- Types are not emitted: add a declaration step (`tsc --emitDeclarationOnly` or a dts plugin).
- Externalize every peer dependency (`react`, `react-dom`, `react/jsx-runtime`), or consumers get duplicate runtimes.

## SSR externals

Most apps should use a meta-framework instead of raw `middlewareMode`. When a dependency breaks in SSR: `ssr.noExternal` for ESM-only packages that must be bundled, `ssr.external` for native packages that must stay `require`d.
