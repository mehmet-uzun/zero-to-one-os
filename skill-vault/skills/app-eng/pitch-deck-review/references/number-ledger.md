# Numeric ledger and second read

Every number a founder sees in the review must trace back to a verbatim quote on a numbered slide. The model reads and decides what a figure means; the script checks what can be checked mechanically.

## 1. Deck text

One section per slide, numbered as the file numbers them:

```
## Slide 6
GMV of $493K in 2024, take rate 12%.
Speaker notes: ...
```

`Slide 6: ...` on one line also works. Text before the first marker is ignored. Produce it with the pptx method (slide text and notes) or the pdf method (text per page). Keep the founder's wording; do not fix typos.

## 2. Ledger

Start from a draft, then complete it by hand:

```
python3 scripts/reconcile_numbers.py --deck deck.md --json -o ledger.draft.json
```

Each figure:

| field | rule |
|---|---|
| `id` | unique, descriptive (`arr_traction`, `seat_price`) |
| `slide` | the slide the figure is printed on |
| `raw` | the figure exactly as printed (`$493K`, `₺12.345,67`, `40%`, `3.5x`). When a trailing letter is a unit and not a multiplier, spell it out: `200 metres`, not `200m` |
| `value` | full scale: `$493K` is `493000`, never `493`. The script rejects a value that disagrees with `raw` beyond its rounding |
| `quote` | the verbatim sentence or table row, including the words that say what the number is (`Net revenue $493K`, not `$493K`). A quote of only the figure is flagged `quote_not_identifying` because it matches anywhere |
| `metric` | the same key for every figure that should be the same quantity (`arr` on the traction slide and on the financials slide); this drives the contradiction check |
| `unit_kind` | `money`, `percent`, `multiple`, `count`, `duration`, `date` (optional; parsed from `raw` otherwise) |
| `currency` | `USD`, `TRY`, `EUR`; required for money without a symbol |
| `period` | `month`, `year` for rates; a monthly and an annual figure are never compared |
| `ref` | optional key into a reference numbers file (dotted path such as `unit.gross_price` or `monthly.11.cumulative` in a launch-unit-economics `numbers.json`, or an id in `{"figures": [...]}`) |

Record spelled-out counts too ("three design partners" is value 3, raw "three"). Leave out ordinals, slide numbers and years used as dates.

## 3. Second read (figure slides)

Slides whose numbers live in charts, tables or images are where text extraction fails and where a misread figure hides. For those slides:

1. List the slide numbers that carry figures; pass the numbers only.
2. Start a fresh subagent that has never seen the ledger. Give it the slide numbers and the rendered page images (pdf method renders pages; for pptx convert to pdf first) or, if no image exists, the deck text. It copies out every number, label, axis value, table cell and footnote verbatim, in the same `## Slide N` format, without summarising or correcting anything.
3. Save it as `second_read.md`. Do not give it the ledger, a figure from it, or a summary of it: the independence is the point.

A transcript made from the same extracted text only proves the quote exists in that text, not that the extraction matched the slide; say which kind you ran.

## 4. Run the check

```
python3 scripts/reconcile_numbers.py --deck deck.md --ledger ledger.json \
  --second-read second_read.md [--numbers founder/<slug>/numbers.json] [--locale tr] \
  --json -o reconciliation.json
```

`--locale tr` reads a bare `1.250` as one thousand two hundred fifty; any figure with `₺`, `TL` or `TRY` is always read the Turkish way. `--fail-on-conflict` exits 1 on a `fail` verdict (useful in a pipeline). Bad input exits 2 with a message.

### Statuses

| Figure `status` | Meaning | Action |
|---|---|---|
| `verified` | quote found on the stated slide, value agrees with raw | none |
| `wrong_slide` | quote found, on another slide (`found_on`) | fix the slide number |
| `quote_not_found` | quote is not in the deck text | re-copy the quote; a composed or summarised quote is dropped from the report |
| `missing_quote` | no quote | add one |
| `value_mismatch_raw` | value disagrees with raw (scale slip) | fix the value; never report the figure until fixed |
| `raw_unparsed` | raw holds no number | fix raw |

`second_read`: `confirmed`, `not_confirmed` (the blind transcript differs: look at the slide image), `not_covered` (slide not transcribed), `not_run`.

`comparisons[]`: pairs with the same `metric`; `match`, `rounding` (difference within the precision of the less precise raw, capped at 5%), `contradiction`, `not_comparable` (different currency, unit or period). Currencies are never converted by the script.

`reference_checks[]`: `match`, `rounding`, `mismatch`, `missing_ref`, `not_comparable`.

`unrecorded[]`: numbers in the deck text that no ledger figure on that slide covers; `summary.coverage` is the share covered. Add them to the ledger or note why they are not figures.

`numbers_consistent`: `fail` on a contradiction, a scale slip or a reference mismatch; `warn` on unverified quotes or a disagreeing second read; `pass` when at least one comparison ran and nothing disagrees; `not_applicable` when nothing could be compared. Use it as the rubric status of `numbers_consistent`.

## 5. Arithmetic the deck implies

The script compares figures that should be equal. Relations such as parts versus a stated total, revenue over volume versus a stated rate, buyer count x price versus a stated market, or a start and end value versus a stated growth rate are computed with Python, never by heart. Record each as a line in the report with the operand ids, the computed value and the stated value, and treat a difference beyond rounding as a contradiction.

## 6. Reporting rules

- Name each contradiction with both slides and both quotes.
- Do not show a figure whose status is `value_mismatch_raw`, `quote_not_found` or `missing_quote` as a deck fact.
- Do not round a contradiction away; show the computed difference and the tolerance.
