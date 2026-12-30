# Lens: architecture

Does the change keep the structure the repository has decided on: dependencies pointing the agreed way, modules reached only through their public surface, recorded decisions respected, and the checks that guard those rules still able to fail? Judge the boundaries the diff touches, not the whole design.

## 1. Collect the decided structure

Read before judging, and cite what you use:

- `docs/ARCHITECTURE.md` and the decision records under `docs/adr/`, each by its id (`AD-3`, `ADR-0007` or the file name).
- Boundary config: `.dependency-cruiser.cjs`, `.importlinter`, `ratchet-rules.json`, workspace or package boundaries, lint rules that forbid imports.
- Dependency manifests: `package.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`.
- Contracts: OpenAPI or Swagger files, `*.proto`, `*.graphql`.

If the repository records no structure, say so and judge only against the layering the existing code shows; do not invent rules.

## 2. Check

- **Dependency direction:** a new import, call or package dependency that points against the agreed layering (domain importing infrastructure, a library importing an app, a lower layer reaching up), or that closes a cycle. Trace it to the file that adds the edge.
- **Module public surface:** code reaching into another module's internals (deep import paths, private names, a file the module does not export) instead of its public entry point; or a module widening its own public surface (new export, new endpoint, new field in a contract) without a caller that needs it.
- **Decision violated:** the change does what a decision record forbids, or skips what it requires. Name the record by id and quote the sentence; without a quoted record it is not a violation, report it as a question.
- **New direct dependency or top-level directory:** check it against the decided structure; a parallel module or library for something the repository already has is a finding.
- **Contract change:** a changed request, response, error or message shape that existing consumers rely on, without a version bump or a compatible path.

## 3. Weakened fitness checks

A boundary rule that can no longer fail protects nothing. Flag each change that loosens one, unless the change also records why (a decision record or a stated reason with a follow-up):

- **Raised threshold:** a limit on cycles, violations, coupling, file count or size raised so the change passes.
- **Deleted or narrowed rule:** a forbidden-import or layering rule removed, or its pattern shrunk so the new edge falls outside it.
- **Skip or xfail:** an architecture or contract test disabled or marked as expected to fail.
- **Grown ignore list:** a path, module or rule id added to an ignore, allow or exclude list.
- **Grown baseline file:** new entries in a recorded-violations or ratchet baseline, so existing debt hides the new violation.
- **Empty matching rule:** a rule whose path or module pattern matches no file in the repository (renamed directory, typo, wrong glob); it passes on every change. Show the pattern and the search that matched nothing.

## Not a finding

- A design you would have chosen differently, with no recorded rule or concrete cost behind it.
- A boundary the repository never drew.
- Formatting or naming inside one module (standards and smells).

## Output

Per finding, in the shared finding format, plus:

```
Rule: <record id and quoted sentence, or the config file and rule>
Edge: <from module or file> -> <to module or file>   (dependency and surface findings)
```

Then one line per checked area marked "finding" or "clean": dependency direction, public surface, decisions, new dependencies and directories, contracts, fitness checks.
