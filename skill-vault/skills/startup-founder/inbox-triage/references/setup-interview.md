# First-run setup interview

Run only when the KB is missing, or the user asks to reconfigure. Ask one question per turn, and with each question say why you ask. Prefer multiple choice. Ask in dependency order. Write each section's file as soon as the section ends, so a dropout leaves a usable partial KB. About 25 to 31 questions in total; hard ceiling 35 including clarifications. After the confirmation step, do not reopen the interview; re-running is the only way to change it.

Skip logic: if section 1 shows no pitch or opportunity mail, skip section 4 entirely (about 6 questions) and do not create `evaluation-framework.md` or `rate-card.md`. If the user says "skip this", honor it and mark the gap `[needs follow-up]` in the file.

| Section | Questions (one at a time) | Writes |
|---|---|---|
| 1 Big picture | role and business in 1 or 2 sentences; top 1 or 2 inbox categories; rough volume split; which address(es) to cover; run frequency (once daily, 2x, 3x, on demand); who else manages email | nothing yet; note whether pitches are a category |
| 2 Categories | show a proposed 5 to 7 category taxonomy (new opportunities, active conversations, action required, financial, important/personal, informational, ignore) pre-trimmed to section 1; does it match (yes / mostly / no); missing categories; which category costs the most time per email | `email-taxonomy.md` |
| 3 Voice | register (formal, casual, in between); three pet peeves (these become forbidden tokens); sign-offs and phrases always used; persona (single, delegated, multiple); typical reply length; hard rules (never X, always Y); then ask for 3 to 5 real sent emails (see below) | `email-patterns.md` |
| 4 Evaluation (conditional) | first gut check on a pitch; three instant deal-breakers; three instant attractors; standard pricing or "no fixed pricing"; negotiation posture (firm, flexible, depends); VIP senders or domains | `evaluation-framework.md`, `rate-card.md` if pricing exists |
| 5 Blocklist | senders or domains to always skip; patterns always deleted; time-wasting companies, recruiters, newsletters | `blocklist.md` |
| 6 Current state | threads being tracked; overdue replies; deadlines with dates | `tracker.md`, empty `triage-log/` |
| 7 Report preferences | delivery format; detail level; what always goes first | appended to `email-taxonomy.md` |
| 8 Confirmation | list every file with one sentence; run `scripts/kb_check.py`; hand off; say first runs need oversight because the system learns from edits and overrides | none |

## Voice samples (highest quality input)

Ask after the self-description questions, not before. Users describe their voice unreliably; real sent mail shows actual openings, sign-offs, sentence length and register. Ask for 3 to 5 real sent emails that vary (a peer, an external party, a transactional one), separated by lines of `---`, saved to a scratch file. Reject emails written for the exercise and drafts that were never sent. Run:

```
python3 scripts/voice_sample_analyzer.py --samples-file <file> [--output json]
```

Put the result under `## Voice Patterns (Extracted from Samples)`. Self-described hard rules and forbidden tokens stay authoritative; extracted patterns are descriptive baseline. If the user declines samples, honor it once, rely on self-description, and write the `## Voice Calibration Status` block saying calibration may need iteration. Never derive forbidden tokens from samples. The analyzer is English-only surface stylometry; for other languages read the samples yourself and say so.

## Re-run

Detect the existing KB, ask per file replace, merge or skip, walk only the sections whose files are being replaced.
