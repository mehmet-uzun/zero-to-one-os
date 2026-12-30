# Dataset curation

Prepare, format and validate data for supervised and preference training. Input: raw examples plus a routing decision. Output: a formatted, packed, validated JSONL dataset and a completed dataset card. `scripts/check_dataset.py` automates the mechanical checks.

## Format selection

| Method | Shape | Rows |
|---|---|---|
| SFT single-turn | instruct (`instruction` / `output`, or `prompt` / `completion`) | about 1,000+ floor |
| SFT multi-turn | `messages` list (role, content) | about 1,000+ floor |
| DPO / ORPO | `prompt`, `chosen`, `rejected` | method-dependent |
| KTO | `prompt`, `completion`, `label` (bool) | both labels present |
| GRPO | prompt-only plus verifier metadata (`prompt`, `answer`) | method-dependent |

About 1,000 rows is a floor for SFT, not a target; above it quality beats quantity: a smaller verified, deduplicated set beats a larger noisy one.

```json
{"instruction": "Summarize in one sentence.", "input": "Q3 revenue grew 14% year over year...", "output": "Q3 revenue grew 14% on strong demand."}
{"messages": [{"role": "system", "content": "You are concise."}, {"role": "user", "content": "What does a KV cache do?"}, {"role": "assistant", "content": "It stores attention keys and values so decoding does not recompute them."}]}
{"prompt": "Explain why the sky is blue.", "chosen": "Shorter wavelengths scatter more...", "rejected": "Because it reflects the ocean."}
{"prompt": "Draft a commit message for a null-check fix.", "completion": "Fix null pointer in user lookup", "label": true}
{"prompt": "Solve: 17 * 24 = ?", "answer": "408"}
```

`chosen` and `rejected` are full responses to the same prompt, not a ranking or diff. KTO rows are unpaired; a healthy set has both labels. GRPO stores no response: the policy samples at train time.

Older conversation datasets (human/gpt turns under from/value keys) convert before templating, not during:

```python
ROLE = {"human": "user", "gpt": "assistant", "system": "system"}
ds = ds.map(lambda ex: {"messages": [{"role": ROLE[t["from"]], "content": t["value"]} for t in ex["conversations"]]},
            remove_columns=["conversations"])
```

Spot-check a few converted rows.

## Chat template and loss masking

Apply the model's chat template before any concatenation or packing; packing raw text and templating afterward corrupts turn boundaries.

- Train on assistant responses only: mask system and user turns and the template's role markers (-100 in labels).
- Keep the dataset in `messages` shape and let the trainer template and mask it (`assistant_only_loss=True` in current trainer libraries). Pre-rendering to a flat text field destroys the turn boundaries masking needs: the flat-text path computes loss over the whole sequence, user turns and markers included. Flat text is right only when full-sequence loss is intended (continued pretraining on raw text).
- `assistant_only_loss` needs a template that marks assistant spans (a generation keyword). If the template lacks it the trainer raises; fix the template (see [sft-lora-recipes.md](sft-lora-recipes.md)), do not fall back to flat text.
- Use the same template string at training, inference and eval. A mismatch degrades silently.
- Sanity check: decode only unmasked positions; expect only assistant text.

```python
keep = batch["labels"][0] != -100
print(tokenizer.decode(batch["input_ids"][0][keep]))
```

`apply_chat_template(..., tokenize=False)` is for inspecting what the template produces, not for building the training set.

Trainer-library example (current API): `SFTConfig(max_length=2048, packing=True, assistant_only_loss=True)`, `SFTTrainer(model=..., args=..., train_dataset=messages_ds, processing_class=tokenizer)`.

## Packing

Without packing 40 to 70 percent of compute can go to padding. Packing concatenates examples up to max length.

- It changes batch semantics: steps per epoch and any schedule keyed to example count shift; recompute milestones against packed-sequence count.
- Mandatory before scaling: decode and read 5 to 10 packed sequences. Confirm example boundaries, intact template markers per sub-example, assistant-only loss mask within each packed sequence. Packing bugs are silent and show up only in eval quality hours later.

```python
for seq in packed.select(range(10)):
    print(tokenizer.decode(seq["input_ids"]))
```

## Quality gates (before training)

- Duplicate rate under 1 percent (MinHash or exact), also against any existing training data.
- Single consistent format and template across all rows.
- Labeled data: annotator agreement kappa above 0.8 for classification-style labels.
- No secrets or personal data if the data leave your trust boundary: scan every row and drop what still matches after redaction.
- Golden and eval IDs absent from training data (exact ID and exact text match).
- Train and eval split by group (trace, conversation, configured group column, synthetic seed), with a contamination report of real counts and an explicit "near-duplicates not checked" line; see [split-and-audit.md](split-and-audit.md). Re-run the overlap check at training launch.
- Preparation changes are classified mechanical or semantic; semantic ones (rewriting instructions, judgement-based drops) need reviewed examples and approval. Answer support is judged against an evidence column separate from the answer.
- Hold out at least 10 percent for validation.

## Synthetic data

Short rules (details in [synthetic-data.md](synthetic-data.md)): keep at least 25 percent real data as a collapse guard (general-domain replay counts as real; state which rows count); Magpie-style prompt extraction and rejection sampling are the workhorses; student-aware targeted generation is 1.3 to 2x more sample-efficient; typical end-to-end accept rate after filtering is 10 to 30 percent, so a 10,000-row target at 15 percent needs about 65,000 raw generations.

## The dataset card (a gate, not a summary)

A dataset missing any field is not ready for training:

1. **Provenance**: where every row came from (real sources, synthetic methods), traceable to run and trace IDs.
2. **Counts**: total rows and per split.
3. **Synthetic to real ratio**: measured, checked against the 25 percent floor, with a statement of which rows count as real.
4. **Dedup method**: exact, semantic (embedding threshold), or both.
5. **Template used**: the exact chat template string or identifier, kept identical at inference and eval.
6. **Packing config**: whether packing is used, max length, and confirmation that the 5 to 10 sequence inspection was done.

`scripts/check_dataset.py --card card.json` verifies the six fields are present.

## Exit checklist

1. Format matches the method. 2. Template applied before concatenation. 3. Loss masked to assistant turns. 4. 5 to 10 packed sequences decoded and read. 5. At least 25 percent real data. 6. Dataset card complete. 7. Goldens excluded.
