# Domain: PR replies, issue replies, review comments

Covers replies on pull requests and issues, code-review comments and discussion threads. Weight factuality, specificity and templatedness first; density and tone matter less at this length.

## Human baseline

Direct, specific, proportional. The answer is in the first sentence, the exact code or error is quoted, disagreement is plain, and "I don't know" or "won't fix" is said when true. Terseness is the norm. Read the thread and the maintainer's other replies first and match that register.

## Tells and fixes

| Tell | Fix |
|---|---|
| Praise or thanks opener by reflex: "Great catch!", "Thanks for the detailed report!" | Open with the answer; thank when it is warranted (first contribution, unusual effort) |
| Restating the question before answering | Delete; the thread already has it |
| A wall of bullets for a one-sentence answer | One sentence; length proportional to stakes |
| Hedged non-answers: "There could be several factors" | The most likely cause and the check that confirms it, or an honest "I don't know" |
| Boilerplate empathy: "I understand how frustrating this must be" | Ask for the repro detail you actually need |
| Sign-offs: "Hope this helps!", "Let me know if you have any questions!" | End at the content |
| "I'll look into this" when the fix is at hand | Do it, then link the commit |
| Every review comment shaped praise, issue, suggestion | Vary: some comments are one word ("nit: typo") |
| Re-explaining background the reader already has before the decision | Lead with the decision; keep only the fact that would change their mind |

## Rules

1. Answer first; reasoning after, only as needed.
2. Cite artifacts: `file.py:214`, the commit, the error text verbatim, the doc link.
3. Disagree with a reason and no apology wrapper ("This breaks the retry path, see #388").
4. Uncertainty stated cheaply ("not sure, does it reproduce on 2.4?").
5. Out of scope or won't fix: say so with one reason and a link to where it was decided.
6. Mark severity the way the repository does (blocking versus nit).
