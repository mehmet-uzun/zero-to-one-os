# Product image set checklist

Run before handoff. Every P0 item must pass for the set to be usable. Items marked (auto) are covered by `python3 scripts/product_set.py check`.

## P0: must pass

- [ ] **Reference image exists.** The run used at least one real photo of the product. Without one, the run stopped and asked for it.
- [ ] **Rights confirmed.** The user said they own the photo or are authorized to use it; the manifest records `owner`, `licensed` or `permission`. (auto)
- [ ] **Reference-product mode only.** No concept product was invented from a description.
- [ ] **One product.** Not a SKU family or mixed catalog.
- [ ] **Fidelity lock in every prompt.** Each slot prompt contains the lock verbatim plus the identity anchors. (auto for the lock)
- [ ] **No redesign.** Prompts do not add, remove, relocate, recolor or restyle product features. Requests that change the product were deferred.
- [ ] **Reference passed to every generation.** Each call attached the original photo as Image 1. If the backend could not take a reference image, the run stopped instead of pretending fidelity.
- [ ] **No fabricated claims.** No invented certifications, measurements, materials, ingredients, performance numbers, awards or compliance promises, in text or by visual implication. Every claim-risk warning is backed by `facts.json` or removed. (auto warns)
- [ ] **No deceptive imagery.** No before/after evidence, no people, endorsements or testimonials without authorization, no regulated outcome implied.
- [ ] **No tiny rendered text dependency.** Feature images leave label space instead of rendering small copy.
- [ ] **Manifest complete.** `image-manifest.json` has product label, reference paths and hashes, slot ids, outputs and hashes, aspects, prompt files and hashes, prompt summaries, backend and model; unknown values are `null`, not guessed. (auto)
- [ ] **Gallery exists.** `ecommerce-gallery.html` shows the reference first, then main, feature and lifestyle, and loads only local files.

## P1: should pass

- [ ] **Slot roles distinct.** Main is a clean packshot, feature is detail or benefit focused, lifestyle is contextual.
- [ ] **Backgrounds fit ecommerce use.** Main on white, off-white or light grey; feature and lifestyle backgrounds do not hide product details.
- [ ] **Scale plausible.** Size and proportions are credible across all slots.
- [ ] **Human interaction controlled.** Hands or models do not hide the product or change its construction.
- [ ] **Predictable file names.** `<product-slug>-main.png`, `-feature.png`, `-lifestyle.png`, versioned `-v2` on reruns.
- [ ] **Cost recorded** for paid calls, within the ceiling the user set.

## P2: nice to have

- [ ] **Marketplace note.** The handoff says platform-specific crop, background and text rules and claim review are human steps.
- [ ] **Next variant suggested.** For example a second lifestyle scene or another verified feature.
