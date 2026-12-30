# Codemods with ast-grep

Use a codemod when one structural change must be applied at many sites (rename a call, replace an API, remove a cast). Use `rg` when the target is text (strings, comments, file names, alternation). Use the language server or compiler for semantic questions (types, scope, data flow); ast-grep knows none of these.

Requirements: `ast-grep` (binary `ast-grep` or `sg`), optional. Install: `brew install ast-grep`, `npm install -g @ast-grep/cli`, `cargo install ast-grep --locked`, or `pip install ast-grep-cli`. Without it, fall back to `rg` for search and bounded manual edits, and say so. On Linux prefer the `ast-grep` name: `sg` collides with a util-linux command.

## Helper
`python3 scripts/ast_grep_helper.py <command>` (path relative to the skill folder):

| Command | Does |
|---|---|
| `validate 'PATTERN' --lang ts` | offline check for regex misuse and incomplete nodes, exit 2 on problems |
| `search 'PATTERN' --lang ts src/` | list matches with file:line:col and the count of files |
| `replace 'PATTERN' 'REWRITE' --lang ts src/` | dry-run preview, no file written |
| `replace ... --apply` | writes changes (second pass) |
| `scan -r rule.yml src/` / `-U` | run a YAML rule / apply its fixes |
| `doctor` | binary and version |

Exit codes: 0 ok, 2 pattern hint failure, 3 binary missing, 4 ast-grep failed, 5 timeout.

## Procedure
1. `validate` the pattern and the rewrite.
2. `search`: confirm the matches are exactly the sites you intend; narrow with `--globs '!**/*.test.ts'` if needed.
3. `replace` without `--apply`: read the preview, report the number of files affected (blast radius).
4. Apply, then `git diff --stat`, then type check and run tests. A codemod diff is one commit by itself.
5. If the dry-run shows a wrong match, refine the pattern and go back to step 2; never apply a rewrite that was not previewed.
6. Reused or CI-enforced rules go into a YAML rule file and run with `scan` (schema and recipes in [ast-grep-rules.md](ast-grep-rules.md)).

Direct CLI idioms, single-quote patterns so the shell does not expand `$VAR`:
```bash
sg run -p 'console.log($MSG)' --lang ts src/
sg run -p 'console.log($MSG)' -r 'logger.info($MSG)' --lang ts --json=compact src/   # preview
sg run -p 'console.log($MSG)' -r 'logger.info($MSG)' --lang ts --update-all src/     # apply
sg run -p '<pattern>' --lang ts --debug-query=ast --stdin <<< '<sample code>'          # why 0 matches
```

## Pattern rules
- A pattern is code in the target language that must parse as a complete node. `$VAR` matches one node, `$$$` zero or more nodes, `$$$ARGS` captures that list. Names are uppercase letters, digits, underscore. Same name twice means identical text.
- It is not regex: no `\w`, `.*`, `[a-z]`, `a|b`. For alternation run two searches or use a YAML rule with `any:`.
- Incomplete nodes fail: use `function $NAME($$$) { $$$ }`, `def $FN($$$)` (no trailing colon), `func $NAME($$$) { $$$ }`, `fn $NAME($$$) -> $RET { $$$ }`.
- `foo($$$A)` also matches `foo()`; use `foo($X, $$$REST)` for at least one argument.
- `--update-all` is silently ignored when `--json` is set. Preview and apply are two separate invocations (the helper does this).
- `--lang` is required with `--stdin`; use `tsx` for JSX files.
- In YAML rules, `inside` and `has` check only direct neighbors unless `stopBy: end`; `regex` alone is slow, pair it with `kind`.

## 0 matches though the code is there
1. `validate` the pattern.
2. Check `--lang` (`ts` does not parse JSX).
3. `--debug-query=ast` on the pattern: an `ERROR` node means it is malformed.
4. Look at the real node kinds: `sg run -p '$_' --lang <l> --debug-query=cst file | head -40`.

## Recipes (patterns, then rewrite)
TypeScript and JavaScript:
- `console.log($$$A)` -> `logger.info($$$A)` (call rename)
- `$E as any` -> `$E` (strip casts, then fix the type errors that surface properly)
- `const $V = require($M)` -> `import $V from $M`
- `oldName($$$A)` -> `newName($$$A)` (call site rename; declarations and imports separately)
- Find only: `try { $$$B } catch ($E) { }` (empty catch), `new $CLASS($$$ARGS)`, `import { $$$N } from '$MOD'`

Python:
- `print($$$A)` -> `logger.info($$$A)`
- `Optional[$T]` -> `$T | None`
- Find only: `def $FN($$$PARAMS)`, `class $C($$$BASES)`, `with $CTX as $V: $$$BODY`

Go: `fmt.Println($$$A)` -> `log.Println($$$A)`. Rust: find `$E.unwrap()` and `$E.expect($M)`; rewriting unwrap to `?` needs a Result context, review each. C: `malloc($N * sizeof($T))` -> `calloc($N, sizeof($T))`.

YAML rule example (reusable lint with fix):
```yaml
id: no-as-any
language: TypeScript
severity: error
message: "`as any` defeats type safety."
rule:
  pattern: $EXPR as any
fix: $EXPR
```

## Without ast-grep
`rg -n 'pattern'` to list sites, edit with a bounded script or manual edits in small batches, run the type checker after each batch. State in the report that a text-based rewrite was used and what it cannot see.
