# Library performance gate: type-check cost and published bundle size

For a library or SDK (not an app), page metrics do not apply. Two numbers regress silently and can be gated in CI: the TypeScript compiler cost of using the library's types, and the minified size of what a consumer bundles. Pattern taken from a web framework's performance CI.

## 1. Type-check cost on a generated worst-case fixture

1. Generate a large fixture that exercises the types the way a heavy consumer would (for example an app with 200 routes or 200 chained calls). Generate it with a small script into an untracked folder so the repo stays small; keep the count fixed so runs are comparable.
2. Compile only the fixture with the compiler's extended diagnostics (`tsc --noEmit --extendedDiagnostics -p <fixture-tsconfig>`, with the project's pinned compiler version) and keep the lines that matter: Instantiations, Types, Check time, Memory used. Instantiation and type counts are stable across machines; time and memory are noisy, so take the median of 3 or more runs.
3. Convert the lines to JSON metrics (key, name, value, unit) with a script that does not use a shell. Parse each `Name: value` line on the first colon only and split the unit from the number.
4. Label the result with the compiler version or implementation (the stable compiler and a native preview give different numbers).

## 2. Bundle size of the entry point

1. Build the library, then bundle and minify the built entry with a pinned bundler (`format: esm`, a fixed target such as es2022) into a temporary file, and read its size in bytes. Also record gzip size if consumers receive compressed assets.
2. Emit bytes and KB as metrics, delete the temporary file in a `finally` block.
3. Fail the gate when the build fails. Do not log the error and exit 0, or a broken build looks like "no regression".

## 3. Compare pull request against the base branch

Run both measurements on the base branch and on the pull request, with the same tool versions and runner, and store the JSON metrics side by side. Report absolute and percent change per metric; fail on a bundle growth beyond the agreed budget (for example more than 5 percent and 10 KB) or an instantiation count growth beyond a set percent. Treat time and memory deltas under the run-to-run spread as noise.

## Pitfalls

- Fixture too small to stress the types, or changed between base and pull request runs.
- Comparing numbers from different compiler versions or machines.
- Unpinned bundler and compiler: a version bump looks like a library regression.
- Measuring the source folder instead of the built, published entry.
