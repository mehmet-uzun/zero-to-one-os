# Writing quality chain

The order in which written content passes through the writing methods, and the single owner of each stage. The aim: every stage runs once, each cleanup or scoring tool does one job, and no two steps undo each other. A method that produces or reviews prose points here instead of copying a pattern catalog.

## Stages and owners

| # | Stage | Owner in this repository | Input, output |
|---|---|---|---|
| 1 | Voice and context | `writing-voice-profile` (person or brand voice), `brand-product-context` (product facts, audience, claims, banned words) | Samples or a brief in; a validated voice profile and a context file out. Built once, reused by every later stage |
| 2 | Drafting | the drafting method for the format: `long-form-writing`, `conversion-copywriting`, `ux-microcopy-plain-language`, `scientific-writing`; social posts with the social cluster's `social-post-writing` | Brief, voice profile and context in; a draft out. Each drafting method follows its own "no AI tells" rules while drafting; that is prevention, not the cleanup pass |
| 3 | AI-pattern cleanup | `ai-writing-pattern-editor` (this skill), exactly one pass | Draft in; cleaned draft and the four-item report out. Detect mode before edit mode when auditing |
| 4 | Voice conformance scoring | the `voice-guardian` agent (brand voice card, 0-10 score, correction list); `content-publish-reviewer` for the full independent pre-publish review; `simulated-reader-test` when a draft still reads hollow | Cleaned draft in; score and line-level corrections out. Scorers never rewrite; the writer applies the corrections |
| 5 | Deterministic gate | the `prose-lint-hook` guard, when enabled | Every written file and sent message; warn or block on hard tells and meta leftovers |
| 6 | Localization | `translation-localization` | Approved source in; target-language text out. Cleanup then runs once per target language with that language's pack (stage 3 again, on the translation only) |

Before publishing, `claim-verifier` checks claims and a publishing method takes the approved text; those are outside this chain.

## Rules

1. **One cleanup pass per text.** Never run two cleanup passes, or two cleanup tools, on the same text. A second pass re-edits the first one's output and sands the voice flat. If the result is still weak, recommend recreate mode or a redraft; do not stack passes.
2. **Cleanup before voice scoring.** Score the cleaned draft, so the score sees the text that ships and cleanup cannot undo a voice correction afterwards.
3. **Applying the voice never reintroduces patterns.** Voice corrections from stage 4 are applied by the writer with the editing contract of `../SKILL.md` (never-inject list, source fidelity). After corrections, a detect-mode re-scan of the changed lines only is a check, not a second cleanup pass. A voice whose validated samples use a pattern keeps it at the sample's rate.
4. **Turkish text uses the Turkish pack**, not the English word lists: `languages/tr.md` plus the language-neutral checks. A language without a pack gets structural checks only, and the report says so.
5. **Detect before edit when auditing.** An audit or a doubtful draft gets a detect-mode report first; edits follow only inside the scope the user then authorizes.
6. **Each stage names its owner once.** A drafting or scoring method links to this file rather than carrying its own copy of the pattern catalog; its own short format-specific tell list (for example conversion copy) stays as drafting guidance.

## One owner per environment

Other installed skills or plugins may also clean AI patterns (a personal humanizer, a plugin's own platform humanizer, a skill with its own language patterns). Do not chain them with this skill. Choose one owner of the cleanup job per environment:

- Record the choice in the router ownership file (schema `docs/reference/ownership.schema.json`): one rule whose `grup` lists every cleanup skill present, `sahip` names the chosen one, `terim` lists the job terms (humanize, de-AI, AI kalıbı temizle), and an `alt_isler` entry gives a narrower owner where one exists (a platform-specific humanizer for that platform's posts, a language-specific one for that language). `durum` starts as `audit-tek`; only fresh `eval` evidence makes the rule `kanitli`.
- Workflows that call a cleanup step read the owner from the profile key `writing.humanizer` (default `z2o-os:ai-writing-pattern-editor`). Point that key at the same owner as the ownership rule.
- Whoever owns stage 3 owns it for every format in that environment. The other cleanup tools stay installed but are not called as a second pass.

## Which stage or mode

| Situation | Stage and mode |
|---|---|
| New text from a brief | Stage 1 if the voice or context is missing, then stage 2; stage 3 rewrite mode on the draft |
| Existing text "sounds like AI", fix it | Stage 3 rewrite mode (pasted text) or edit mode (named file), one pass |
| "Is this AI?", flag only, or an audit | Stage 3 detect mode; edit only after the user picks findings |
| Text already cleaned by another cleanup tool | No stage 3; go to stage 4 or 5. Report residual tells instead of re-editing |
| Brand content before publishing | Stage 3 once, then `voice-guardian` score; apply its corrections, re-scan changed lines in detect mode |
| Full independent pre-publish review | `content-publish-reviewer`; fixes go back to the main session, one cleanup pass at most |
| Instagram caption or Reel script | Stage 3 with `domains/instagram-captions.md`; caption fold and hashtag checks stay with the social drafting method |
| Turkish text | Stage 3 with `languages/tr.md`; no English vocabulary tiers |
| Translated text | Stage 6, then stage 3 once on the target language with its pack; the source is not cleaned again |
| Gate warning from the hook on a write | Fix the reported line in place; it is not a new cleanup pass over the whole text |
| Heavy draft (detector score over 40) | Stage 3 recommends recreate mode or a redraft from stage 2; never a second patch pass |
| Mostly machine-written draft that must still meet a brief (length range, channel limits, a page that has to sell) | Rebuild, not cleanup: list the verified facts, redraft with the stage 2 method for the format (or the environment's rewrite owner, see below), then stage 3 in detect mode only. In-place cleanup keeps facts but can leave the text far under the brief |

## Splitting the job inside one environment

Cleanup tools differ in what they are good at, so the ownership rule can split the job instead of picking one tool for everything:

- **Rewrite to a brief** (humanize, "sounds robotic, rewrite it", a draft that is mostly machine-written): the tool that rebuilds from a fact list and meets the target. Measure it on your own texts before making it the owner.
- **Detect, audit, score, gate, in-pipeline cleanup after a drafting stage**: this skill. It is the one with the deterministic detector, the preservation validator and the `prose-lint-hook` catalog; its minimal-edit contract is the right default after a drafting stage that already met the brief.

Record the first as `sahip` and the second as an `alt_isler` entry with detect and audit terms (tespit et, denetle, "AI mı yazdı", detect, audit, score). Keep `writing.humanizer` on this skill for workflows, because their drafting stage already meets the brief.
