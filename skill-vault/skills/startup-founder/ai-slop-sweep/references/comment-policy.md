# Comment and docstring policy

Applies to every comment, docstring and doc block in the diff, in any language.

## The test

> If I delete this, does a competent engineer lose something they cannot readily infer from the code?

No: delete it. Prefer fixing the name or the structure over explaining it. When in doubt, delete rather than shorten. A well-written file may have no comments at all; do not keep one because having some feels safer, and do not strip a load-bearing constraint to lower the count.

## Delete

- Restatement of the next line or block; the purpose of a clearly named variable, function, prop or state.
- Straightforward control flow ("loop over rows", "bail out if empty").
- Section banners (`// ---- Render ----`, `# helpers`, numbered step labels).
- Anything a type, name or signature already says; standard framework behavior.
- History: what a change fixed, what used to be there, PR numbers, incident dates. Gravestones for deleted code go with it.
- Plan-phase labels (`P0`, `Phase 2`, workstream or gap numbers) in code, comments, test names and file names alike.
- A doc block or docstring that only re-spells the symbol name; parameter and return blocks that restate typed signatures.
- Rejected alternatives and "why not X" prose: that reasoning belongs in the commit or PR message.

## Keep, compressed to one or two lines

- A non-obvious design decision and why.
- A workaround for a framework, platform, API or third-party limitation (link the upstream issue when there is one).
- An edge case, anomaly or intentionally counterintuitive behavior; a trap where the obvious simplification breaks something.
- A performance, security, compatibility or correctness constraint; an external invariant (wire format, required ordering, provider limit, a value a design system pins, an obligation the caller must uphold).
- Idempotency, retry, queue, locking or transaction-order expectations of a job or handler.
- A parameter line only for a unit, range, ownership rule or caller obligation the type cannot express.

A large header or essay is not tidied: collapse it to the constraint it contained, or delete it. Shrinking 20 lines to 15 is a failure.

## Never touch

- Tool directives: `noqa`, `type: ignore`, `ts-expect-error`, `eslint-*`, `biome-ignore`, `pragma: no cover`, `fmt: off`, test-environment markers, `"use client"`-style directives, shebangs.
- License and copyright headers, generated-file banners.
- Strings that are assigned, returned or passed as an argument (prompt text, SQL, templates, user-visible copy, `help_text`-style labels): that prose is data, not commentary.
- A TODO or FIXME that names real outstanding work. Judge each on its merits; delete the vague ones ("TODO: handle error" stays a report finding, not a deletion).
- BDD markers (`given`, `when`, `then`) where the project's tests use them.
- A `debt:` marker (see SKILL.md step 5).

## Traps before deleting a comment or docstring

- Some linters and CI checks grep source text, comments included. A comment containing a banned literal can fail a build: reword rather than keep, and run the check after the sweep.
- A docstring may be consumed: an API framework can turn a handler docstring into the published operation description, and doc generators publish docstrings. Deleting one changes generated output. Replace it with the explicit mechanism (a schema summary decorator) or leave it and report.
