# Lens: standards and smells

Does the change follow this repository's documented rules and fit the code around it? Two layers: the repo's own standards (can be hard violations) and a fixed smell baseline (always judgment calls).

## 1. Collect the repo's standards

Anything that documents how code is written here: `CODING_STANDARDS.md`, `CONTRIBUTING.md`, the agent instruction file (`CLAUDE.md`, `AGENTS.md`), architecture decision records, lint, formatter and type-checker config, module boundary rules. For each violation, cite the file and the rule.

Two rules bind everything below:

- **The repo overrides.** A documented repo standard always wins. Where it endorses something the baseline would flag, suppress the smell.
- **Always a judgment call.** Each baseline smell is a labelled heuristic ("possible Feature Envy"), never a hard violation. Skip anything tooling already enforces.

## 2. Smell baseline

Each entry: what it is → how to fix. Match it against the diff only.

- **Mysterious Name:** a function, variable or type whose name does not reveal what it does or holds → rename it; if no honest name comes, the design is murky.
- **Duplicated Code:** the same logic shape in more than one hunk or file of the change → extract the shared shape and call it from both.
- **Feature Envy:** a method that reaches into another object's data more than its own → move it onto the data it envies.
- **Data Clumps:** the same few fields or parameters keep travelling together → bundle them into one type.
- **Primitive Obsession:** a primitive or string standing in for a domain concept → give it a small type. (Owned by the type-design lens when that lens runs.)
- **Repeated Switches:** the same `switch` or `if` cascade on the same type recurs → polymorphism, or one map both sites share.
- **Shotgun Surgery:** one logical change forces scattered edits across many files → gather what changes together into one module.
- **Divergent Change:** one file or module edited for several unrelated reasons → split so each changes for one reason.
- **Speculative Generality:** abstraction, parameters or hooks for needs the spec does not have → delete and inline until a real need appears. (Owned by the simplicity lens when that lens runs.)
- **Message Chains:** long `a.b().c().d()` navigation the caller should not depend on → hide the walk behind one method on the first object.
- **Middle Man:** a class or function that mostly delegates onward → cut it and call the target directly.
- **Refused Bequest:** a subclass or implementer that ignores or overrides most of what it inherits → composition instead of inheritance.

## 3. Consistency with the codebase

Search before judging; a "can this reuse existing code?" question answered without a search is itself a red flag.

- **Reuse:** an existing utility, component, hook, client or pattern already does this. Prefer extending the existing flow slightly over a parallel one.
- **Placement:** the file sits with its domain and neighbors, not in a catch-all `utils`, `helpers` or `shared` dump; no directory containing only an `index` file without a reason.
- **Naming:** follows sibling files and functions; names say what the code does, without hiding side effects or leaking implementation details.
- **Established patterns:** result, error, loading and validation patterns match the codebase; no bespoke success/failure shapes where a standard one exists.
- **Boundaries:** domain logic stays close to its domain; layers do not import across the boundary the repo defines; functions do one thing at one level of abstraction; no parameter sprawl.
- **User-facing text** matches the existing copy and tone.
- **Observability:** new failure paths log with the identifiers needed to trace one request end to end, using the project's logger.

## Output

Per file or hunk:

- **Violations** (hard): rule cited (file and rule), quoted hunk, fix.
- **Smells** (judgment): smell name, quoted hunk, suggested direction.

Keep the report short (about 400 words). Do not merge or re-rank these findings with the spec-fit lens: a change can follow every standard and implement the wrong thing, or the reverse.
