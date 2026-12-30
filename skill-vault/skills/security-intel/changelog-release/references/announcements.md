# Release notes for readers and announcements

Read when the user wants release notes for an audience (customers, adopters, the team) or an announcement on another channel. Posting anything outside the repository is the user's action or needs explicit approval of the exact text.

## Pick the audience and the channel

| Audience | Channel | Tone |
|---|---|---|
| Existing power users | changelog, in-app note | terse, factual, links |
| Engineers adopting an API | release notes, developer blog | examples, migration steps, version pins |
| Prospective customers | landing page, marketing post | problem then solution, verifiable claims |
| Broad audience | social post, newsletter | one-sentence pitch and a link |
| Internal team | team chat post | what changed, whom to contact if it breaks |
| Executives, owners, funders | short summary, status email | business impact first, numbers, risks; no implementation detail |

One release often needs several write-ups; write each for one audience, do not blend.

## Every write-up opens with

1. **What changed**, in one sentence in the user's vocabulary.
2. **Who it affects**: which role or use case.
3. **What to do**: migrate now, opt in, or no action needed.

## External and internal notes for the same release

- **External**: a two to three sentence summary of what matters most, then Breaking changes (with "Action required"), New features, Fixes, Security (no exploit details), Deprecations (timeline and replacement), Known issues with workarounds.
- **Internal**: the same structure plus PR or issue references, authors as `@username`, and stats (items, PRs merged, contributors), and open follow-ups with an owner.

When no issue tracker or platform API is available, build both from `git log <prev-tag>..<tag>` and the merged PR list.

## Channel templates

**Changelog entry**: the Keep a Changelog section, terse, one line per change with a PR link.

**Release notes for adopters**: the changelog plus a migration guide with before and after code, a compatibility table (versions, runtimes, platforms), known issues, acknowledgements.

**Developer blog (300 to 800 words)**: a hook paragraph with a real scenario, three to five new things each with one example, an upgrade paragraph, one sentence on what's next (no promised dates).

**Executive summary (under 200 words)**:

```markdown
## Release <version>, <date>
**Impact:** <one sentence: what the business or the user gets>
**Top changes:**
1. <change> - <business effect>
2. <change> - <business effect>
3. <change> - <business effect>
**Numbers:** <features, fixes, breaking changes, contributors; each with its source, e.g. git log <prev-tag>..<tag>>
**Risks and open items:** <breaking change, migration, known issue, owner>
**Next:** <one line, no promised dates>
```

Pick the three changes by user or business effect, not by size of diff. A release with nothing in a section says "None".

**In-app note**: one sentence, one link.

**Social post**: one sentence, one link, one image or short clip. If it needs a thread, write a blog post instead.

## Rules

- Lead with the user: "You can now export to CSV" beats "We added CSV export".
- Numbers with their method beat adjectives.
- Prefix breaking changes with `Breaking:` and repeat that prefix in every channel.
- Date every post; link the migration path explicitly.
- Avoid filler ("we are excited to announce"), mixed user-visible and internal items, unverifiable claims, and pre-announcing unshipped work.

## After publishing

- The changelog is committed alongside the release.
- Post dates match the actual ship date; all links work (tag, PRs, docs sections).
- Breaking changes also appear in the upgrade guide, not only in the post.
- The internal team hears about it before the public post goes live.
