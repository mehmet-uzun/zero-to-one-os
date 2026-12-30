# Slot resolution and the executor split

`{plugin_root}` is the path printed as `PLUGIN_ROOT=...` at session start. `<APP>` is the app folder.

## Command

```
python3 "{plugin_root}/scripts/toolmap.py" resolve <slot> --app <APP> --mod <A|B> [--brand <brands[].id>] [--env cowork] --json
```

`--app` makes the script read the app's pinned map `<APP>/.appbuilder/tool-map.json`. Other commands: `list [--json | --md]`, `check [--overlay P]` (exit 1 on an invalid map or overlay).

## Output fields

| Field | Meaning |
|---|---|
| `ajan` | agent for the step: an agent name, `@phase_director` (the phase `director` in the catalog) or `main` (you) |
| `profil` | permission profile O, A, V, K, Y; drives which agent may get which paths |
| `ucretli`, `kova` | paid slot and its budget bucket: run `budget.py status` first |
| `kapi` | side-effect gate of the slot (G1, G2, G4, OP, AA) |
| `adaylar[]` | ordered candidates `{tur, ad, kaynak, yurutucu, yol, erisim, kontrol, rol?}` |
| `secilen` | index of the first candidate the script could confirm |
| `fallback_kullanildi` | true when no candidate was usable and the fallback instruction is the result |
| `agent_yollari` | absolute method paths for the agent |
| `uyarilar`, `progress_satirlari` | warnings for the user and lines for `progress.md` |

Candidate order: overlay (personal bindings, JSON), profile bindings (`writing.humanizer`, `publishing.scheduler`, `brands[].voice`), tool-map defaults, then the fallback instruction.

## Picking the candidate

1. Skip `erisim: missing` (file not found) and `erisim: elendi` (workflow in `cowork`, or a binding whose mode condition does not match).
2. `kontrol: ana_oturum`: the script cannot see your skills, agents, workflows and MCP servers. Keep the candidate only if it is in your own tool and skill list.
3. The first remaining candidate is the primary binding; candidates with `rol: destek` are supporting methods that go along with it.

## Executor split

| `tur` | `yurutucu` | Who opens it | How |
|---|---|---|---|
| `skill` | main | you | Skill tool, scoped name (`z2o-os:...`) |
| `workflow` | main | you | Workflow tool, scoped name; not in `cowork` |
| `agent` | main | you | Agent tool, scoped name (`z2o-os:...`, `z2o-startup-founder:...`) |
| `script` | main | you | Bash with the absolute command in `yol` |
| `mcp` (overlay only) | main | you | the MCP tool, read-only unless an approval covers it |
| `library` | agent | the step's agent | absolute `SKILL.md` path in the prompt |
| `phase` | agent | the step's agent | absolute `{plugin_root}/phases/<name>/SKILL.md` path in the prompt |
| `file` (overlay only) | agent | the step's agent | absolute path in the prompt |

Lead and reviewer agents have no Skill, Agent or Workflow tool and never run plugin scripts. So:

1. Run every `main` binding yourself first and write its result to `<APP>/<F>/_slot/<step>-<slot>.md` (a short header: slot, binding, date; then the result or a path to it).
2. Then dispatch the slot's agent with the `agent` binding paths, the template path and the `_slot` files.
3. If `ajan` is `main`, write the step output yourself from the binding results.

## Fallback

When every candidate is gone, the slot's `fallback` text is the method. Then:

- add `- fallback: <slot> (<step>)` to the `## Notlar` section of `progress.md` (or the `progress_satirlari` line the script gave),
- tell the user one line: which slot fell back and why (z2o-os off, workflow filtered in `cowork`, missing skill),
- mark the artifact itself as produced with the fallback (one line in its notes field).

Fallbacks are counted; never hide one. Draft method lines (`taslak yöntem: <name>`) are not fallbacks.

## Draft methods

A `phase` candidate whose `SKILL.md` body says "Maturity: draft" is a draft method. It runs as the primary binding like any other; add `- taslak yöntem: <name>` once to `progress.md`. This also applies when a validated phase reaches a draft method (for example F1-A agent distribution).

## Paid slots

`ucretli: true` or a `kova`: run `python3 "{plugin_root}/scripts/budget.py" status <STATE> --json` before the call. Exit 8: one warning line and continue. Exit 9: stop and ask. After the call, `budget.py add <STATE> --bucket <kova> --usd <amount> --item "<what>" [--approved-by <name>] [--record] --json`. A null cap means every paid call is asked.

## Overlay problems

An unparsable overlay is never skipped silently: `resolve` warns on stderr and in `uyarilar`. Pass it on and add `- overlay okunamadi: <path>` to `progress.md`. `toolmap.py check --overlay <path>` shows the exact error.
