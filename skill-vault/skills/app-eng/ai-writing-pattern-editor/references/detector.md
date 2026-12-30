<!-- slop-ok: this reference lists the tells and detector words it describes -->
# Bundled deterministic tools

All tools are local, read-only unless stated, and need node 18 or later. Nothing calls the network. Paths are relative to the skill directory. If node is missing, run the same checks by hand and label the result model-only.

| Script | Purpose | Exit codes |
|---|---|---|
| `scripts/detect.js` | Score text and list candidate findings as JSON | 0 analyzed, 2 usage or I/O error |
| `scripts/validate.js` | Preservation check between original and rewrite | 0 pass, 1 mechanical error (or residual growth under the default `error` policy), 2 usage |
| `scripts/normalize-quotes.js` | Marks pass for quotes and apostrophes | 0 success, 2 usage or I/O error |
| `scripts/check-style.js` | House-style mechanics from a JSON config | 0 clean, 1 hard violation, 2 tool error |
| `scripts/gate.js` | CI and pre-commit gate: findings per file against a threshold | 0 pass, 1 a file over threshold, 2 unscannable input |
| `scripts/rewrap-md.py` | Optional python3 helper: one sentence per line, 120 columns; stdout by default, `--write` keeps a `.bak` | 0 ok, 1 missing file, 2 usage |
| `scripts/patterns.js`, `scripts/markdown-prose.js` | Engine and Markdown masking used by the others | library |

## Detector

```bash
node scripts/detect.js --file draft.md --context general --source-mode rendered-markdown
node scripts/detect.js --file README.md --context technical
printf '%s' "$TEXT" | node scripts/detect.js --context personal
```

- `--context general|technical|marketing|personal`. Only `technical` changes behavior: it skips title-case headers and suppresses robust, comprehensive, seamless, ecosystem, leverage, facilitate, underpin, streamline.
- `--source-mode rendered-markdown` masks leading YAML frontmatter and HTML comments so unedited metadata is not scored. Use it for Markdown files.
- Always masked before scoring: blockquote lines, double-quoted spans, fenced and inline code (for hashtag and hyphenation rules), and author-marked ignore regions:

```markdown
<!-- ai-writing:ignore-start -->
A specimen of AI prose quoted on purpose.
<!-- ai-writing:ignore-end -->
```

- Declines to score (returns `UNSCORED`, score 0) under 10 words, over 10,000 words, and for unsegmented scripts (Chinese, Japanese).
- Output fields: `score`, `label`, `issues[]` (`type`, `text`, `severity` critical/high/medium/low, `suggestion`, `index` into the source), `stats` (word count, tier counts, context and source mode, masking counts, normalization counts), `document_classification`, `class_probabilities`, `confidence_category`, `highlight_sentence_for_ai` (sentence regions).
- Severity maps to the catalog tiers: critical P0, high P1, medium P2, low P3.

### Triage by score

The score measures pattern density, not authorship. Heuristic bands for deciding how much work a draft needs (human-ness = 100 minus score):

| Detector score | Meaning for the edit | Action |
|---|---|---|
| 0 to 20 | Light | Polish only: fix P0 and clear P1 hits, leave the rest |
| 21 to 40 | Moderate | Targeted fixes inside the authorized scope |
| over 40 | Heavy | Patch what is authorized and recommend recreate mode; rebuild only with the user's permission |

Before rewriting a heavy draft, mark the paragraphs that already read as human and keep them. After fixing, run the detector again: the score should drop. If it does not move, say so and look for substitution (a removed pattern replaced by its cousin) rather than adding more edits.

### Candidate matches versus findings

A detector hit is a candidate. Apply the catalog's context exceptions and pass conditions before calling it a finding, and keep deterministic hits and model-only observations in separate lists. Many catalog entries are judgment-only and have no detector type at all; their absence from the output is not a clean bill.

### Type map

| Detector `type` | Catalog section |
|---|---|
| `chatbot`, `sycophantic`, `cutoff-disclaimer`, `reasoning-artifact` | A. Leftovers |
| `ai-citation-markup`, `ai-utm-source`, `ai-placeholder` | A. Leftovers (fingerprints) |
| `negative-parallelism`, `negation-chain`, `performed-insight`, `lets-construction`, `rhetorical-question`, `novelty-inflation`, `crowd-contrast`, `interpretive-metadiscourse` | B. Staging |
| `significance-inflation`, `future-narrative`, `generic-conclusion`, `formulaic-opener`, `speculative-opener`, `launch-intro`, `dev-blog-boilerplate`, `vague-attribution`, `hollow-intensifier`, `real-actual-inflation`, `confidence-calibration`, `hedge-stack`, `false-concession`, `social-cta-closer`, `lingering-attention`, `emotional-flatline`, `template-phrase`, `filler`, `parenthetical-hedge` | C. Inflation |
| `em-dash`, `transition`, `uniformity`, `cross-para-burstiness`, `punct-distribution`, `fnword-trigram-entropy`, `low-ttr`, `fake-casual-prop`, `hashtag-stuff`, `unnecessary-hyphenation` | D. Rhythm |
| `formatting`, `bullet-np-list`, `title-case-header`, `smart-punct-signature` | E. Formatting |
| `tier1`, `tier1-clarity`, `tier2`, `tier3`, `tier3-phrase`, `tier3-phrase-cluster` | G. Vocabulary |
| `normalization-flag` | Zero-width and lookalike characters; see `interpretation.md` |

`em-dash`, `emotional-flatline`, `interpretive-metadiscourse` and `unnecessary-hyphenation` carry zero authorship weight on purpose; `tier1-clarity` is weighted like Tier 2.

## Preservation validator

```bash
node scripts/validate.js --residual-policy warn original.md rewritten.md
```

Errors (blocking): fenced code changed or count changed, YAML frontmatter changed, blockquote content changed, Markdown table content changed, inline code removed, URL removed or altered (AI tracking parameters are stripped from both sides first), file path removed, heading count or nesting changed. Warnings: heading text reworded (expected when fixing title case or emoji), numbers missing or added, more than 40% of words dropped, residual pattern count grew (under `warn`). It does not check meaning: facts, negation, uncertainty and user-authorized changes need a separate model-only review. Line endings are normalized before comparison.

Programmatic use: `const { validate } = require("./scripts/validate.js"); validate(original, rewritten, { residualPolicy: "warn" })` returns `ok`, `errors`, `warnings`, `preservation`, `quality` and `stats`.

## CI and pre-commit gate

```bash
node scripts/gate.js --glob "docs/**/*.md" --threshold 6 --context technical
node scripts/gate.js --json README.md CHANGELOG.md
```

Fails when any file has more deterministic findings than the threshold (default 6). It never uses the composite score. `--glob` expands through `git ls-files`, so run it inside a repository. The `prose-lint-hook` guard calls this script for its `deep` command when node is available.
