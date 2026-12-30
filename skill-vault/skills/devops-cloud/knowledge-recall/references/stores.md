# Record stores: where to look and how

Own records live in several places. List the ones that exist for this question before searching, search each on its own terms, and report every one in the answer footer.

## Typical stores

| Store | Usual location | Read first | Notes |
|---|---|---|---|
| Knowledge vault | `<vault>/wiki/` | `wiki/index.md`, then pages | Compiled, cited pages. Highest-authority written record after the owner's own statements |
| Vault log | `<vault>/wiki/log.md` | `grep "^## \[" wiki/log.md \| tail -30` | What was ingested, merged, decided about the vault, with dates |
| Conversation archive | `<vault>/raw/chats/`, exported chat folders | file names (date-prefixed) | Verbatim transcripts; best for "when did I first discuss X" |
| Raw sources | `<vault>/raw/` | the source page's `raw:` link | For verifying a quote or number, not for everyday answers |
| Agent memory | the agent tool's memory folder, e.g. Claude Code's per-project `memory/` folder with a `MEMORY.md` index | the index file | Short facts and preferences; may be agent-inferred and stale |
| Session handoffs | the project's handoff folder | newest file names | State at a point in time; check it against the current repo before repeating it as current |
| Decision records | `docs/adr/`, `docs/decisions/` | numbered file names | Formal decisions with status (proposed, accepted, superseded) |
| Notes | any notes folder the owner names | its index or folder names | Personal, often undated: use file dates carefully |
| Git history | the repository | `git log --oneline --grep "<term>"`, `git log -S "<string>"` | What changed and when; commit messages are claims, diffs are evidence |

## Scope

- Current project first: the vault or folders that belong to the working directory's project.
- User-level stores (personal memory, a personal vault) only when the question is personal or spans projects.
- A store you are not allowed to read stays unread; say "skipped: not permitted". Never widen the scope or switch to another store to get around a denied lookup.
- Do not surface private records unrelated to the question, and never repeat a credential found in a record (name the file and the type instead).

## Store states for the footer

| State | Meaning |
|---|---|
| `n hits` | Searched completely; n records matched |
| `empty` | Searched completely; nothing matched |
| `not found` | The path does not exist (recall_search.py exits 2) |
| `partial` | Some files could not be read or were too large; say which |
| `skipped: <why>` | Out of scope or not permitted |

"No record" is only true for stores in the first two states.

## Choosing a search tool

| Need | Tool |
|---|---|
| Exact identifier, name, quoted sentence, error text | `grep -rniF "<text>" <store>` |
| Ranked hits across several stores with one query | `recall_search.py` (per-store BM25 and fuzzy title, fused with RRF, quoted phrase or exact title pinned) |
| Conceptual question phrased differently from the notes | Optional local hybrid search ([hybrid-search.md](hybrid-search.md)); otherwise BM25 plus a synonym file and 2-3 rephrasings |
| Dated history, first mention | `recall_search.py --sort date`, repeated with `--until <earliest date found>`; `git log --reverse` |
| A digest the tool already injected into context | Use it if it answers; open the underlying records before quoting them |

## Synonym file

Personal vocabulary no model knows: nicknames, abbreviations, old project names, the owner's early words for an idea. One group per line:

```
RRF = reciprocal rank fusion = rank fusion
Acme = Acme Analytics = AA
second brain = vault = knowledge base
```

Keep it next to the vault (for example `<vault>/synonyms.txt`) and pass it with `--synonyms`. When a search succeeds only after rephrasing, add the pair so the next one does not need it.
