---
name: social-video-ideation
description: "Short-form and long-form video ideas from your own work and proof: first 3-second hook, talking points, script skeleton, shoot priority, episode slate, title and thumbnail packaging. Kısa video fikri, video kancası, senaryo iskeleti, başlık ve küçük resim paketi. Kurgu, footage ve üretim hariç."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Social video ideation

Plans video before production. The source is the person's current work and the proof they already hold. One question at a time produces net-new ideas from five evidence-backed lanes; each idea gets a five-second overlay hook understood in three seconds, exactly three talking points, a payoff that fully repays the hook and a mapped CTA. Scores rank what to record first, never views. Long video adds a 900-second spine and three packaging lanes. Claim-status rules and deterministic validators block unproven promises.

## When to use
- "What videos should I make", hook and script skeleton for a Reel, Short or TikTok, shoot priority, an episode slate for a long video, title and thumbnail packaging, turning an article or a recording into video ideas; a sales page video (VSL) or product demo script (`references/sales-video.md`).

## When not to use
- Editing, footage, rendering, voiceover, scheduling or uploading: production and publishing are separate steps needing explicit approval.
- Written posts: `social-post-writing`. Strategy and calendar: `social-strategy-calendar`. Post-publication analysis: the analytics skill of this cluster.

## Requirements
Python 3, standard library only; no network, nothing is uploaded or published. Run from this folder: `python3 scripts/idea_score.py --help`, `python3 scripts/episode_check.py --help`, `python3 scripts/beats.py --help`. Platform text limits: `references/platform_profiles.json`. Optional, never required: a video production skill, transcription and model APIs (paid; a transcript you already have works), an analytics skill for read windows after publishing.

## Steps
1. **Scope and context.** Name authorized sources, owner, channel, viewer, runtime and stop condition. Keep source systems read-only; never search unrelated accounts or conversations. Read supplied transcripts, briefs, analytics and prior content first.
2. **Interview, one question at a time** in the order of `references/intake-and-lanes.md`: outcome, viewer, owned proof, current work, claim boundaries, CTA map, available screens. Each question carries a recommended answer; press for numbers and mechanisms. If an essential field is missing return `needs_intake` with the next question; a provisional slate must be labelled.
3. **Inventory evidence.** For each candidate record viewer and outcome, visible artifact and demo path, claim status (achieved, estimate, anecdote, forecast, target, plan), proof pointer, freshness, privacy limits and what is missing (pickup, capture, redaction, validation). Never upgrade remembered results to verified.
4. **Generate net-new short-form ideas** across at least five lanes. Reject ideas without a viewer, proof path, payoff or filmable treatment. Write one overlay per idea (`references/hooks-and-scripts.md`; 26 named hook formulas in `assets/hook-formulas.json`, English and partial Turkish classifier), exactly three talking bullets, a complete payoff, one mapped CTA. Learn structure from references, never wording; unverified reference means "Reference needed", never an invented URL.
5. **Score and validate.** Save `ideas.json` (shape in `assets/ideas.example.json`), then `python3 scripts/idea_score.py ideas.json --history past.json --output ideas-scored.json`, `python3 scripts/idea_score.py ideas-scored.json --validate-only`, and `--table` for the output table. The validator rejects achieved claims without a proof pointer, anything other than three bullets, missing payoff, and flags duplicates of past ideas. Contract and rubric: `references/scoring-and-output.md`.
6. **Long video, when the material supports it.** Apply the show-and-tell gate, merge only ideas with one shared mechanism, viewer and payoff, build the 900-second spine and create exactly three packages (verdict, proof, utility) per episode: `references/long-video-spine.md`. Save `slate.json` (shape in `assets/episode.example.json`) and run `python3 scripts/episode_check.py slate.json --validate-only`. Separate `ready` from `repair` from `reroute`; a strong package never overrides missing proof.
7. **Time the chosen script.** One beat per line, then `python3 scripts/beats.py script.txt --target 30 --wpm 165 --output human` (save the JSON as `beats.json`). Fix every flag: a hook past 3 s, a beat past 4 s, three beats in a row with nothing concrete; decide the loop and target warnings aloud. Timings are a words-per-minute estimate; pass the speaker's own rate.
8. **Hand over.** Ranked table or slate, run of show, proof and pickup ledger, shoot order, at least three clip atoms per episode, and the evidence boundary: claims not yet safe to make. Recommend a recording order in one line. Stop; do not render, schedule or publish.

## Pipeline
Stage 2 of `social-content-system`: the chosen idea's `hooks.txt`, `script.txt` and `beats.json` go into the item folder and `hook.formula_id` into the item; for Instagram Reels the reel route of `instagram-playbook` packages it (on-screen cards, safe zones, cover, caption).

## Verification
- `idea_score.py` exit 0 (or listed warnings accepted) and the table has exactly the contract columns.
- Every number in a hook, bullet or title has a proof pointer or a visible caveat; every achieved claim names its pointer.
- `episode_check.py` exit 0 for every episode surfaced as ready; repair and reroute episodes are listed separately.
- No invented URL, metric, quote or customer detail; no private paths or names in public output.
- Shown scores are described as production priority, not forecasts.
- `beats.py` exit 0 for every script handed to production, or each remaining warning accepted; `python3 scripts/test_beats.py` passes.

## Pitfalls
- A hook the body never repays; failure stories that do not resolve into a mechanism.
- Padding a thin idea to reach 15 minutes instead of routing it to a shorter format.
- Combining unrelated proof points to hit a runtime.
- Treating a cover image as evidence of the whole video's pacing; copying another creator's wording.
- Publishing the same horizontal cut everywhere the same day.
- Asking five questions at once; interviewing past the point where the ranking would change.
- Treating a forecast, target or prototype as a measured result.

## References
- `references/intake-and-lanes.md`, `references/scoring-and-output.md`, `references/hooks-and-scripts.md`, `references/long-video-spine.md`, `references/claims-and-references.md`, `references/repurpose-to-video.md`, `references/sales-video.md`, `references/platform_profiles.json`
- Assets: `assets/ideas.example.json`, `assets/episode.example.json`, `assets/hook-formulas.json`
