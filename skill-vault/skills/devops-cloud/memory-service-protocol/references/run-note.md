# Note and routine templates

## Tool-name mapping

Services name things differently. Map by behaviour, not by name:

| Behaviour | Typical names | Read-only |
|---|---|---|
| list stores | list banks, list collections, list spaces | yes |
| search | recall, search, query | yes |
| synthesize over history | reflect, summarize, ask | yes |
| write a note | retain, add, store, remember | no |
| create a store or summary model | create bank, create collection, create mental model | no, needs user approval |
| destroy | delete, clear, reset, invalidate, forget, drop | no, never call |

Deny any tool whose name or description contains delete, clear, reset, invalidate, forget or drop; if the harness supports permission rules, add them as a deny list for the memory server.

## Fact note

```
On <YYYY-MM-DD> <who> decided/found <what> because <why>. Source: <where it can be checked>.
```

One fact per note. Tags: `source:<tool>`, `agent:<name>`, and `routine:<name>` or `project:<name>` as relevant.

## Routine run note

```
Routine: <name>   Date: <YYYY-MM-DD>
Found: <what this run found>
Changed since last run: <diff, or "nothing">
Next run should check first: <item>
```

## Routine instruction lines

```
Step 1: Recall the last run note of "<routine name>" and use it.
Last step: Retain a run note for "<routine name>" (found, changed, check first), even if nothing changed.
```

## Cold-start check

A new agent with only the service and no conversation should be able to answer: what was the last decision about this topic, when, and why. If a note cannot answer that, rewrite it.
