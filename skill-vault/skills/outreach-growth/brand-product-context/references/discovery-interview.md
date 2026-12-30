# Brand discovery interview (deep path)

A structured, resumable, multi-session interview that turns implicit founder knowledge into a written brandbook (`90_SYNTHESIS.md`). Use it for a new brand, a rebrand or a repositioning, or when the quick path keeps producing generic answers. Expect several sessions over days or weeks.

## Layout on disk

```
.agents/brand-discovery/
  state.json                 checkpoint (managed by scripts/discovery_state.py)
  modules/<module file>      one file per module, Raw + Synthesis
  founders/<participant>/<module file>   multi-founder mode only
```

## Session start protocol

Before asking any interview question:

1. Run `python3 scripts/discovery_state.py status --dir <dir>`. No state: confirm brand name, participants and save location, then `init`.
2. If a module is in progress, read its file and scan the `## Raw` section for answers already captured.
3. Report in two or three sentences: current module, its status, what remains. Ask: "Continue here, or switch module?"

## Interview discipline

1. **One question at a time.** Never present a list.
2. **After each answer:** short paraphrase, then one deepening probe, or close the thread if the topic is saturated. Never move on silently.
3. **Laddering:** after a "what" answer ask "Why does that matter to you?" until a core value surfaces (usually two to four rounds).
4. **Five whys:** for beliefs and positioning claims, push to the root reason, not the surface declaration.
5. **Thin answers** (generic, jargon, vague): ask for one concrete example, a client story or a number.
6. **Projective techniques**, once per module to break a plateau:
   - "If the brand were a person, how would they walk into a room?"
   - Brand obituary: "If the company closed in five years, what would customers miss? What would you regret not having said?"
   - Competitive contrast: "Name one peer you admire but would never want to become. What specifically makes them the wrong model?"
7. **Saturation:** two consecutive probes with no new information close the module.
8. **End of module:** write the module file with `## Raw` (verbatim quotes and examples, speaker attribution in multi-founder mode) and `## Synthesis` (interpretation, three candidate formulations, open questions, contradictions). Then run `complete`.

## Module sequence

| File | Topic | Frameworks |
|---|---|---|
| `10_purpose-why.md` | Purpose and core belief | Golden circle (why, how, what); organizational purpose |
| `20_positioning.md` | Competitive frame | Positioning template (for, who, category, value, unlike); jobs to be done |
| `30_audience-niche.md` | Ideal client and niche | Ideal client profile; trigger, pain, desired outcome |
| `40_personality-archetype.md` | Character | Twelve brand archetypes; five brand personality dimensions |
| `50_voice-tone.md` | Verbal register | Voice spectrum axes; tone matrix by content type |
| `60_narrative-story.md` | Founding story and arc | Trueline sentence; story arc (context, conflict, resolution, invitation); brand as guide |
| `70_founder-tension.md` | Founder brand versus company brand | Personal to institutional brand spectrum |
| `90_SYNTHESIS.md` | Master brandbook | Brand identity prism; brand system (product, organization, person, symbol) |

Complete modules in order. If the user jumps ahead, honor it and record the skip with `skip`. Module 50 output feeds `writing-voice-profile` when a full voice profile is wanted; it does not replace that profile.

## State protocol

`scripts/discovery_state.py` keeps `state.json`:

```json
{
  "session": "acme-brand-2026-10",
  "brand": "Acme",
  "outputPath": "/abs/path/.agents/brand-discovery",
  "participants": ["founder-a"],
  "completedModules": [],
  "skippedModules": [],
  "inProgressModule": "10_purpose-why.md",
  "nextModule": "20_positioning.md",
  "founderProgress": {},
  "lastUpdated": "ISO-8601"
}
```

| Command | Effect |
|---|---|
| `init --dir D --brand NAME [--participants a,b]` | Creates `state.json`, `modules/`, `founders/` |
| `status --dir D` | Prints current, completed, skipped, next, per-founder progress |
| `start --dir D --module M [--participant P]` | Marks M in progress and copies the module skeleton if the file is missing; prints the file path |
| `complete --dir D --module M [--participant P]` | Marks M completed (or completed for P only); sets the next module |
| `skip --dir D --module M` | Records a skipped module |
| `path --dir D --module M [--participant P]` | Prints the validated file path for M |
| `validate --dir D` | Checks schema, module names, participants and paths; exit 1 on problems |

After each save confirm: "Module X saved. State updated. Next: Y." When `90_SYNTHESIS.md` completes, `inProgressModule` becomes `null` and `nextModule` stays `null`; confirm "Brandbook complete. All modules saved."

## Path safety

The script enforces, and manual writes must respect:

- `--dir` resolves inside the project root (`--root`, default the current directory); input containing `..` segments is rejected.
- Participant names: letters, digits and hyphens only, 1-40 characters (for example `founder-a`). No `/`, `\`, `..` or other characters.
- Module names: only the eight files listed above.

## Multi-founder mode

1. Interview each founder separately; answers go to `founders/<participant>/<module>`.
2. Do not discuss the brand jointly before every founder has finished the module; joint discussion first anchors everyone on one view.
3. When all founders have completed a module (`status` shows it), write the reconciliation into `modules/<module>`: convergences, divergences, and "productive tensions" to take into a joint alignment session.

## Anti-patterns

- Starting a session without reading state: continuity is lost.
- Several questions in one message.
- Moving to Synthesis before saturation.
- Skipping individual interviews in multi-founder mode.
- Forcing the whole interview into one sitting: the synthesis comes out shallow.

## From brandbook to context file

When `90_SYNTHESIS.md` is complete, update `.agents/product-marketing.md`: positioning statement into Positioning and Differentiation, ideal client profile into Target Audience and Personas, red flags into Anti-persona, voice statement summary into Voice Summary, narrative arc into Proof Points or an About-page note. Bump the version with a changelog line that cites the discovery session.
