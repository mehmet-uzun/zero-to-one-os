# Optional: local hybrid search

The standard-library BM25 in `recall_search.py` is enough for a few hundred pages, especially with the vault index and a synonym file. Add a local hybrid layer when the record set is large or questions are phrased very differently from the notes. Everything here is optional; without it, continue with BM25.

## What hybrid adds

Keyword search (BM25) and semantic search (vector embeddings) run on every query variant, results are merged with reciprocal rank fusion (k=60), and a small local model re-ranks the top candidates. Exact identifiers stay a keyword job; "notes about why we stopped doing X" becomes findable without the exact words.

## One local option: qmd

qmd is an open-source command-line search engine for markdown folders that runs entirely on the machine.

- Requirements: Node.js 22 or newer; on macOS a SQLite build with extension loading (for example from Homebrew). First use downloads about 2 GB of local models (embedding, re-ranker, query expansion) once; after that it runs without network access.
- Install the scoped package and pin a version you have reviewed: `npm install -g @tobilu/qmd@<version>`. The unscoped name on npm may be a different package.
- Data stays in a local SQLite index under the user cache folder.

Setup:

```bash
qmd collection add <vault>/wiki --name wiki
qmd collection add <vault>/raw/chats --name chats
qmd context add qmd://wiki "Compiled knowledge pages with citations"
qmd context add qmd://chats "Verbatim AI conversation transcripts, one file per thread"
qmd embed            # re-run after adding records
qmd status
```

Collection descriptions noticeably improve retrieval; write one per collection.

Use:

| Command | Use for | Speed |
|---|---|---|
| `qmd search "<terms>" --json` | Keywords and exact names, no models | Instant |
| `qmd vsearch "<question>" --json` | Meaning, different wording | Seconds |
| `qmd query "<question>" --json` | Best quality: expansion, both searches, re-ranking | Seconds warm, slower cold |
| `qmd get <docid or path>` | Read the full record before citing | Instant |

Scope a query with `--collection <name>`. Results from qmd count as one more ranked list: keep its store labels and do not compare its scores with BM25 scores.

Query syntax worth knowing: `"exact phrase"`, `-term` to exclude, and typed lines that combine modes in one query, for example `qmd query $'lex: rate limiter\nvec: how throttling behaves under load'` (the first line gets the most weight, so put the most certain one first).

Notes in a language other than English: the default embedding model is English-centred. Set `QMD_EMBED_MODEL` to a multilingual embedding model before `qmd embed`, and re-embed after changing it; until then, rely on BM25 and the synonym file for those notes.

## As an agent tool (MCP)

`qmd mcp` starts a stdio MCP server; register it in the agent's MCP configuration with the command `qmd` and the argument `mcp`. Stdio opens no network port. If you run its HTTP daemon mode instead (default port 8181), confirm it listens on the loopback address only (`lsof -nP -iTCP:8181 -sTCP:LISTEN` shows `127.0.0.1` or `localhost`) and never forward or expose that port. Adding an MCP server is a configuration change: show the owner the exact entry first.

## When not to bother

- Fewer than about 300 records: index-first reading plus BM25 is faster and easier to verify.
- Code questions: use a code-aware tool, not a notes index.
