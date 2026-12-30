# Flashcards, reviews and quizzes

Protocol for the spaced-repetition part of a tutoring workspace. All card data goes through `scripts/flashcards.py`; in a workspace always pass `--file review/cards.json` (run from the workspace root).

```bash
S=<skill directory>/scripts
python3 "$S/flashcards.py" --file review/cards.json stats
```

## When to create a card

| Learner says | Do |
|---|---|
| "Remember that ...", "make a flashcard", "add this to my cards" | Create the card directly |
| States a fact during a lesson without asking for a card | Ask once: "Want me to add this to your review cards?"; create only on yes |
| Asks a question, gives an instruction, chats | Do not create cards |
| Finishes a lesson | Offer 2-5 cards for its key ideas; create the ones they accept |

Turning a statement into a card:

- The question tests recall of the key fact or idea; one fact per card.
- The answer is short and direct, leading with the answer itself.
- Use the workspace glossary's terms; collection = the lesson or theme (default `General`).

```bash
python3 "$S/flashcards.py" --file review/cards.json add \
  --question "What does progressive overload change over time?" \
  --answer "The demand on the muscle: load, volume or intensity" \
  --collection "0003-progressive-overload"
```

The script skips an identical question in the same collection, so a retried call does not duplicate.

## Review flow

```bash
python3 "$S/flashcards.py" --file review/cards.json due --limit 10
```

For each card, in order:

1. Show **only the question**. Wait for the learner's answer in their own words.
2. Grade it: **correct** (the key fact, however worded), **partial** (right track, core detail missing), **incorrect** (wrong or off-topic).
3. **Always reply with the result and the correct answer before anything else**, short and plain:
   - correct: `Correct. Answer: {answer}. Next review in 7 days.`
   - partial: `Close. Answer: {answer}. Missing: {what}. Next review in 3 days.`
   - incorrect: `Not quite. Answer: {answer}. Next review tomorrow.`
4. Record it: correct is `easy`, partial is `good`, incorrect is `hard`.

   ```bash
   python3 "$S/flashcards.py" --file review/cards.json rate --id CARD_ID --rating easy --user-answer "what they said"
   ```

5. Show the next question.

Never skip step 3, never reveal or hint at the answer while asking, and keep feedback neutral and brief (no long explanations unless the learner asks; a repeated miss is a signal to reteach in a lesson, not to lecture in the review). If nothing is due: "No cards due right now." plus the `next_due_at` from `stats`.

"Retire this card" at any point: `--rating retire`. Three consecutive `easy` ratings retire a card automatically.

| Rating | Next review | Easy streak |
|---|---|---|
| hard | +1 day | reset |
| good | +3 days | reset |
| easy | +7 days | +1; retired at 3 |
| retire | never | reset |

## Quiz from a text, page or video

Sources: text the learner pastes, a file in the workspace, a web page they point to (read it with the available fetch or browser tool), or a video transcript.

Video transcripts: with network access and the optional `youtube-transcript-api` package, `python3 "$S/fetch_transcript.py" "<video URL or id>" [--lang en]` returns up to 15,000 characters and a `source_id`. On `missing_dependency` or `transcript_unavailable`, ask the learner to paste the transcript or pick another source; install the package only with their agreement, in a virtual environment.

Generate five questions from the first 15,000 characters:

- Prioritise important, surprising or foundational facts; skip filler and details that need heavy context.
- Each question tests exactly one fact; clear wording; prefer What, Who, How many, Which.
- No true/false questions, no "date only" questions, no open "describe" or "explain" prompts.
- Each answer is under 240 characters and leads with the answer.
- Output a JSON array of exactly five objects with non-empty `question` and `answer` strings. Validate it; if it fails, regenerate once, then report the problem.

Store and run it:

```bash
python3 "$S/flashcards.py" --file review/cards.json add-quiz \
  --source-id "url:https://example.com/article" --collection "Quiz: {source title}" --questions - <<'JSON'
[{"question": "...", "answer": "..."}]
JSON
```

The script refuses a second quiz with the same `source_id` and returns the existing cards instead. Then present the questions one at a time as `Question 1/5: ...` and follow the review flow above for each answer.

## Housekeeping

- `list --collection X`, `stats`, `export --output review/cards.csv` (question, answer, collection; no header), `import --input file.csv --collection X`.
- `delete --id ID` and `delete-collection --collection X --yes` are irreversible: confirm with the learner first and offer an export.
- If the script reports that the card file cannot be read, stop and tell the learner; it never overwrites a damaged file.
