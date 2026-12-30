---
name: conversion-copywriting
description: "Write or edit conversion copy for landing, home, pricing and feature pages: headline, hero, CTA, value proposition, tagline; seven-sweep edit, expert panel score, copy refresh. Copy only, not CRO tests. Türkçe: dönüşüm metni, satış sayfası metni, başlık ve CTA yaz."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Conversion Copywriting

Write new conversion copy or improve existing copy for pages that must persuade (home, landing, pricing, feature, about), with every claim tied to real proof and every edit tied to a reason.

Two modes share one knowledge base: **Write** (new copy from context) and **Edit** (seven focused sweeps over existing copy). High-stakes copy adds an expert panel score; aging pages get a refresh-or-rewrite decision.

## When to use

- A headline, hero, value proposition, tagline, section copy or CTA for a web page.
- Existing page copy reads weak, wordy, generic or unconvincing: "improve this copy", "tighten this", "review my landing page copy".
- A launch, pricing or high-traffic page needs a quality gate before going live.
- Checking that ad, landing page and email claims say the same thing.
- An outdated page needs a refresh plan.

## When not to use

- Page structure, forms, signup flow or other CRO fixes, and A/B test design: `conversion-optimization`, `experiment-program`.
- Ad copy and RSA headlines: `ad-creative-studio`. Cold email: `cold-outreach`. Lifecycle email flows: `lifecycle-messaging`. Social posts: `social-post-writing`. A full multi-channel launch pack: `multichannel-campaign-pack`.
- Blog posts, guides, newsletters: `long-form-writing`. Interface microcopy (buttons inside the product, errors, empty states): `ux-microcopy-plain-language`.
- Only removing AI-writing tells: `ai-writing-pattern-editor`. The offer itself (pricing, bonuses, guarantees): `pricing-and-offers`. Title tags and meta for ranking: `page-seo-review`.

**Composition:** Stage 2 (drafting) of the [writing quality chain](../../../skills/ai-writing-pattern-editor/references/writing-quality-chain.md); the copy tell list here is drafting guidance, and the single cleanup pass afterwards belongs to `ai-writing-pattern-editor`.

## Requirements

- None. Optional: `python3` (standard library) for `scripts/readability_scorer.py`. Its Flesch, passive-voice and adverb metrics are calibrated for English; for other languages run it with `--lang other` (sentence and filler statistics only). Script paths are relative to this skill's folder.

## Inputs

- The context file `.agents/product-marketing.md` (built by `brand-product-context`). Read it first; if it is missing, ask in one message only for what this task needs.
- Page type and the ONE primary action visitors should take.
- Audience and awareness: traffic source (ads, organic, email), what visitors already know.
- Proof available: numbers, testimonials, case results, logos, guarantees, with sources.
- Edit mode: the existing copy, its goal, known issues, whether it is new or a refresh.
- Optional: a voice profile from `writing-voice-profile`; the rejection patterns file `.agents/copy-patterns.md`.

## Mode selection

| Request | Mode |
|---|---|
| New page, section, headline, CTA, tagline, value proposition | Write |
| Existing copy to improve, tighten, proofread | Edit |
| "Review" or "audit" without rewriting | Edit, findings only |
| Page is outdated (stale stats, changed product, falling traffic) | Edit plus refresh decision |
| Launch, pricing, high-traffic page | Write or Edit, then expert panel |

## Steps: Write mode

