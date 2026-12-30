# Plan limits, cache countdown and context forecast

Three optional segments of `scripts/statusline-cost-meter.py`. All read only the status JSON from stdin, the transcript file the harness names, and a small local cache file. No network, no subprocess, no credentials.

## Plan limits (on by default, hidden when absent)

The harness puts `rate_limits.five_hour` and `rate_limits.seven_day` in the status JSON for Claude subscription plans, each with `used_percentage` and `resets_at` (epoch seconds). The meter shows `5h 37% (resets 14:30) | 7d 85% (resets Fri 09:00)`.

| Rule | Detail |
|---|---|
| Colors | plain below 50, yellow from 50, red from 80 |
| Reset time | local time; `HH:MM` when the reset is today, else weekday and time. Formatted in Python, so macOS and Linux need no `date` flag difference |
| Absent field | the harness omits `rate_limits` on API keys, on the free plan and before the first response: the segment is hidden, never `0%` |
| Hide | `--hide limits` |

Do not fetch usage from any API and do not read the credentials store or keychain to get these numbers; the status JSON is the only source.

## Cache countdown (`--cache`, opt-in)

Shows `cache 3:41` until the prompt cache lapses, yellow in the last 60 seconds. After expiry: `cache expired`, and `cache expired: /compact before the next turn` when the last prompt was 100k tokens or more, because the next message would rewrite the whole prefix at the higher cache-write price.

Method: read the last 256 KiB of `transcript_path`, take the last main-chain assistant row (sidechain rows are subagents with their own prefix and are skipped) that has `usage`, and count `timestamp + TTL - now`. A row with no cache read or write shows `cache --`.

Accuracy: the row timestamp is when the reply was written, a little after the request started and the cache lifetime counts from the request start. The countdown therefore reads slightly long, by the generation time. Treat the last 30 seconds as already tight.

### TTL resolution

`--cache-ttl auto` (default) picks the first match:

1. `prompt_cache.ttl` in the status JSON, when the harness provides it
2. `FORCE_PROMPT_CACHING_5M` set: 5 minutes
3. `CLAUDE_CODE_PROMPT_CACHE_TTL` = `5m` or `1h`
4. `ENABLE_PROMPT_CACHING_1H` set: 1 hour
5. `rate_limits` present: 1 hour (a window at 100% means plan usage is exhausted: 5 minutes)
6. otherwise 5 minutes

`--cache-ttl 5m|1h` pins it. Not covered: the `promptCacheTtl` settings key and managed settings, which a status line script does not read; pin `--cache-ttl` if you set them.

Status: the order was cross-checked against the current README and `cache.ts` of the third-party mod (source commit in `_meta.json`), which cites the Claude Code prompt caching page (`code.claude.com/docs/en/prompt-caching#cache-lifetime`, Claude Code 2.1.242 or later) and confirms that the status JSON can carry `prompt_cache.ttl`; that is still second-hand, not a read of the official page. This order and the 1-hour default on subscriptions come from a third-party mod's documentation (checked against the Claude Code prompt caching docs only as that mod cites them), not verified against the current release. Before relying on it, check the current docs, or measure: `claude -p "hello" --output-format json` and read `usage.cache_creation` (`ephemeral_5m_input_tokens` vs `ephemeral_1h_input_tokens`). Verified in this skill: the arithmetic and the fixtures in `scripts/selftest.py`. Not verified: the account-to-TTL mapping.

Every request that reads the cache refreshes it for free, so an active session never reaches `expired`; the segment matters after a pause.

## Context forecast (`--forecast`, opt-in)

Shows `~N turns to 90%` (target set by `--compact-at`) from the average growth of the last samples of `context_window.used_percentage`.

- Samples are stored per session in `<cache-dir>/ctx-<session_id>.json` (last 8 distinct values, mode 600).
- Needs at least 3 distinct samples and a rising trend; otherwise hidden.
- A drop of more than 5 points (after `/compact` or `/clear`) clears the history.
- Yellow at 5 turns or fewer. It is a rough extrapolation: one large file read or tool output moves it by several turns.
- It does not know which source grew; for that, run session-token-usage-report on the transcript.
