# Install review log

Every third-party item gets one row in the user's log before it is enabled: a plugin or marketplace entry, a skill package, an npm, pip or uv CLI, an MCP server, a container image, a self-hosted service version. The log is a markdown file the user chooses (profile key `queues.supply_chain_log`); nothing about it is fixed in the repository. The setup audit (`setup-audit-collect.py`, domain `supply`) checks that the log exists, that every row has a date and a version, and that every installed plugin has a row.

## Gate steps

1. **Pin.** npm `name@<version>`, pip and uv `name==<version>`, a marketplace entry by tag or commit sha, a container image by tag and digest (`image:1.2.3@sha256:...`). If the installer has no pinning syntax, record the commit sha or archive checksum you reviewed and note "unpinned installer".
2. **Review.** Clone or download the source without installing it. Read everything that runs or changes configuration: `hooks/`, `scripts/`, `.mcp.json`, `agents/`, settings-writing install steps, `postinstall` and other lifecycle scripts, Dockerfile `RUN` lines and entrypoints. For plugins, hooks and MCP servers use the agent-extension-security-audit method; for packages and images, steps 1-6 of this skill. Note network destinations and any credential reads.
3. **Record the diff.** Capture `/hooks`, `/mcp` and `claude plugin list` (or the ecosystem's list command) before and after installing; write the difference into the row. Install one item at a time, so each difference belongs to one row.
4. **Enable in scope.** Only in the scope the plan names (`--scope project` for a single repository, user scope only when every workspace needs it). Persistent configuration changes go through the user's approval gate first (G4).
5. **Canary.** Run the check written in the row (for example "one read-only tool call returns", "hook denies a known bad input", "service health endpoint 200 on 127.0.0.1"). Add the result to the Review column. A failed canary means disable, then a new row with `removed`.

## Columns

| Column | Content |
|---|---|
| Date | ISO `YYYY-MM-DD` by default; when the file already uses another form (for example DDMMYY), keep that form |
| Item | install identity, for example `plugin-name@marketplace`, `acme-cli` (npm), `acme/service` (image) |
| Version / sha | the pinned version, tag, commit sha or image digest; never empty |
| Review | `reviewed` + method, scope and canary result, for example `reviewed, agent-extension-security-audit, scope project, canary PASS` |
| Hook/MCP diff | hook events, MCP servers, commands and network domains the install added; `none` when there is no difference |

A removed item is never deleted from the log: add a new row for the same item with `removed` in Review and the reason. An upgrade is a new row with the new version, reviewed like a new install (a release can add hooks).

## Template

Copy this block to start a log, then point `queues.supply_chain_log` at the file.

```markdown
# Supply chain log

One row per third-party item before it is enabled. Steps: pin, review, record the diff, enable in scope, canary.

| Date | Item | Version / sha | Review | Hook/MCP diff |
|---|---|---|---|---|
| 2026-01-15 | example-plugin@example-market | 3f2a9c1 | reviewed, agent-extension-security-audit, scope project, canary PASS | +1 PreToolUse hook (Bash) |
| 2026-01-20 | acme/service | 1.4.2@sha256:... | reviewed, Dockerfile and entrypoint read, bound to 127.0.0.1, canary PASS | none |
```

## Pitfalls

- A row written after the install records what happened, not what was reviewed; write the row while reviewing, before step 4.
- A version range (`^1.2`, `latest`) is not a pin; the row must name what was actually reviewed.
- Self-update channels (auto-updating plugins, `latest` images) bypass the log: pin them or disable the update channel, and record which.
- The log holds names and versions only; never paste credentials, tokens or private package names that must not leave the machine into it.