1. **Load context and pass the positioning gate.** From the context file or the brief, fill: "For [audience] who [situation], [product] is the [category] that [unique value]. Unlike [alternative], it [differentiator]." If any slot is empty, stop and get it (or run `brand-product-context`) before producing a deliverable. All copy flows from the positioning and the angle.
2. **Gather what the context file lacks:** page purpose and primary action, audience problem and objections, the customer's own words for the problem, differentiation, transformation, proof, traffic source.
3. **Pick the structure.** Choose a page template from [references/copy-frameworks.md](references/copy-frameworks.md) (compact landing, varied long page, B2B, launch, homepage, pricing, feature, about). Build the hero as a transformation: current discomfort, better vision, path to action.
4. **Draft headlines.** Generate candidates with the formulas, then filter each through the "Now you can..." test: prefix the line with "Now you can"; keep it only if the result is both compelling and true. Check the perception gap: would the same line read as a red flag to the other segment (startup versus enterprise)?
5. **Write the sections.** One idea per section; benefits over features (add "which means..." after each feature); specific over vague; customer language over company language; simple, active, confident, honest. Use transitions from [references/natural-transitions.md](references/natural-transitions.md) sparingly. Obey the No AI tells rule below.
6. **Write the CTA:** [action verb] + [what they get] + [qualifier if needed], for example "Start my free trial", "Get the complete checklist", "See pricing for my team". One primary CTA per page, email or post. Avoid "Submit", "Sign up", "Learn more", "Click here".
7. **Handle proof honestly.** Use only proof from the context file or the user. Where proof is missing, insert `[PROOF NEEDED: kind of proof]`; where a number is missing, `[NUMBER NEEDED: what]`. Never invent statistics, testimonials, customer counts, logos or ratings.
8. **Deliver in this format:**
   - Page copy by section: headline, subheadline, CTA, section headers and body, secondary CTAs.
   - Annotations for key choices: why, and which principle.
   - Alternatives: 2-3 options for the headline and the primary CTA, each with a one-line rationale.
   - Hook options when an opening paragraph exists: three variants (bold claim, short story, sourced data point), each with why it works. Skip the data variant if no sourced number exists.
   - Optional meta: page title and meta description.
   - Open gaps: every `[PROOF NEEDED]` and `[NUMBER NEEDED]` listed for the user.
