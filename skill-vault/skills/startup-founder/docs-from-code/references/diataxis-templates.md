# Four documentation types: templates and rules

Each type serves a different reader in a different mode. Do not mix them: tutorial narration does not belong in a reference page, and reference tables do not belong inside a how-to's steps. Link between them instead.

| Type | Reader mode | Answers |
|---|---|---|
| Tutorial | learning, new to it | "Teach me by doing" |
| How-to | working, knows the basics | "How do I accomplish X?" |
| Reference | looking something up | "What exactly is X, with which options?" |
| Explanation | understanding | "Why does X work this way?" |

Write in this order: reference, explanation, how-to, tutorial. Reference fixes the vocabulary the others use.

## Reference

```markdown
# <Entity name>

<One paragraph: what it is, what it does, when you would use it.>

## API / Interface

<Complete public surface: functions, commands, options, parameters, with types, defaults and constraints, taken from the code.>

## Options / Configuration

| Option | Type | Default | Effect |
|---|---|---|---|

## Examples

<2-3 concrete examples that run if copied; show real output.>

## Related

<Links to the how-to, explanation and neighboring references.>
```

Rules:
- Accuracy over elegance. Every claim traces to code.
- Give types, defaults and constraints. "Accepts a string" is not reference-grade; "accepts a string, max 256 chars, matching `^[a-z-]+$`" is.
- Every entry documents parameters, return type, errors raised and at least one usage example.
- Deprecated items carry the replacement, a migration path and the removal version or date.
- Do not explain why here; link the explanation.

## Explanation

```markdown
# <Concept or design decision>

<Opening paragraph: the problem this design solves, in terms a reader who has not seen the code understands.>

## The problem

<What goes wrong without this design: real failure modes, not abstract risks.>

## The approach

<How the design solves it. Add a diagram for architecture (see diagrams.md).>

## Trade-offs

<What was given up. Every decision trades something; name it.>

## Alternatives considered

<From code comments, ADRs or git history: what was tried or rejected, and why.>
```

Rules:
- Lead with the problem, not the solution.
- Name trade-offs explicitly: "We chose X over Y because Z."
- Do not repeat reference material; link it.

## How-to

````markdown
# How to <accomplish a specific task>

<One sentence: what you will accomplish and the end result.>

## Prerequisites

<Exact versions, installed tools, configuration state. Say what this guide does not cover.>

## Steps

1. <Action verb> <specific instruction>

   ```bash
   <exact command>
   ```

   <Expected output or result, when not obvious.>

2. <Next step>

## Verification

<A command, URL or test that proves it worked.>

## Troubleshooting

<Common failure modes and fixes, taken from tests and error-handling code.>
````

Rules:
- The title starts with "How to".
- Every step is an action ("Run X", "Add Y to Z"), never "consider whether...".
- Verification is mandatory: the reader should never wonder whether it worked.
- Troubleshooting is mandatory when the task can fail.
- Organize how-tos by what the reader wants to do, not by code structure.

## Tutorial

````markdown
# <What you will build or learn>

<Opening: what you will build, why it is useful, what you will understand at the end. Concrete: "You will build a working X that does Y".>

## What you need

<Tools, versions, prior knowledge; links to installation guides.>

## Step 1: <Set up the foundation>

<Start from a clean state. Show every command; explain each briefly on first use.>

```bash
<exact command>
```

<What just happened.>

## Step 2: <Build the first working piece>

<Reach a visible result as fast as possible.>

## Step N: <Final step>

## What you built

<Recap, what it can do now, links to reference docs, next steps.>
````

Rules:
- First visible result within 3 steps; otherwise restructure.
- Every step produces a visible change or output.
- Exact commands only; no "run the appropriate command".
- When a step commonly fails, show the error and the fix inline.
- Build from a minimal working example toward the full feature; introduce only what each step needs.

## Architecture decision record

Sections: Status, Context, Decision, Consequences. One decision per record; link it from the explanation it supports.

## Changelog in a doc set

If the doc set keeps a changelog, use the Keep a Changelog groups (Unreleased, Added, Changed, Deprecated, Removed, Fixed, Security). Generating a changelog from commits belongs to the `changelog-release` method.

## Style baseline

- Present tense, active voice; second person in instructions.
- Language tag on every code fence; expected output where not obvious.
- Relative links inside the doc set.
- Define acronyms and jargon on first use.
- Match the surrounding page when it already has a convention.

## Optional: agent-readable format

For documentation that agents read more often than humans (internal platform notes, integration contracts):

- Open with a two-line reading note, for example: "Facts and Known issue blocks are authoritative. Notes are context and may be skipped. Lines marked [?] are unverified."
- Keep facts terse: bullets, tables, code; at most two sentences of prose per block.
- Mark every unverified or inferred statement with `[?]`.
- Write each known failure as a block with three fields:
  ```markdown
  **Known issue: <short title>**
  - Symptom: <what the user sees>
  - Cause: <why it happens>
  - Fix: <how to resolve or work around it>
  ```
- Do not repeat the same content in fact and note form.
