# Writing the PR body

Use when the repository has no PR template, and for the content of each section when it has one. Skip preambles; keep prose short; use the project's own domain words.

## Default body

```markdown
## Summary

<one or two sentences: what changed and why, then the smallest visual that makes the point>

## Evidence

- **Before:** <screenshot / output / failing test>
  **After:** <screenshot / output / passing test>

## Verification

- <exact commands run and their result>
- <manual checks, edge cases exercised>
- <tests not run and why>

## Merge danger

**Door:** one-way | two-way
**Blast radius:** <one word, e.g. none, module, API consumers, data>
<what breaks if this is reverted, and how to revert cleanly>

## Related

Closes #<n> | Refs #<n> | None
```

Optional sections, only when they carry signal: **Implementation notes** (trade-offs, dropped alternatives, gotchas, migration or config implications), **Breaking changes** (with the migration step), **Screenshots** (UI). Skip "Merge danger" only for clearly trivial PRs (typos, docs).

## Summary: pick the smallest view

Place each visual next to the sentence it supports. Use one, sometimes two; rarely more. Keep only the calls, files, props, states and boundaries the reader needs.

- Logic or an algorithm as pseudocode:

  ```text
  on(save)
    if content is unchanged
      return cached result
    write new content
  ```

- Runtime control flow as a call tree:

  ```text
  submitForm
    createSession
      persistPrompt
    navigateToSession
  ```

- UI structure as a component tree, with state and module boundaries that matter:

  ```text
  <SessionPage>            (routes/session.tsx)
    useSessionEvents()
    <SessionToolbar>
      <RunButton>          (packages/ui)
  ```

- File responsibility or a broad refactor as a shallow file tree:

  ```text
  src/
  ├── commands/    # parses user actions
  ├── sessions/    # owns session state
  └── transport/   # sends API requests
  ```

- Interaction or data flow as a text diagram (Mermaid where the platform renders it):

  ```mermaid
  sequenceDiagram
      User->>UI: choose command
      UI->>Service: send request
      Service-->>UI: stream result
  ```

- A `diff`-sketch when the point is what changes inside a shape that already exists. Match the sketch to the topic (component tree, file layout, call tree, control flow):

  ```diff
   on(save)
  -  write content
  +  if content is unchanged
  +    return cached result
  +  write new content
  +  invalidate cache
  ```

- The whole block only when most of it is new, when omitted context would hide ownership or order, or when the reader needs a copyable target shape.

## Evidence tiers

1. Screenshots or short clips: best when the change is visual and the environment can produce them. For UI changes show the main path and one edge case, in light and dark theme if the project supports both.
2. Execution evidence: test runs, console output. Name the exact test that failed before and passes after.
3. Performance changes: a before and after measurement with the method, never adjectives.
4. Migrations: the dry-run plan and the reversal steps.

CI passing is necessary, not sufficient: say how you know the change behaves correctly end to end.

## Merge danger

- **Two-way door:** cheap to roll back (revert the commit and redeploy). **One-way door:** destructive or hard to reverse (data migrations that drop or rewrite data, public API removals, published package versions, external side effects).
- **Blast radius:** who or what can break: layout shift, consumers of an API, mobile layouts, background jobs, persisted data, other services.

## Title

- Imperative, under 70 characters, no trailing period.
- Lead with the user-visible change, not the file touched: "Allow CSV export from reports table", not "Update reports.tsx".
- Follow the repository convention (conventional commit prefix, issue prefix, scope) as seen in recently merged PR titles.

## Backward-compatibility risk (draft mode and review notes)

Flag a compatibility risk only when the diff changes released public APIs, external configuration, persisted data, serialized state or wire protocols. Judge it against the latest release tag (`git describe --tags --abbrev=0`), not against churn that exists only on this branch.

## References to issues and PRs

Use the platform's native reference form so links resolve when pasted: `#123` for the same repository, `owner/repo#123` for another. Replace full issue or PR URLs and Markdown-linked labels like `[#123](...)` with that form, then re-scan the whole body before returning it. Ordinary links to docs or design notes stay as links.

## Surfaces CI cannot catch

Before opening, list what else reads what changed and mark each one applied or `n/a` with a reason in the body; never leave an empty box. Typical surfaces:

- agent or tool API (MCP tools, CLI help) that exposes the same behavior;
- sibling documentation repository: open the docs PR together and link both;
- seed or demo data, generated clients, routing or queue configuration;
- instruction files and skill text that the change makes untrue (fix them in the same PR);
- a published package: bump the version for the changed path when a version gate exists, keeping lockfiles in step.

After claiming "PR updated", re-read the PR on the platform and confirm the claim.

## Security fix PRs

- One PR per theme, branch `security/<theme>` from the default branch, repository commit style.
- The fix carries a test that fails without it; if that is impractical, say so in the body.
- Body: what was wrong in plain language with severity and reachability here, what the fix does and deliberately does not change, how it was verified, and a list of findings consciously not fixed with their reasons.
- A public PR never contains secret values, exploit payloads or attack steps: describe the class of issue. If detail is needed, use the private advisory channel.
- Never merge your own security PR; hand it over with what the reviewer should scrutinize.

## Dependency upgrade PRs

- One branch per ecosystem, smallest closing version (the fixed-in patch or minor, not latest); majors get their own PR and a migration note.
- Regenerate lockfiles with the repository's own tool, never by hand; verify clean install, build and tests before proposing.
- Body per upgrade: advisory id closed, package old to new version, reachability in one line, commands run. Link advisories instead of pasting them.

## Anti-patterns

- "See commits" as the description; the reviewer should not need the log.
- Refactor and behavior change mixed with no separation in the body.
- Checkboxes ticked for work not done; HTML comment prompts left in the body.
- Claims without evidence ("much faster", "fully tested").
- Restating the diff file by file instead of explaining intent and risk.
