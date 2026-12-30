# Platform adapters

## Principles
- Free path first; a paid extraction path only if its key is already defined in the environment AND the user approved the cost for this task.
- No third-party mirror or proxy servers for platform content.
- Private, deleted or login-only content is a hard stop; report it, try nothing else (an archived copy of a public deleted post may be offered to the user as an option).
- Never ask for a user's password or cookies. Platform app credentials (app-only, no user login) come from environment variables only and are never printed or logged.
- Cache: keep successful fetches under a working-directory cache for 24 hours keyed by `<platform>-<id>`; skip the cache for replies or threads (they age fast) and when the user asks for fresh data.

## Detect the platform from the URL
| Pattern | Adapter |
|---|---|
| `/r/<sub>/comments/<id>/...` on a Reddit-style forum | `adapters/forum_feed.py` (anonymous Atom feeds, optional app-only OAuth) |
| Public-API platforms (decentralized microblog posts, link-aggregator item pages) | Their documented public JSON endpoints through `safe_fetch.py` |
| Platforms with heavy anti-bot protection | Preview text through the page's public share or embed metadata if available; otherwise report that full data needs an official API or the user's own export |

## forum_feed.py
```bash
python3 references/adapters/forum_feed.py doctor
python3 references/adapters/forum_feed.py sub NAME --sort hot --limit 15
python3 references/adapters/forum_feed.py search "query" --sub NAME --sort new
python3 references/adapters/forum_feed.py thread URL --limit 40
python3 references/adapters/forum_feed.py user NAME --limit 10
python3 references/adapters/forum_feed.py --json search "query"
```
- Default backend is the public Atom feeds: no account, no login, no cookie. Roughly one request per minute per IP; on a 429 the script waits for the reset header (bounded) and retries once. A second 429 means the task needs the optional app registration, not a retry loop or a proxy.
- Anonymous threads return the post and top-level comments, no scores or nesting. With a free script-type app registration (`REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET` exported in the environment) it switches to the app-only grant: about 100 requests per minute, scores, nested comments. It never acts as a user.
- Plan calls before making them (a five-call plan costs about five minutes anonymously); prefer one search-in-forum call to several listings; read thread bodies, not just titles; cite the permalink (`url` field).
- Do not fall back to `.json` or old-style hosts from datacenter IPs and do not spoof a browser user agent: both are blocked and spoofing is not allowed here.

## Normalized post schema
Return this shape for any platform; a field with no equivalent is `null`, never `0` (missing is not zero):
```json
{"platform": "", "url": "", "fetched_at": "", "source": "feed|public-api|rendered|paid-api",
 "author": {"handle": null, "name": null, "verified": null},
 "posted_at": null, "text": "", "media": [],
 "engagement": {"likes": null, "reposts": null, "replies": null, "views": null},
 "is_thread": false, "thread": [], "replies": []}
```
Media are URLs only; downloading media is opt-in. After the chain is exhausted, report which strategies were tried, why each failed and what would unlock more (an official API key, the user's own export).