9. **Self-check** with the Edit quick pass, the AI-tell self-check ([references/ai-tells.md](references/ai-tells.md#self-check-every-draft-before-delivering)) and the cross-channel check below before delivering. For high-stakes pages run the expert panel.

## Steps: Edit mode

1. **Load context and ask** what is missing: goal (awareness, conversion, retention), desired action, known issues, available proof, new or refresh. Without a goal and an action, do not start the sweeps.
2. **Baseline (English copy):** `python3 scripts/readability_scorer.py --file before.md --json > before.json`.
3. **Run the seven sweeps in order**, looping back after each one ([references/seven-sweeps.md](references/seven-sweeps.md)):

   | Sweep | Focus | After it, re-check |
   |---|---|---|
   | 1 Clarity | Can the reader understand it? Rule of one, you rule | - |
   | 2 Voice and tone | Consistent sound, matches context file and voice profile | 1 |
   | 3 So what | Every claim answers "why should I care?" | 2, 1 |
   | 4 Prove it | Every claim supported; missing proof flagged, never invented | 3, 2, 1 |
   | 5 Specificity | Concrete numbers, timeframes, examples (real ones only) | 4-1 |
   | 6 Heightened emotion | Reader feels the before state and wants the after | 5-1 |
   | 7 Zero risk | Friction, objections and trust near the CTA | 6-1 |

4. **AI-tell check** after the sweeps, on every edit ([references/ai-tells.md](references/ai-tells.md)). Fix every Ban pattern (contrast reveal "not X, it's Y", negation list, trailing pile-on, self-answered question, colon reveal, stock opener or phrase, em dash in short copy) and keep fragments and lists of three to one each per section. Return to the facts and rewrite from them; a synonym swap creates a new tell. Where the fact is missing, write `[NEED: ...]`, never invent it. Leave alone FAQ questions, one "No card required" by the CTA, a list of three when there are three features, and a comma clause that adds a new fact.
5. **Quick pass** for small jobs instead of all seven sweeps: word level (cut weak intensifiers and filler, replace jargon using [references/plain-english-alternatives.md](references/plain-english-alternatives.md)), sentence level (one idea, mostly 25 words or fewer, front-loaded), paragraph level (one topic, 2-4 sentences on web).
6. **Present findings sweep by sweep, bottom line first.** Each finding: what is wrong, why it hurts conversion, the proposed edit. Tag each: clear improvement, judgment call, or needs author input. The author decides; repeat until a full pass finds nothing new. Prioritize by conversion impact, not writing preference. Flag early without being asked: no stated goal, features outnumbering benefits about 2:1, superlatives without proof, a vague or buried CTA.
7. **Cross-channel consistency** when several assets exist: ad claims match landing page claims; email subject matches email body; the same offer, numbers and guarantee everywhere; one primary CTA per asset.
8. **Refresh decision** for aging pages with the matrix in [references/content-refresh.md](references/content-refresh.md): light refresh, refresh, refresh plus voice rewrite, or full rewrite.
9. **Re-score:** `python3 scripts/readability_scorer.py --compare before.md after.md` must exit 0 (no regression).

## No AI tells

A reader who spots a machine-written tell doubts the claims around it. In Write and Edit mode alike: no contrast reveals ("It's not X, it's Y"), no negation lists ("No X, no Y, no Z"), no clause trailing after a finished claim, no self-answered questions or colon reveals, no stock openers ("In today's fast-paced world", "Whether you're X or Y", "Say goodbye to"), no em dash in headlines, subheads, CTAs, ads or subject lines. Replace vague words with the fact they stand for (robust becomes the uptime or failure case it handles, seamless becomes the real setup time) instead of swapping synonyms. Full list, caps and rewrites: [references/ai-tells.md](references/ai-tells.md).

## Expert panel (high-stakes copy)

Always for launch, pricing and high-traffic landing pages; recommended for sales pages and email sequences; skip for small edits. Assemble 3-5 personas for the copy type (for example conversion copywriter, UX writer, target customer persona from the context file, brand strategist), score 1-10 each with specific critiques, revise the lowest areas first, re-score. Pass: every persona 7 or higher and an average of 8 or higher, within three rounds; otherwise deliver the best version with the honest scores. Score personas in separate subagents when possible so they do not anchor on each other. Apply the learned rejection patterns from `.agents/copy-patterns.md` as point deductions before scoring, and add a pattern when the user rejects or overrides panel-approved copy. Details: [references/expert-panel.md](references/expert-panel.md).

## Saving files

Confirm the save location before writing any file (for example `copy/<page>.md`). Never overwrite the user's source copy in Edit mode; write the edited version next to it or show a diff.

## Verification

- `grep -n "PROOF NEEDED\|NUMBER NEEDED" <file>` output is reported; every remaining claim maps to the context file or user-supplied proof.
- Exactly one primary CTA per asset, following the action + outcome + qualifier formula.
- Each final headline has a written "Now you can..." check (compelling and true).
- The AI-tell self-check from `references/ai-tells.md` was run; any `[NEED: ...]` gap is listed for the author.
- English copy: `python3 scripts/readability_scorer.py --compare before.md after.md` exits 0; output pasted into the delivery note.
- Edit mode: the core message, stated in one sentence before and after editing, is unchanged.
- Panel used: final table shows every persona at 7+ and the average at 8+, or the honest shortfall.

## Pitfalls

- Clever over clear: if the reader has to decode the line, it fails.
- A wall of features without "which means...".
- Specificity by invention: "2,847 teams" is only better than "many teams" when it is true.
- Fixing everything in one pass; separate sweeps catch what a single read misses.
- Rewriting the author's voice in Edit mode; enhance, do not replace.
- Averaging two audiences into one bland page; segment instead.
- Copy-level hard bans: hollow superlatives ("game-changing", "revolutionary", "world-class"), fake urgency without a real deadline, hollow social proof ("thousands trust us"), bait-and-switch subject lines, copy that would work unchanged for any competitor.
- Treating panel scores as truth when the user disagrees; record the pattern instead.
- Fixing an AI tell with a synonym or a made-up number; go back to the real fact or mark `[NEED: ...]`.
- Flattening a formal brand voice into clipped fragments, which is its own tell.

## References

- [references/copy-frameworks.md](references/copy-frameworks.md): headline formulas, section types, page templates, "Now you can" test, hero spine, perception gap.
- [references/seven-sweeps.md](references/seven-sweeps.md): the seven sweeps in detail, common problems and fixes, QA checklist.
- [references/expert-panel.md](references/expert-panel.md): panels by copy type, rubric, thresholds, independent scoring, rejection patterns file.
- [references/content-refresh.md](references/content-refresh.md): refresh checklist, refresh versus rewrite, cadence.
- [references/ai-tells.md](references/ai-tells.md): AI-tell blacklist with caps, rewrites, replace-with-the-fact table and self-check.
- [references/plain-english-alternatives.md](references/plain-english-alternatives.md): plain word replacements and phrases to delete.
- [references/natural-transitions.md](references/natural-transitions.md): transitions by function and the ones to avoid.
- Script checks: `python3 -m unittest discover -s tests -v` from this folder.
