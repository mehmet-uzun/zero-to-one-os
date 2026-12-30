# Why numbered ledger ids (grounding basis)

Design notes for anyone changing the citation instructions or the ledger
mechanics. The wording in SKILL.md is not arbitrary.

## The structural trick

Hallucinated citations happen when a model reconstructs a URL from memory. If
the only thing the model has to emit is a small integer it was handed at
retrieval time, there is nothing to reconstruct: a wrong id is detectable
(it is not in the ledger) and a wrong URL is impossible (the model never types
one; `render` does). This is why the ledger, not the prose, owns the locator.

Consequence: **register at retrieval, render mechanically.** Any workflow that
lets the model type a URL into the Sources block gives the guarantee back.

## Cite while writing, not after

ALCE (arXiv:2305.14627) evaluates attribution for LLM answers and finds that
generating citations during composition, from numbered retrieved snippets,
produces materially better attribution than post-hoc citation insertion.
Post-hoc attribution invites the model to find a source that plausibly matches
a sentence it already wrote, which is exactly how a citation ends up
supporting something the page does not say.

Hence: cite per supported sentence, inline, as the sentence is written. Never
a citation dump at the end of a paragraph or document.

## Verbatim quotes ground claims

WebGPT (arXiv:2112.09332) collects verbatim quotes at browse time and composes
answers from them. The practical rule: when a claim carries a figure, date,
name, or quantity, take it from the source's own words rather than
paraphrasing from a summary of a summary. Each summarization hop is a chance
for a number to drift.

## Source kinds

A citation is only as checkable as its route. A web page, a remote tool (MCP)
result, a local file, a database query and an archived snapshot are verified
in different ways, so the ledger records the kind and the render prints it.
Archived copies carry their capture date because the live page may have
changed since.

## Three-count audit

`stats` reports queries sent, sources received and sources cited. A large gap
between received and cited is normal; a cited count higher than what the
retrieval could have produced, or zero queries for a cited answer, means the
citations were not produced by retrieval.

## Formatting conventions

These are the conventions answer engines have trained readers to expect:

- Marker directly after the terminal punctuation, no space: `water.[1]`
- Each id in its own brackets: `[1][2]`, not `[1, 2]`
- At most 3 ids per sentence; beyond that the citation stops identifying which
  source carries the claim
- Never cite a source not actually consulted
- Query classes that should not be cited (translation, creative writing,
  casual chat) are exempted by instruction, not by a separate classifier

Answer engines often hide raw URLs behind source cards. A chat reply or a
written file has no such layer, so the ledger renders the id to locator list
explicitly instead.
