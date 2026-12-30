# Analysis protocol and quality contract

Run before writing any spec. The output of the protocol is the raw material for the spec; skipping it is how a model ends up matching "a generic member of its class".

## Three disciplines

1. Observation before inference. State the observable fact ("a low-roughness band along the spine") apart from the inference ("probably a polished bevel") and mark every inference.
2. Controlled vocabulary. Terms like cuboid, cylinder, lofted curve, bilateral, albedo, metalness, roughness, pitting, grain, brushing. Never "nice", "sleek", "aggressive".
3. Object-space, not image-space. Front, rear, lateral, proximal; never left or right of the frame. A photo is a projection: say what the perspective hides.

## Eight layers (in order; each feeds the spec)

| Layer | Observe | Avoid | Feeds |
|---|---|---|---|
| 1 Identification | Specific noun (statuette, socket wrench), broad class, domain (object, character, hybrid), confidence 0-1 | Using the title as the description; asserting purpose before the inventory | Class and complexity tier |
| 2 Form and silhouette | Bounding volume as a few primitives; symmetry (bilateral, radial, asymmetric); geometric or organic; proportions against a named dimension | Emotive shape words; forcing a blend into one primitive | Geometry strategy, camera framing |
| 3 Macro, meso, micro | Major assemblies, then sub-assemblies (rivet row, choil, pommel), then feature groups (fastener cluster, engraving band) | One monolithic mesh; skipping the meso level | Component tree and depth |
| 4 Spatial relations | Triplets `<guard, separates, blade+grip>`; predicates attached-to, above, inside, flush-with, embedded-in; contact type (butt, overlap, socket, embed) | Adjacency without saying how parts join (mid-air parts fail the attachment check) | Sockets, attachments |
| 5 Materials | One claim per surface: albedo with lighting removed, metalness 0 or 1, roughness 0 polished to 1 matte, F0 about 4 percent for dielectrics, relief (pitting, grain, pores), translucency | Baked highlights as albedo; plastic called metal; mixing channels | PBR channels, local overrides |
| 6 Color and finish | Hue, value, saturation per region; finish (matte, satin, gloss, metallic, anodized); gradients as ordered stops | Brand color names; one flat color where a gradient exists | Color recipe, finish |
| 7 Identity features | Marks, serials, wear (scratch, dent, patina, edge wear), recurring motifs | Overlooking a small unique gouge that changes topology | Detail inventory, review targets |
| 8 Uncertainty | Occluded, hidden, uncertain, needs another view | Hallucinating hidden detail without flagging it | Unknowns list, `request-input` |

## Complexity tier and minimum counts

Score 0-3 on: silhouette complexity, part count, hierarchy depth, repetition density, material layers, local detail density, occlusion risk, action readiness. Map the judgment to a tier, then meet these minimums in the spec:

| Tier | Typical object | Macro parts | Meso parts | Micro groups | Material layers | Repetition systems | Review viewpoints | Inventoried details |
|---|---|---|---|---|---|---|---|---|
| simple | few parts, one or two materials | 1 | 0 | 0 | 1 | 0 | 2 | 3 |
| moderate | several parts, visible local detail | 2 | 3 | 2 | 2 | 0 | 3 | 6 |
| complex | many parts, repeated systems, several materials | 3 | 8 | 5 | 3 | 1 | 4 | 10 |
| ultra-complex | dense organic or mechanical structure | 5 | 16 | 8 | 4 | 2 | 5 | 16 |

A domain whose identity lives in its surface (a painted skin, a printed pattern) can raise a tier, never lower it; the inventoried details never drop below 9 in that case.

## Quality contract

Write before any code: the definition of done, the minimum counts above, required repeated systems with their distribution rule, required material layers and local overrides, required review viewpoints, and failure modes that block `continue`. Be image-specific:

- Weak: "make leaves look good". Strong: "leaf clusters form irregular overlapping canopy masses with varied card size, orientation and color, gaps exposing secondary branches".
- Weak: "add bark texture". Strong: "vertical ridges, cavity-darkened cracks, moss near roots and inner forks, roughness variation, non-uniform displacement".

## Detail inventory

Scan the image in zones (a 3x3 grid, or named regions for components) and list every identity-defining small detail: gloss, bevel, fasteners, linework, contour, stain. Each entry names where it is, how big it is relative to the object, and the spec field it maps to (`component.localFeatures` or `material.localOverrides`). If a detail is only a few pixels wide in the image, say so: it cannot be verified later (see the microscope in [review-gates.md](review-gates.md)).

## Spec strictness check

The spec is not ready when: a complex object has one root, no repetition system, no local overrides and no micro groups; a primitive was chosen before the topology class; a component has no evidence reference to an image region; the contract is generic enough to describe many different objects. Refine the assessment or add the missing parts; lower the bar only if the user explicitly accepts a simpler approximation.
