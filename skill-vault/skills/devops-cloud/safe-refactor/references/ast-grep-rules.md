# ast-grep YAML rules (reusable codemods)

Use a YAML rule when a pattern outgrows an inline command: CI enforcement, relations between nodes (inside, has), post-match filters, or a rewrite that needs transformed captures. Run with `python3 scripts/ast_grep_helper.py scan -r rule.yml <paths>` (add `-U` to apply fixes after reading the preview). Inline patterns and the procedure are in [codemods.md](codemods.md). Run `scan` without `-U` first and read every match: a rule with a `fix` is a rewrite, and nothing is applied before the preview has been reviewed. The installer is out of scope: install ast-grep through your package manager.

## Skeleton

```yaml
id: no-console            # kebab-case, unique
language: TypeScript      # PascalCase: Python, Rust, Go, JavaScript, Tsx, ...
severity: warning         # hint | info | warning | error | off
message: "Avoid console.* in production"
rule:
  pattern: console.$METHOD($$$ARGS)
constraints:              # filters on single captures ($X), not on $$$X
  METHOD:
    not: { regex: '^(error|warn)$' }
fix: logger.$METHOD($$$ARGS)     # "" deletes the match
files: ['src/**/*.ts']
ignores: ['src/**/*.test.ts']
```
Several rules can share one file separated by `---`.

## Atomic rules (match one node)

| Rule | Use |
|---|---|
| `pattern` | code that parses as a node; object form `{context, selector, strictness}` when a snippet needs surrounding context |
| `kind` | tree-sitter node type; find it with `sg run -p '$_' --lang ts --debug-query=cst file \| head -40` |
| `regex` | Rust regex over the whole node text; no look-around, no backreferences; pair with `kind` for speed |
| `nthChild` | 1-based index among named siblings (`2n+1`, or `{position, reverse, ofRule}`) |
| `range` | line and column span, for tooling that already knows the location |

## Relational rules

`inside`, `has`, `precedes`, `follows` take a sub-rule. `stopBy`: `neighbor` (default, direct neighbor only), `end` (to the root, leaf or sequence end) or a rule object. `field` names the role in the parent (`name`, `body`, `key`, `value`). Forgetting `stopBy: end` is the usual reason a relational rule matches nothing.

## Composite rules

`all` (every sub-rule on the same node), `any` (at least one; only captures of the matching branch survive), `not`, `matches` (reference a `utils` rule by id). Several fields in one rule object mean an implicit `all`. To require two different children, use two relational rules side by side, not `all` inside `has`.

```yaml
rule:
  all:
    - pattern: $E.unwrap()
    - not:
        inside: { kind: function_item, has: { kind: result_type }, stopBy: end }
```

## Transforms before `fix`

| Transform | Effect |
|---|---|
| `replace: {source, replace, by}` | regex replace on a capture |
| `substring: {source, startChar, endChar}` | slice (negative indexes allowed) |
| `convert: {source, toCase}` | `camelCase`, `snakeCase`, `kebabCase`, `pascalCase`, `upperCase`, `lowerCase`, `capitalize` |
| `rewrite` | apply named `rewriters` to a capture (experimental) |

Transforms chain: a later one can use a variable produced by an earlier one. `utils` holds local reusable sub-rules for `matches`.

## Deleting an item from a list

Deleting one element also needs its comma; use a fix config:
```yaml
fix:
  template: ''
  expandEnd: { regex: ',' }
```

## Extra recipes

```yaml
id: empty-catch
language: JavaScript
severity: error
message: "Empty catch swallows errors."
rule:
  pattern: try { $$$T } catch ($E) {}
```
- Find `.unwrap()` or `.expect($MSG)` in Rust, review each; rewriting to `?` needs a Result context.
- `Optional[$T]` to `$T | None` in Python; `fmt.Println($$$A)` to `log.Println($$$A)` in Go.
- Go error wrapping: `return $ERR` to `return fmt.Errorf("context: %w", $ERR)` only inside functions that return `error`; preview and read every match.
- C: `malloc($N * sizeof($T))` to `calloc($N, sizeof($T))`.

## Gotchas

- A pattern is code, not regex; an `ERROR` node in `--debug-query=ast` output means the pattern is malformed.
- Metavariables are uppercase letters, digits and underscore; the same name twice requires identical text.
- Rules written as a rewrite of every match are a refactor: preview, count the files, apply, then tests and type check.
