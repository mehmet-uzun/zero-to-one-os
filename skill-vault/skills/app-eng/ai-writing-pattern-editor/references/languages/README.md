# Language packs

The catalog, the vocabulary tiers and the detector are calibrated for English. Word lists do not transfer word for word to another language; the *shapes* of the checks do.

## Without a pack

For text in a language that has no pack here, apply only the language-neutral checks and say so in Verification ("structural checks only; no language pack for <language>"):

- Leftovers from the chat and the draft (translate the idea, not the word list).
- Staging shapes: contrast frames, one-line closers, staged run-ups, arguing with no one, rhetorical questions answered at once, interpretive metadiscourse (asides telling the reader what to notice).
- The portability test: a sentence that could move unchanged to another company, product or subject is filler.
- Inflation that does not depend on vocabulary: significance claims, vague attributions, future-narrative closers, recap endings.
- Rhythm and structure: runs of same-length sentences, same-opener runs, uniform paragraphs, symmetric sections, announcement preambles, headings that hide the subject, bold-label lists, emoji headings, dash density.
- Source fidelity, protected content and the never-inject list apply in every language.

Do not run the English vocabulary tiers on other languages, and do not read the detector's word-based types (`tier1`, `tier2`, `transition`, ...) as findings there. Its structural types still describe the text.

## Pack format

A pack is `languages/<code>.md` (ISO 639-1 code). It must state its evidence level at the top (measured corpus, editorial, or mixed) and may contain only these sections:

1. **Conventions**: normative punctuation, quotation marks, numerals and typography for the language, with their standard named, kept separate from authorship signals. A departure is a register fix, not evidence.
2. **Leftovers**: chat and meta phrases in that language.
3. **Shapes to hunt**: how each English syntax template looks in this language.
4. **Vocabulary**: only words with measured or clearly documented overuse; mark editorial items as such.
5. **What to restore**: the underused human register in this language.
6. **Not signals**: features that look suspicious but are normal in the language.

A pack recalibrates the style step only; it never changes routing, scope or the editing contract. When a pack and the English catalog disagree for text in that language, the pack wins. Rules that the `prose-lint-hook` guard enforces for a language carry the same language code in its rules file.
