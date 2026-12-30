# Drift checklist

Use this per target document, comparing it against the change summary and the inventory with evidence.

## Drift criteria

A page is drifting if any of these is true:

- It documents a flag, key, command or endpoint that no longer exists.
- An example does not run as written.
- A default value differs from the code.
- A supported-versions list excludes a version the project supports, or includes one it dropped.
- A "coming soon", "planned", "roadmap", "not supported" or "TBD" item already shipped or was cancelled.

## Per document

**README and landing pages**
- [ ] Feature list or table reflects shipped capabilities only; no major shipped feature missing (false negative); nothing listed that does not exist (false positive).
- [ ] Roadmap: nothing shipped or cancelled still listed as planned.
- [ ] Quickstart: install command, clone URL, prerequisites and versions, server URL and port are current. Run it.
- [ ] "Works with" or integrations list: every supported adapter or runtime listed, removed ones gone, names current.
- [ ] Capability claims ("why use this", "right for you if") still true.
- [ ] FAQ answers still correct.
- [ ] Development commands (`dev`, `build`, `test`) match the manifest; links to contributor docs work.

**Specs and product or concept docs**
- [ ] Model, schema and status values match the implementation.
- [ ] No "not supported", "not in v1" or "future" language for shipped features.
- [ ] Open questions that were decided are removed or answered.
- [ ] Principles are not contradicted by shipped behavior.

**Reference pages (CLI, API, configuration)**
- [ ] Option names and types exist in code; defaults and allowed ranges match.
- [ ] Removed or renamed items are gone or marked deprecated with the replacement.
- [ ] New options, env vars and endpoints have entries.

**Guides and tutorials**
- [ ] Steps are achievable with current features; UI labels match the product.
- [ ] Screenshots match current labels, layout and workflow.
- [ ] Troubleshooting entries still describe real symptoms.

## Inventory targets

Within the requested topic or diff:

- Public exports: classes, functions, types, module entry points.
- Configuration options: settings types, default config objects, builders.
- Environment variables and runtime flags.
- CLI commands, scripts and example entry points that define supported usage.
- User-facing behavior: retries, timeouts, streaming, errors, logging, telemetry, data handling.
- Deprecations, removals, renamed settings.

Evidence per item: inspected revision, file path, symbol or setting name, and the default or behavior detail. A short identifier is enough; no large code dumps. Targeted searches help: `git grep -n -e "Settings" -e "Config" -e "os.environ" -e "process.env"`.

## Section map

For a recurring audit, keep a small map from feature area to the doc sections that mention it, so each change maps quickly to every place to check:

| Feature area | README section | Reference page | Guide |
|---|---|---|---|
| Plugins | feature list, roadmap | `docs/reference/plugins.md` | `docs/guides/plugins.md` |
| CLI commands | development section | `docs/reference/cli.md` | - |

Store it in the project's doc-sync checklist or the report, not in the docs themselves.

## Structural suggestions (report only)

Note, without acting in a sync pass:

- A page mixes unrelated audiences (quickstart plus deep reference) without separation.
- Several pages explain the same concept without cross-links.
- A new feature area has no obvious home in the navigation.

Prefer updating existing pages over creating new ones; move larger restructuring to `docs-from-code` edit mode.

## Diagram drift

Extract entity names (modules, services, data flows) from Mermaid and ASCII diagrams. Flag any entity that was renamed, split, removed or moved in the diff, with the diagram location and the suggested change. Do not auto-edit diagrams in a sync pass.

## Staleness check

Docs untouched for 90 days or more whose described code changed since deserve a review flag:

```bash
last=$(git log -1 --format=%cI -- docs/deploy.md)
git log --since="$last" --oneline -- src/deploy/ | head
```

Report these as `Flagged: docs/deploy.md (N days, M source commits since)`; do not rewrite them in the same pass.

## Discoverability

Every doc file should be reachable from the README, the docs index or the navigation config. An orphan page found during the audit is a finding, not a fix for this pass.
