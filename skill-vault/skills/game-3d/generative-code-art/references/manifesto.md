# Manifesto, conceptual seed and divergence

Every sketch (path A) and poster (path B) starts with a short manifesto: a named aesthetic or algorithmic movement written before any code. It fixes the visual language so the implementation makes consistent choices, and it is delivered with the artwork as `<slug>-manifesto.md`.

## Contents

- [Two flavors](#two-flavors)
- [File template](#file-template)
- [Writing rules](#writing-rules)
- [Example movements](#example-movements)
- [The conceptual seed](#the-conceptual-seed)
- [Creative standard](#creative-standard)
- [Divergence strategies](#divergence-strategies)

## Two flavors

| | Algorithmic (path A: sketch) | Visual (path B: poster) |
|---|---|---|
| Medium | computation: processes, emergence, seeded variation | form, space, color, composition |
| The piece is | a living system; each run differs, beauty is in the process | a single composed object; minimal words |
| Ratio | about 90% algorithmic generation, 10% essential parameters | about 90% visual design, 10% essential text |
| Talks about | noise and randomness, particle and field behavior, temporal evolution, parametric variation, emergent complexity | space and form, color and material, scale and rhythm, composition and balance, visual hierarchy |

## File template

```markdown
# <Movement name, 1-2 words>

<Paragraph 1: the worldview in one idea.>
<Paragraphs 2-5: how it lives in the medium. One aspect per paragraph, each said once.>
<Final paragraph: the craft bar. What must be tuned, refined, checked.>

## Conceptual seed
- Source thread: <the specific, niche thread taken from the request>
- <concept detail> -> <parameter, ratio, count, palette choice or motion rule>
- <concept detail> -> <...>

## Technical decisions
- Path, size, renderer/format, seed(s), palette (hex), fonts (poster)
```

## Writing rules

1. Name the movement in one or two words ("Organic Turbulence", "Chromatic Silence").
2. Write 4-6 concise paragraphs. Mention each aspect once; add depth instead of repeating noise theory, color theory or spatial rules.
3. Be specific about direction, leave room for interpretation: say what the system or composition must feel like and which levers matter, not the exact code.
4. Keep the philosophy reusable: describe the aesthetic, not the user's subject. The subject enters only through the conceptual seed.
5. State the craft bar concretely: every parameter tuned through iteration, every alignment and spacing checked, palette calibrated, nothing default. The result should read as the work of a specialist, not a tutorial.
6. Path A emphasizes process over product: the algorithm is the work, each seed is one print from the plate. Path B emphasizes spatial communication: information lives in form, text is a rare, deliberate gesture.

## Example movements

Condensed; real manifestos are 4-6 paragraphs.

Algorithmic (path A):

- **Organic Turbulence**: chaos constrained by natural law. Flow fields from layered noise; thousands of particles leave trails that accumulate into density maps; octaves create calm and turbulent zones; color follows velocity and density, fast particles bright, slow ones fading.
- **Quantum Harmonics**: discrete entities with wave-like interference. Particles on a grid carry phases that evolve sinusoidally; nearby phases interfere, constructive nodes glow, destructive ones leave voids; simple harmonic motion yields mandala-like emergence.
- **Recursive Whispers**: self-similarity across scales. Recursive branching constrained by golden ratios, slightly perturbed by noise; line weight thins with depth; mathematical yet organic.
- **Field Dynamics**: invisible forces made visible by their effect on matter. Vector fields from functions or noise; particles born at edges flow along field lines and die at equilibrium; only the traces remain.
- **Stochastic Crystallization**: random processes settling into order. Circle packing or Voronoi cells relaxing until equilibrium; color from cell size, neighbor count or distance from center.

Visual (path B):

- **Concrete Poetry**: monumental form, massive color blocks, sculptural type (one huge word, tiny labels), brutalist spatial divisions; text as a rare, heavy gesture.
- **Chromatic Language**: color zones carry the meaning; geometric precision; small sans-serif labels only anchor what color already shows.
- **Analog Meditation**: paper grain, ink bleed, vast negative space; type whispered, short phrases, generous breathing room.
- **Organic Systems**: rounded forms, modular growth, clustering; information as diagrams and spatial relations, labels floating in space.
- **Geometric Silence**: grid precision, stark graphics, dramatic negative space; Swiss formalism with material honesty; structure speaks, not words.

## The conceptual seed

The request's subject is embedded as a quiet, specific reference inside the work, not as a literal illustration or caption. Someone who knows the subject should feel it; everyone else sees a strong abstract piece. Think of a musician quoting another melody inside an improvisation.

How to find it:

1. List the concrete facts behind the request (numbers, rhythms, structures, places, materials, durations).
2. Prefer the niche, specific fact over the obvious symbol (a tide's 12.4 h period over a wave icon; a song's tempo over a music note).
3. Map 2-4 facts onto the system: counts, ratios, periods, angles, thresholds, palette temperature, stroke weights, grid divisions.
4. Write the mapping into the manifesto so it can be reviewed and explained on request.

Examples of mappings:

| Request about | Literal (avoid) | Embedded (prefer) |
|---|---|---|
| a city's subway | a train drawing | strands follow a field with as many attractors as lines; accent color at the busiest node |
| a grandparent's garden | flowers | growth rings with the number of years they kept it; palette sampled from soil, leaf, rust |
| a product launch date | the date as text | rotation period and particle count derived from the date's digits |

## Creative standard

- First render must already be striking. If it looks like a library example, a default configuration or generic "AI creative coding", rethink before shipping.
- Dense, layered, considered: compositional hierarchy, intentional color, micro-detail that rewards close viewing; never a flat white or black background.
- Cohesion over feature count: shared color temperature, consistent stroke vocabulary, harmonious motion speeds. Three effects that belong together beat ten unrelated ones.
- Include at least one detail the user did not ask for but will appreciate (a breathing background field, ghost echoes of trails, depth fog shifted in palette).
- The technique catalogs are a starting vocabulary: combine, layer and invent.
- Originality: never copy an existing artwork or imitate a specific living artist's recognizable style; build an original direction.

## Divergence strategies

Use only when the user asks for experimental, surprising or unconventional output. Pick one and reason through it before coding.

**Conceptual blending** (the user names two things, or wants a hybrid):
1. Name two distinct systems (particle physics + handwriting).
2. Map correspondences (particles = ink drops, forces = pen pressure, fields = letterforms).
3. Keep only mappings that produce interesting emergent visuals.
4. Code one unified system, not two side by side.

**SCAMPER** (a twist on a known pattern such as a flow field, L-system or cellular automaton):
- Substitute: characters for circles, gradients for lines.
- Combine: flow field + Voronoi.
- Adapt: a 2D pattern projected into 3D.
- Modify: exaggerate scale, warp the coordinate space.
- Purpose: a physics simulation for typography, a sorting algorithm for color.
- Eliminate: remove the grid, the color, the symmetry.
- Reverse: run the simulation backward, invert the parameter space.

**Distance association** (a single concept, "make something about time"):
1. Anchor on the concept.
2. Generate associations at three distances: close (obvious), medium (specific and unexpected), far (abstract).
3. Develop the medium-distance ones: concrete enough to visualize, surprising enough to be interesting.
