# Search providers: preflight, options and fallbacks

Use the built-in search and fetch tools first. The other paths exist for portability (no single provider dependency) and for environments where the built-in tools are missing or rate-limited.

Script paths below (`scripts/...`) are relative to the skill directory, the folder that holds SKILL.md; run them with that directory as prefix, as SKILL.md does.

## Preflight

```bash
python3 scripts/providers.py check          # human-readable
python3 scripts/providers.py check --json   # machine-readable
```

It reports set/unset for environment variables and never prints a value. Rules for choosing:

1. Treat the preflight as an availability report, not a ranking.
2. Prefer free and local paths. A paid or metered provider is used only when its key is already set AND the user explicitly approved this use (state the expected cost first).
3. If a key is missing for a provider the user wants, ask with the template below instead of guessing.

```
To use <provider> for <capability>, set <ENV_VAR>.
  Cost: <free tier / metered / paid>
Reply 'skip' to continue with <next provider>.
```

## Self-hosted meta-search (optional)

A SearXNG instance aggregates many engines behind one JSON endpoint. Configure it with the environment or the user's profile (`~/.config/zero-to-one-os/profile.json`, read by the z2o-os profile reader); the environment wins:

| Environment | Profile key | Default | Effect |
|---|---|---|---|
| `SEARXNG_URL` | `search.searxng_url` | none | instance base URL, for example `http://127.0.0.1:8888` |
| `SEARXNG_LANGUAGE` | `search.language` | none: no `language` parameter | default result language; `--language` overrides per call |
| `SEARCH_PREFER` | `search.prefer` | `builtin` | `searxng` puts a reachable instance before the built-in tool |
| | `search.fallback_builtin` | `true` | use the built-in tool when the instance fails; always off in an isolated directory |
| | `search.region` | none | shown by `check` only; pass it to `ddgs -r` by hand |

`check` prints the resolved settings and an `order` line; follow it. When the SearXNG URL belongs to a `selfhost.services[]` entry, `searxng.selfhost` names it (name, on_demand, start, stop, health_url; a `selfhost` line in text mode when it is on demand). Inside an isolated directory (`isolated_dirs[]`) the order is empty and `search` exits 3 without sending anything.

```bash
python3 scripts/providers.py search "query terms" --limit 10 --json
python3 scripts/providers.py search "query terms" --categories news --time-range week
python3 scripts/providers.py search "query terms" --categories science --language en
```

| Parameter | Meaning | Values |
|---|---|---|
| `--categories` | engine groups | `general`, `news`, `science`, `it`, `files`, ... (instance dependent) |
| `--time-range` | recency filter | `day`, `week`, `month`, `year` |
| `--language` | result language | `en`, `de`, `tr`, ... |
| `--engines` | restrict engines | comma list of engines enabled on the instance |
| `--page` | result page | 1, 2, ... |

Notes:
- The instance must allow the JSON format (`search.formats` includes `json` in its settings); otherwise it answers HTTP 403.
- Results are titles, URLs and snippets only. Fetch the chosen URL for the content.
- Prefer a self-hosted instance bound to localhost; public instances rate-limit, go down or block queries.
- Unreachable within the timeout: fall back to the built-in search tool, do not retry in a loop. `check` already retries once with twice the timeout (a cold container answers slowly).
- `--json` output also carries `answers`, `suggestions` (use them to rebuild an empty query) and `unresponsive_engines` (results may be thin).

| Exit | Meaning | Action |
|---|---|---|
| 0 | results found | use them |
| 4 | no results | rebuild the query once: synonyms, another language or `--language all`, fewer terms |
| 1 | instance unavailable or failed (HTTP 000 unreachable, 403 JSON disabled, 429 rate limited, other) | built-in tool for the same query, one line naming the reason; with 403 enable `json` in the instance settings |
| 3 | isolated directory | no search at all; nothing was sent |
| 2 | bad invocation | fix the arguments |

HTTP 000 from inside a sandbox can be the sandbox network allowlist, not the service: the port must be allowed for the working directory.

## Keyless fallback (optional)

The `ddgs` package provides a CLI and a Python API without an API key.

```bash
command -v ddgs >/dev/null && echo installed || echo missing
ddgs text -q "query terms" -m 5 -o json        # web
ddgs news -q "query terms" -m 5 -t w -o json   # news, last week
ddgs text -q "query terms" -m 5 -r us-en       # region
```

| Flag | Meaning |
|---|---|
| `-q` | query (required) |
| `-m` | max results |
| `-t` | time limit: `d`, `w`, `m`, `y` |
| `-r` | region, e.g. `us-en` |
| `-o` | output format, e.g. `json` |

Notes:
- A shell install does not make the package importable in a separate code-execution runtime, and the reverse. Check the runtime you will use.
- In Python, `max_results` is keyword-only: `DDGS().text("q", max_results=5)`.
- It may throttle after rapid requests or return nothing from some cloud IPs. Wait, rephrase, or switch providers; do not hammer.
- Install only when this path is actually needed: `pip install ddgs`.

## Feeds before HTML

For release notes, changelogs, blogs, newsrooms and forum categories, a feed is cheaper and more stable than scraping the page.

```bash
python3 scripts/feed.py read https://example.com/ --limit 10           # discovers the feed behind a page
python3 scripts/feed.py read https://example.com/feed.xml --since 2026-09-01 --json
python3 scripts/feed.py discover https://example.com/
```

| Source | Common feed URL pattern |
|---|---|
| Code hosting releases, commits, tags | `https://<host>/<owner>/<repo>/releases.atom`, `.../commits/<branch>.atom`, `.../tags.atom` |
| Blog platforms | `<site>/feed`, `<site>/rss/`, `<site>/atom.xml`, `<site>/index.xml` |
| Preprint categories | the category RSS URL from the index's listing page |
| Video channels, podcasts | the channel or show feed URL advertised on its page (`discover` finds it) |

Cite the entry link, not the feed URL. Feed summaries are often truncated: fetch the entry link for full text.

## Troubleshooting

| Problem | Likely cause | Action |
|---|---|---|
| `SEARXNG_URL` unset | no instance configured (environment or `search.searxng_url`) | use the built-in tool; offer self-hosting (`local-selfhost-stack`) only if the user wants it |
| HTTP 429 from SearXNG | instance limiter | wait, or relax the limiter for loopback clients in the instance settings |
| HTTP 403 from SearXNG | JSON format disabled | enable `json` in the instance settings |
| connection refused / timeout | instance down or wrong URL | fall back to the built-in tool |
| `ddgs: command not found` | package missing in this shell | use another path, or install it when this engine's results are specifically wanted |
| empty results everywhere | query too narrow or wrong terms | broaden: drop the most restrictive term, try synonyms |
| feed returns HTML | URL is a page, not a feed | let `feed.py read` discover it, or check `/sitemap.xml` |
| 403 on a feed | host blocks non-browser clients | use the unreachable page ladder in SKILL.md step 6 |
