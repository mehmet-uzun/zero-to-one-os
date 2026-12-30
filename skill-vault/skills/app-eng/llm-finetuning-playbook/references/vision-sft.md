# Vision-language SFT

Assumes the router chose SFT on image plus text demonstrations with a vision-language base. The text-only recipe in [sft-lora-recipes.md](sft-lora-recipes.md) is specialized here for the vision tower and projector. Input: a dataset and a base from the catalog. Output: which components are frozen, LoRA targets, and a `min_pixels` / `max_pixels` budget.

## Quick reference

| Situation | Default |
|---|---|
| Adapting behavior on familiar images | frozen tower and projector, LoRA r 8-16, alpha 16-32 |
| Visual domain shift | unfreeze the last 6 vision-transformer layers, vision LR 5-10x lower |
| Does not fit in bf16 at target rank | QLoRA, frozen vision tower only |
| Fast generation-engine inference wanted | do not adapt vision layers |
| Loss normal, eval not improving | check the two silent killers first |

## Consensus recipe

Freeze the vision tower and the projector; LoRA on the language model only, all-linear targets, r 8 to 16, alpha 16 to 32. Rank runs lower than text-only because the adapter changes behavior, not visual knowledge. QLoRA is allowed only with a frozen vision tower; quantizing the base while training vision layers is unsupported and unstable (use bf16 LoRA if the tower must unfreeze).

```python
for name, p in model.named_parameters():
    if "vision_tower" in name or "projector" in name:
        p.requires_grad = False
```

Names differ by architecture; print the module names and confirm the frozen set.

## When to unfreeze

Only for visual domain shift (satellite imagery, medical scans, dense technical diagrams) when the frozen recipe plateaus. The last 6 layers measured about +1.7 points on a document VQA benchmark at about 1.75x training cost; going further spends compute without matched gain. Vision LR 5 to 10x lower than the language LR when unfrozen. High LoRA rank on the patch-embedding layer risks NaN: keep it low and watch early steps. Adapting vision layers rules out serving paths that cannot load vision-layer adapters.

## The two silent killers

Both train without error and without learning; the loss curve looks normal.

1. **Image placeholder to media mismatch.** Every image placeholder in the templated text must map 1:1 to a media item passed to the collator, per example, in order. A mismatch usually raises nothing; it misaligns image and text. Assert the count on every example, not a sample.
2. **`min_pixels` / `max_pixels` resolution budget.** The most consequential VLM SFT hyperparameter, ahead of rank, alpha or LR. Too low silently downsamples (small document text becomes unreadable); too high blows activation memory or forces tiny batches. Set it per dataset deliberately.

A flat eval beside a normal loss curve means rerun the checklist below before touching hyperparameters.

## Collators are not interchangeable

| Architecture family | Tensor contract | Note |
|---|---|---|
| Qwen-VL style | pixel values plus a grid tensor for patch layout | a collator that drops or mismatches the grid corrupts the vision-token layout |
| InternVL style | variable-length pixel-value lists (tiles differ per image) | pad or batch per example, not a fixed tensor |
| Gemma 3 style | token type ids drive loss masking | a collator built for another family masks the wrong spans |

A collator for one family often runs on another family's data without error (shapes are superficially compatible), which is how mismatches become silent failures. Pick the collator once per base model.

## Dataset format

```python
example = {"messages": [
    {"role": "user", "content": [{"type": "image"}, {"type": "text", "text": "What does this chart show?"}]},
    {"role": "assistant", "content": [{"type": "text", "text": "Quarterly revenue trending upward."}]}],
  "images": [<PIL image or path>]}
```

The count of image placeholders in `messages` must equal the length of `images`, in order, for every example.

## Pre-training validation checklist (one collated batch, seconds)

1. Decode a collated batch back to text; check placeholders appear where expected and the text matches the source.
2. Count image tokens per example and compare with the expected count for that image under the configured pixel budget.
3. Verify the loss mask: masked (-100, or token type ids) over system, user and image tokens; only assistant text carries loss.

Fix collator or data before the full run if any check fails.

## Two-stage projector alignment (escalation)

When the frozen-projector recipe underperforms because the base or data are far from the projector's original alignment: stage 1 freeze tower and language model, train only the projector on a broad simple image-caption set (re-aligns the projector to the model's embedding space; does not teach the task); stage 2 freeze the projector again and run the consensus recipe on the task data. Roughly doubles training runs; use only when single-stage measurably underperforms.

Vision RL is reference-only, see [grpo-rlvr.md](grpo-rlvr.md).
