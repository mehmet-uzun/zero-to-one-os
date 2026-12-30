# Interpretation: what findings can and cannot show

Use this when the user asks whether a text "was written by AI", what a score means, or wants findings for an academic-integrity, hiring, publication, disciplinary or attribution decision. The answer is an assessment of evidence, never a verdict.

## Ground rules

- Findings are writing-quality signals, not proof of authorship. The patterns are more common in model output, and people produce them too: under deadline, in an unfamiliar genre, in a second language, in technical registers that compress vocabulary by design, or after running text through an editor that curls quotes and fixes spacing.
- Published audits of commercial and open-source detectors report false-positive rates above half for non-native English writers and very high misclassification on some open-source tools, and adversarial paraphrase removes most of what detectors catch. Pattern lists inherit all of those limits.
- Never convert a score, label or pattern count into a probability that a person used AI, cheated, or was dishonest. Never invent confidence values.
- Keep four kinds of evidence separate in the answer: deterministic detector output (only if the command actually ran), model-only editorial observations, facts the user supplied about context, and evidence not yet available.

## Workflow

1. Normalize before matching. Zero-width characters and Cyrillic or Greek lookalike letters inside Latin words are bypass tricks that defeat exact matching; the detector strips them and reports `normalization-flag` with counts. Report the counts as an observation about the text's processing history, not about who wrote it. A single stray zero-width character from a word processor means little; word joiners next to URLs are typesetting.
2. Collect signals. Run the detector when node is available (`node scripts/detect.js --file <path> --source-mode rendered-markdown`) and report its score, label, `document_classification` and issue types exactly as produced. Otherwise say the detector did not run and audit with the catalog, labeled model-only.
3. Explain the strongest signals and the innocent explanations each one has:
   - Tier 1B clarity words, formal connectives, clean grammar: ordinary professional and second-language writing.
   - Curly quotes, em dashes, Oxford commas: editor defaults and house styles; dash rates vary by model release in both directions.
   - Uniform rhythm and low vocabulary diversity: narrow topics, reference genres, translation, templates.
   - Bullet-heavy structure: required templates, slide-ware, ticket fields.
   - Chat leftovers, citation markup tokens and AI-tool URL parameters are the exception: they show that a chat tool touched the text's pipeline (copy-paste), still not who wrote the surrounding prose or how much.
4. Account for context the user can supply: genre and venue, the writer's language background, the writer's earlier work (a baseline beats any generic list), editing tools in the workflow, time pressure, whether text predates late 2022.
5. For consequential decisions, point to evidence that actually bears on the question: drafts and revision history, version control or document history, notes and sources, a conversation with the writer about the content, task-specific process evidence. A pattern list is the weakest item in that set.
6. If the user wants fresh signals and none were collected, offer to run detect mode; do not run it silently inside an interpretation.

## Reading detector output

- `score` (0 to 100) is a weighted count of distinct findings scaled by length; `label` buckets it (Clean, Minimal, Some, Moderate, Strong, Heavy). It is not a probability.
- `document_classification` (`HUMAN_ONLY`, `MIXED`, `AI_ONLY`, `UNSCORED`) is a hand-tuned heuristic biased toward false negatives. `UNSCORED` means the scan was declined (empty, under 10 words, over 10,000 words, or unsegmented script such as Chinese or Japanese); it is not a human verdict.
- `class_probabilities` are hand-tuned, not calibrated on labeled data. Do not quote them as probabilities.
- Style-only types carry zero authorship weight by design: `em-dash`, `emotional-flatline`, `unnecessary-hyphenation`, and Tier 1B (`tier1-clarity` is weighted like Tier 2 and excluded from the dense-vocabulary signal).

## Output

```text
What the text shows: <deterministic findings, quoted, with tool status>
What it may suggest: <cautious reading, including the most plausible innocent explanations>
What it cannot establish: <authorship, intent, proportion of AI use, dishonesty>
Evidence status: detector executed | model-only; normalization counts if any
Evidence that would reduce uncertainty: <drafts, history, conversation, baseline samples>
Next step: <offer detect, rewrite or nothing; no automatic edits>
```
