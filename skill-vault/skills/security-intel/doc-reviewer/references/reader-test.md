# Reader-test protocol

A reader test checks whether a document works for someone who has only the document. It catches what the author cannot see: assumed context, undefined terms, ambiguous steps and internal contradictions.

## Roles

- **Main session (grader):** knows the topic, writes the questions and the expected answers, grades the reader's answers, and decides what to fix. Keeps the expected answers private.
- **Reader subagent:** receives only the document text and the questions. No repository access, no conversation history, no author intent.

## 1. Write the questions (main session)

Write 5-10 questions a real reader would ask, in three groups:

1. **Discovery:** the words a reader would type to find this document ("how do I rotate the signing key", "what does the sync command do").
2. **Task:** questions the document must let the reader complete ("which command rebuilds the cache, and what output means it worked?").
3. **Limits and failure:** prerequisites, limits, what to do when a step fails, what is not supported.

For each question, write the expected answer and the section that should provide it. A question the document is not meant to answer does not belong in the set.

## 2. Run the reader

Spawn the doc-reviewer recipe in `reader-test` mode with only:

- the document text (pasted, or a path the subagent may read; nothing else from the repository)
- the questions

For long documents or several audiences, run one reader per audience with its own question set.

## 3. What the reader returns

Per question:

- answer
- supporting passage (heading or line)
- confidence (high, medium, low)
- what was ambiguous
- what knowledge the document assumed

For the whole document:

- "What in this doc might be ambiguous or unclear to readers?"
- "What knowledge or context does this doc assume readers already have?"
- "Are there any internal contradictions or inconsistencies?"

## 4. Grade and fix (main session)

| Reader result | Meaning | Fix |
|---|---|---|
| Correct, high confidence, cites the expected section | Section works | none |
| Correct but low confidence or cites the wrong section | Fact is present but hard to find or ambiguous | restructure or sharpen wording |
| Wrong answer | Missing or misleading fact | add or restore the fact |
| "Cannot answer" | Missing content or assumed context | add the content or link the prerequisite |
| Assumed knowledge listed | Hidden prerequisite | state it, define it or link it |
| Contradiction listed | Two passages disagree | decide which is true (code wins for behavior) and fix the other |

Then run a fresh reader again with the same questions. Reusing the earlier reader leaks the previous round's context.

## 5. Exit condition

The document passes when a fresh reader answers every question correctly from the text and the whole-document lists contain no new ambiguity, assumed context or contradiction.

## Notes

- Images are invisible to a text-only reader. If a step depends on a picture, the reader test will show it; add alt text that carries the information.
- The reader test does not verify accuracy against code; run audit mode for that.
- Finish with a human read-through. The author owns the document.
