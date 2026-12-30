# Evidence table and review passes

## Principle

The goal is not to guess what feels useful. Classify each component with evidence from the actual repository. The repository is the source of truth, not generic preferences. LIBRARY means "keep accessible without loading by default", never "delete".

## Table format

One row per component: path, type, bucket, evidence, justification.

```text
skills/frontend-patterns | skill   | DAILY   | 84 .tsx files, next.config.ts present | core frontend stack
skills/django-patterns   | skill   | LIBRARY | no .py files, no pyproject.toml       | not active in this repo
rules/python/*           | rules   | LIBRARY | zero Python source files              | keep reachable only
```

Promote to DAILY when the repo clearly uses the matching stack, the component helps in every session, or the repo already depends on the matching runtime or workflow. Demote to LIBRARY when it is off-stack, might be needed later but not daily, or adds context overhead without immediate relevance. Do not install hooks, rules or scripts the repo cannot use.

## Evidence sources

File extensions, package managers and lockfiles, framework configs, CI and hook configs, build and test scripts, imports and dependency manifests, repository docs describing the stack.

```bash
rg --files | head -200
rg -n "typescript|react|django|spring|flutter|swift" --glob '!node_modules'
cat package.json pyproject.toml Cargo.toml go.mod 2>/dev/null
```

## Review passes

When subagents are available, one pass per type; otherwise run them one after another:

1. Agents
2. Skills
3. Commands
4. Rules
5. Hooks and helper scripts (including OS compatibility)
6. Extras: contexts, examples, MCP configs, templates, guidance docs

## Final report

```text
STACK          language, framework, runtime summary
DAILY          always-loaded items with evidence (count)
LIBRARY        searchable items with evidence (count)
COLLISIONS     pairs found, decision, which one stays and why
STALE REMOVED  surfaces that were left over and are now gone
VERIFICATION   checks run (scan, index rebuild, routing-eval) and remaining gaps
OPEN QUESTIONS decisions that need the user
```

Verify after applying: every DAILY file exists where expected, stale language or tool rules are not left active, incompatible hooks were not installed, and the result matches the real stack.
